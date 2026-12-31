"""OAuth client flow for BioAgent's independent application session."""
from __future__ import annotations

import base64
import hashlib
import hmac
import ipaddress
import json
import os
import secrets
import time
from urllib.parse import urlencode, urlparse, urlunparse

import requests

from .context import AuthError, LOCAL_USER_ID, Principal, login_return_path
from .store import AuthStore, database, password_hash

STATE_COOKIE = "bioagent_oauth_state"
RETRY_COOKIE = "bioagent_oauth_retry"
RETRY_STATE_PREFIX = "r1."
STATE_TTL_SECONDS = 600
STATE_RETURN_GRACE_SECONDS = 24 * 60 * 60
RETRY_WINDOW_SECONDS = 60


class OAuthStateError(AuthError):
    """Raised when the OAuth callback state is missing, mismatched, or expired."""

    def __init__(
        self,
        message: str,
        *,
        return_to: str | None = None,
        recent_retry: bool = False,
    ) -> None:
        super().__init__(message)
        self.return_to = return_to
        self.recent_retry = recent_retry


def flexible_host() -> bool:
    return os.getenv("AGENT_OAUTH_FLEXIBLE_HOST", "").strip().lower() in {"1", "true", "yes", "on"}


def local_hostname(host: str) -> bool:
    """Loopback, private addresses, and names that only make sense on a local network."""
    name = (host or "").strip().lower().strip("[]").rstrip(".")
    if name in {"localhost", "::1"}:
        return True
    if name.endswith((".localhost", ".local", ".lan", ".home", ".internal")):
        return True
    if "." not in name and ":" not in name and name.replace("-", "").isalnum():
        return True
    try:
        address = ipaddress.ip_address(name)
    except ValueError:
        return False
    return address.is_private or address.is_loopback or address.is_link_local or address.is_unspecified


def _usable_origin(request_origin: str | None) -> bool:
    if not request_origin or not flexible_host():
        return False
    parsed = urlparse(request_origin)
    return (parsed.scheme in {"http", "https"} and bool(parsed.hostname)
            and not parsed.username and not parsed.query and not parsed.fragment
            and parsed.path in {"", "/"} and local_hostname(parsed.hostname))


def _rewrite_browser_host(url: str, request_origin: str | None) -> str:
    """Keep the broker port, but send the browser to the host it already used."""
    if not _usable_origin(request_origin):
        return url
    origin = urlparse(request_origin or "")
    target = urlparse(url)
    if target.scheme not in {"http", "https"} or not target.hostname or not origin.hostname:
        return url
    hostname = origin.hostname
    host = f"[{hostname}]" if ":" in hostname else hostname
    netloc = host if target.port is None else f"{host}:{target.port}"
    return urlunparse((target.scheme, netloc, target.path, target.params, target.query, target.fragment))


def callback_url(request_origin: str | None = None) -> str:
    redirect = _settings()[3]
    if not _usable_origin(request_origin):
        return redirect
    origin = urlparse(request_origin or "")
    path = urlparse(redirect).path or "/auth/oauth/callback"
    return f"{origin.scheme}://{origin.netloc}{path}"


def _public_base_url() -> str:
    value = (os.getenv("AGENT_PUBLIC_BASE_URL", "").strip()
             or os.getenv("AGENT_PUBLIC_ORIGIN", "").strip()).rstrip("/")
    parsed = urlparse(value)
    if (not value or parsed.scheme not in {"http", "https"} or not parsed.netloc
            or parsed.query or parsed.fragment or parsed.username):
        raise ValueError("AGENT_PUBLIC_BASE_URL must be an HTTP(S) URL without query or fragment.")
    return value


def _broker_url(name: str, default: str = "") -> str:
    value = (os.getenv(name, "").strip() or default).rstrip("/")
    parsed = urlparse(value)
    if (parsed.scheme not in {"http", "https"} or not parsed.hostname
            or parsed.query or parsed.fragment or parsed.username is not None):
        raise ValueError(f"{name} must be an HTTP(S) base URL without credentials, query or fragment.")
    return value


def _settings() -> tuple[str, str, str, str]:
    base = _broker_url("AGENT_OAUTH_SERVER_URL")
    client_id = os.getenv("AGENT_OAUTH_CLIENT_ID", "bioagent").strip()
    secret = (os.getenv("AGENT_OAUTH_CLIENT_SECRET", "").strip()
              or os.getenv("BIOAGENT_OAUTH_CLIENT_SECRET", "").strip())
    redirect = os.getenv("AGENT_OAUTH_REDIRECT_URI", "").strip()
    if not client_id or len(secret) < 32:
        raise ValueError("Configure AGENT_OAUTH_CLIENT_ID and a 32-character AGENT_OAUTH_CLIENT_SECRET.")
    if not redirect:
        redirect = _public_base_url() + "/auth/oauth/callback"
    parsed = urlparse(redirect)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.fragment:
        raise ValueError("AGENT_OAUTH_REDIRECT_URI must be an HTTP(S) callback URL.")
    return base, client_id, secret, redirect


def _post_logout_redirect_uri(request_origin: str | None = None) -> str:
    value = os.getenv("AGENT_OAUTH_POST_LOGOUT_REDIRECT_URI", "").strip()
    if not value:
        value = _public_base_url() + "/"
    parsed = urlparse(value)
    if (not value or parsed.scheme not in {"http", "https"} or not parsed.netloc
            or parsed.fragment or parsed.username):
        raise ValueError("AGENT_OAUTH_POST_LOGOUT_REDIRECT_URI must be an HTTP(S) URL.")
    if not _usable_origin(request_origin):
        return value
    origin = urlparse(request_origin or "")
    path = parsed.path or "/"
    return f"{origin.scheme}://{origin.netloc}{path}"


def _oauth_proxies():
    proxy = os.getenv("AGENT_OAUTH_PROXY", "").strip()
    return {"http": proxy, "https": proxy} if proxy else None


def _oauth_http() -> requests.Session:
    """Use only the explicitly configured proxy for broker calls.

    A blank AGENT_OAUTH_PROXY must not inherit HTTP_PROXY/HTTPS_PROXY from the
    agent process: internal OAuth IP addresses are commonly unreachable through
    those machine-wide proxies.
    """
    http = requests.Session()
    http.trust_env = False
    proxy = _oauth_proxies()
    if proxy:
        http.proxies.update(proxy)
    return http


def validate_config() -> None:
    base, _, _, _ = _settings()
    _broker_url("AGENT_OAUTH_PUBLIC_URL", base)
    _post_logout_redirect_uri()


def _ensure_oauth_states(db) -> None:
    db.execute("CREATE TABLE IF NOT EXISTS oauth_client_states "
               "(digest TEXT PRIMARY KEY,verifier TEXT NOT NULL,return_to TEXT NOT NULL,expires_at REAL NOT NULL)")
    columns = {row[1] for row in db.execute("PRAGMA table_info(oauth_client_states)")}
    if "redirect_uri" not in columns:
        db.execute("ALTER TABLE oauth_client_states ADD COLUMN redirect_uri TEXT NOT NULL DEFAULT ''")


def begin_login(
    return_to: str | None,
    db_path=None,
    request_origin: str | None = None,
    *,
    is_retry: bool = False,
) -> tuple[str, str]:
    base, client_id, _secret, _configured = _settings()
    redirect = callback_url(request_origin)
    browser_base = _rewrite_browser_host(_broker_url("AGENT_OAUTH_PUBLIC_URL", base), request_origin)
    store = AuthStore(db_path)
    state = (RETRY_STATE_PREFIX if is_retry else "") + secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    now = time.time()
    with database(store.path) as db:
        _ensure_oauth_states(db)
        # Keep recently expired states long enough to recover return_to when an
        # overnight login page bounces back with error=login_expired.
        db.execute("DELETE FROM oauth_client_states WHERE expires_at<?", (now - STATE_RETURN_GRACE_SECONDS,))
        db.execute("INSERT INTO oauth_client_states(digest,verifier,return_to,expires_at,redirect_uri) VALUES (?,?,?,?,?)",
                   (hashlib.sha256(state.encode()).hexdigest(), verifier, login_return_path(return_to),
                    now + STATE_TTL_SECONDS, redirect))
    query = urlencode({
        "response_type": "code", "client_id": client_id, "redirect_uri": redirect,
        "state": state, "code_challenge": challenge, "code_challenge_method": "S256",
    })
    return f"{browser_base}/authorize?{query}", state


def _exchange(code: str, verifier: str, redirect_uri: str | None = None) -> dict:
    base, client_id, secret, redirect = _settings()
    if redirect_uri:
        redirect = redirect_uri
    try:
        http = _oauth_http()
        response = http.post(
            base + "/oauth/token",
            data={"grant_type": "authorization_code", "client_id": client_id,
                  "client_secret": secret, "code": code, "redirect_uri": redirect,
                  "code_verifier": verifier},
            timeout=15, allow_redirects=False,
        )
        if response.status_code != 200:
            raise AuthError(f"OAuth token exchange failed (HTTP {response.status_code}).")
        access_token = response.json().get("access_token", "")
        if not isinstance(access_token, str) or not access_token:
            raise AuthError("OAuth service returned an invalid access token.")
        profile = http.get(base + "/oauth/userinfo?client_id=" + client_id,
                           headers={"Authorization": "Bearer " + access_token},
                           timeout=15, allow_redirects=False)
        if profile.status_code != 200:
            raise AuthError(f"OAuth userinfo request failed (HTTP {profile.status_code}).")
        identity = profile.json()
    except AuthError:
        raise
    except Exception as exc:
        raise AuthError("BioAgent could not verify the OAuth login with the identity service.") from exc
    finally:
        if "http" in locals():
            http.close()
    user_id = identity.get("user_id") or identity.get("sub")
    username = identity.get("username")
    sid = identity.get("sid")
    if (not isinstance(user_id, str) or not isinstance(username, str) or not isinstance(sid, str)
            or not user_id.strip() or not username.strip() or not sid.strip()):
        raise AuthError("OAuth identity response is missing a user ID or username.")
    email = identity.get("email", "")
    if not isinstance(email, str) or len(email) > 254:
        raise AuthError("OAuth identity response contains an invalid email.")
    return {"user_id": user_id.strip(), "username": username.strip(),
            "email": email.strip(), "sid": sid.strip()}


def _validated_logout_url(logout_url: str) -> str:
    """Use the logout URL issued by the identity service.

    The broker chooses the browser address from its public origin. That host can
    differ from AGENT_OAUTH_SERVER_URL, which is only the address this process
    uses for server-side calls.
    """
    if not isinstance(logout_url, str):
        raise AuthError("Identity service returned an invalid logout URL.")
    value = logout_url.strip()
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.fragment:
        raise AuthError("Identity service returned an invalid logout URL.")
    return value


def begin_logout(request_origin: str | None = None) -> str:
    base, client_id, secret, _redirect = _settings()
    try:
        http = _oauth_http()
        response = http.post(
            base + "/oauth/logout-request",
            data={"client_id": client_id, "client_secret": secret,
                  "post_logout_redirect_uri": _post_logout_redirect_uri(request_origin)},
            timeout=15, allow_redirects=False,
        )
        response.raise_for_status()
        logout_url = response.json().get("logout_url", "")
    except Exception as exc:
        raise AuthError("BioAgent signed out locally, but the identity service logout is unavailable.") from exc
    finally:
        if "http" in locals():
            http.close()
    return _rewrite_browser_host(_validated_logout_url(logout_url), request_origin)


def _create_login(user_id: str, username: str, email: str, sid: str) -> tuple[str, Principal]:
    if (user_id == LOCAL_USER_ID or len(user_id) > 128 or len(username) > 100
            or len(sid) > 256 or any(ord(char) < 32 for char in user_id + username + sid)):
        raise AuthError("OAuth identity response contains an invalid user ID, username or session ID.")
    store = AuthStore()
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    with database(store.path) as db:
        row = db.execute("SELECT username,email,disabled FROM users WHERE user_id=?", (user_id,)).fetchone()
        collision = db.execute("SELECT user_id FROM users WHERE username=?", (username,)).fetchone()
        if collision and collision["user_id"] != user_id:
            raise AuthError("The OAuth username is already assigned to another account.")
        if row and row["disabled"]:
            raise AuthError("This account is disabled.")
        if row:
            if row["username"] != username or row["email"] != email:
                db.execute("UPDATE users SET username=?,email=? WHERE user_id=?",
                           (username, email, user_id))
        else:
            db.execute("INSERT INTO users(user_id,username,password_hash,email) VALUES (?,?,?,?)",
                       (user_id, username, password_hash(secrets.token_urlsafe(48)), email))
        db.execute("DELETE FROM logins WHERE expires_at<?", (time.time(),))
        db.execute("INSERT INTO logins(token_hash,user_id,expires_at,sid,mode) VALUES (?,?,?,?,?)",
                   (token_hash, user_id, time.time() + 8 * 3600, sid, 'oauth'))
    return token, Principal(user_id, username, token_hash, sid)


def consume_backchannel_logout(body: bytes, signature: str) -> int:
    if not body or len(body) > 16384 or not signature.startswith("sha256="):
        raise AuthError("Invalid OAuth backchannel logout.")
    _base, _client_id, secret, _redirect = _settings()
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature[7:], expected):
        raise AuthError("Invalid OAuth backchannel logout signature.")
    try:
        payload = json.loads(body)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AuthError("Invalid OAuth backchannel logout payload.") from exc
    sid = payload.get("sid") if isinstance(payload, dict) and payload.get("event") == "logout" else None
    if not isinstance(sid, str) or not sid or len(sid) > 256:
        raise AuthError("Invalid OAuth backchannel logout payload.")
    return AuthStore().revoke_sid(sid)


def _is_recent_retry(state: str, expires_at: float | None, now: float) -> bool:
    if not state.startswith(RETRY_STATE_PREFIX) or expires_at is None:
        return False
    return expires_at > now + STATE_TTL_SECONDS - RETRY_WINDOW_SECONDS


def consume_login_return(state: str, cookie_state: str = "", db_path=None) -> tuple[str | None, bool]:
    """Recover return_to from an expired or same-browser state and detect immediate retry loops."""
    if not state:
        return None, False
    digest = hashlib.sha256(state.encode()).hexdigest()
    now = time.time()
    same_browser = bool(cookie_state and secrets.compare_digest(state, cookie_state))
    store = AuthStore(db_path)
    with database(store.path) as db:
        _ensure_oauth_states(db)
        row = db.execute(
            "SELECT return_to,expires_at FROM oauth_client_states WHERE digest=?",
            (digest,),
        ).fetchone()
        if not row:
            return None, False
        recent_retry = _is_recent_retry(state, row["expires_at"], now)
        if row["expires_at"] <= now or same_browser:
            db.execute("DELETE FROM oauth_client_states WHERE digest=?", (digest,))
            return login_return_path(row["return_to"]), recent_retry
        return None, recent_retry


def complete_login(code: str, state: str, cookie_state: str, db_path=None) -> tuple[str, Principal, str]:
    if not state or not secrets.compare_digest(state, cookie_state or ""):
        raise OAuthStateError("OAuth login state is missing or does not match.")
    digest = hashlib.sha256(state.encode()).hexdigest()
    now = time.time()
    store = AuthStore(db_path)
    with database(store.path) as db:
        _ensure_oauth_states(db)
        row = db.execute("SELECT verifier,return_to,expires_at,redirect_uri FROM oauth_client_states WHERE digest=?",
                         (digest,)).fetchone()
        db.execute("DELETE FROM oauth_client_states WHERE digest=?", (digest,))
    if not row or row["expires_at"] < now:
        raise OAuthStateError(
            "OAuth login state expired.",
            return_to=login_return_path(row["return_to"]) if row else None,
            recent_retry=_is_recent_retry(state, row["expires_at"] if row else None, now),
        )
    if not code or len(code) > 256:
        raise AuthError("OAuth authorization code is invalid.")
    stored_redirect = (row["redirect_uri"] or "").strip()
    identity = _exchange(code, row["verifier"], stored_redirect or None)
    token, principal = _create_login(
        identity["user_id"], identity["username"], identity["email"], identity["sid"]
    )
    return token, principal, login_return_path(row["return_to"])
