"""OAuth login/logout checks without external network access."""
import hashlib
import hmac
import http.client
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from auth import AuthStore
from auth.oauth import begin_login, begin_logout, complete_login, consume_backchannel_logout


class _Response:
    def __init__(self, payload: dict):
        self.payload = payload
        self.status_code = 200

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return self.payload


class OAuthAuthTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.env = patch.dict(os.environ, {
            "AGENT_AUTH_MODE": "oauth",
            "AGENT_AUTH_DB": str(Path(self.temp.name) / "auth.sqlite3"),
            "AGENT_PUBLIC_ORIGIN": "https://agent.test",
            "AGENT_PUBLIC_BASE_URL": "",
            "AGENT_OAUTH_SERVER_URL": "https://identity.test",
            "AGENT_OAUTH_PUBLIC_URL": "",
            "AGENT_OAUTH_CLIENT_ID": "bioagent",
            "AGENT_OAUTH_CLIENT_SECRET": "a" * 32,
            "AGENT_OAUTH_REDIRECT_URI": "https://agent.test/auth/oauth/callback",
            "AGENT_OAUTH_POST_LOGOUT_REDIRECT_URI": "https://agent.test/",
            "AGENT_PROXY": "socks5h://proxy.test:7890",
            "AGENT_OAUTH_PROXY": "",
        })
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_pkce_login_uses_dedicated_direct_connection(self):
        location, state = begin_login("/sessions?view=recent")
        query = parse_qs(urlparse(location).query)
        self.assertEqual(query["client_id"], ["bioagent"])
        self.assertEqual(query["redirect_uri"], ["https://agent.test/auth/oauth/callback"])
        self.assertEqual(query["code_challenge_method"], ["S256"])

        with patch("auth.oauth.requests.Session.post", autospec=True, return_value=_Response({"access_token": "access"})) as token_request, \
                patch("auth.oauth.requests.Session.get", autospec=True, return_value=_Response({
                    "user_id": "42", "username": "alice", "sid": "shared-session"
                })) as userinfo_request:
            token, principal, return_to = complete_login("oauth-code", state, state)

        self.assertEqual((principal.user_id, principal.username), ("42", "alice"))
        self.assertEqual(return_to, "/sessions?view=recent")
        self.assertEqual(AuthStore().authenticate(token).user_id, "42")
        self.assertEqual(AuthStore().authenticate(token).sid, "shared-session")
        for request in (token_request, userinfo_request):
            self.assertFalse(request.call_args.args[0].trust_env)
            self.assertEqual(request.call_args.args[0].proxies, {})

    def test_legacy_logins_get_modes_and_ambiguous_website_tokens_expire(self):
        path = Path(os.environ['AGENT_AUTH_DB'])
        tokens = {name: name + '-token' for name in ('password', 'oauth', 'cas', 'website')}
        digests = {name: hashlib.sha256(token.encode()).hexdigest() for name, token in tokens.items()}
        with sqlite3.connect(path) as db:
            db.execute('CREATE TABLE users (user_id TEXT PRIMARY KEY, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, disabled INTEGER NOT NULL DEFAULT 0)')
            db.execute("INSERT INTO users VALUES ('test-user','tester','unused',0)")
            db.execute('CREATE TABLE logins (token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL, expires_at REAL NOT NULL, sid TEXT)')
            for name, digest in digests.items():
                db.execute('INSERT INTO logins VALUES (?,?,?,?)', (digest, 'test-user', 9999999999, 'broker-sid' if name == 'oauth' else None))
            db.execute('CREATE TABLE cas_logins (ticket_hash TEXT PRIMARY KEY, token_hash TEXT, user_id TEXT)')
            db.execute('INSERT INTO cas_logins VALUES (?,?,?)', ('ticket', digests['cas'], 'test-user'))
            db.execute('CREATE TABLE website_logins (digest TEXT PRIMARY KEY, site_id TEXT, user_id TEXT)')
            db.execute('INSERT INTO website_logins VALUES (?,?,?)', (digests['website'], 'mscan', 'test-user'))
        store = AuthStore()
        with sqlite3.connect(path) as db:
            modes = dict(db.execute('SELECT token_hash,mode FROM logins'))
            self.assertEqual(db.execute('SELECT count(*) FROM website_logins').fetchone()[0], 0)
        self.assertEqual(modes, {
            digests['password']: 'multiuser', digests['oauth']: 'oauth', digests['cas']: 'cas',
        })
        self.assertEqual(store.authenticate(tokens['oauth']).user_id, 'test-user')
        for name in ('password', 'cas', 'website'):
            with self.assertRaises(Exception):
                store.authenticate(tokens[name])

    def test_logout_request_is_created_by_server_side_client(self):
        response = _Response({
            "logout_url": "https://identity.test/logout?request=opaque"
        })
        with patch("auth.oauth.requests.Session.post", autospec=True, return_value=response) as request:
            location = begin_logout()
        self.assertEqual(location, "https://identity.test/logout?request=opaque")
        self.assertEqual(request.call_args.args[1], "https://identity.test/oauth/logout-request")
        self.assertEqual(
            request.call_args.kwargs["data"]["post_logout_redirect_uri"],
            "https://agent.test/",
        )
        self.assertFalse(request.call_args.args[0].trust_env)

    def test_logout_url_keeps_whatever_address_the_identity_service_returns(self):
        class _Http:
            def __init__(self, logout_url):
                self.logout_url = logout_url

            def post(self, url, data=None, timeout=None, allow_redirects=None):
                return _Response({"logout_url": self.logout_url})

            def close(self):
                return None

        for logout_url in (
            "http://localhost:8090/logout?request=opaque",
            "http://127.0.0.1:8090/logout?request=opaque",
            "http://192.168.164.46:8090/logout?request=opaque",
            "https://sso.example.org/cncb/logout?request=opaque",
        ):
            with patch.dict(os.environ, {"AGENT_OAUTH_SERVER_URL": "http://127.0.0.1:8090"}), \
                    patch("auth.oauth._oauth_http", return_value=_Http(logout_url)):
                self.assertEqual(begin_logout(), logout_url)

        with patch("auth.oauth._oauth_http", return_value=_Http("javascript:alert(1)")):
            with self.assertRaises(Exception):
                begin_logout()

    def test_state_is_single_use(self):
        _, state = begin_login("/")
        with patch("auth.oauth.requests.Session.post", return_value=_Response({"access_token": "access"})), \
                patch("auth.oauth.requests.Session.get", return_value=_Response({
                    "user_id": "42", "username": "alice", "sid": "shared-session"
                })):
            complete_login("oauth-code", state, state)
            with self.assertRaises(Exception):
                complete_login("replayed-code", state, state)

    def test_signed_backchannel_logout_revokes_sid(self):
        _, state = begin_login("/")
        with patch("auth.oauth.requests.Session.post", return_value=_Response({"access_token": "access"})), \
                patch("auth.oauth.requests.Session.get", return_value=_Response({
                    "user_id": "42", "username": "alice", "sid": "shared-session"
                })):
            token, _, _ = complete_login("oauth-code", state, state)
        payload = json.dumps(
            {"event": "logout", "sid": "shared-session"},
            separators=(",", ":"), sort_keys=True,
        ).encode()
        signature = hmac.new(("a" * 32).encode(), payload, hashlib.sha256).hexdigest()
        self.assertEqual(consume_backchannel_logout(payload, "sha256=" + signature), 1)
        with self.assertRaises(Exception):
            AuthStore().authenticate(token)

    def test_flexible_host_follows_the_browser_and_keeps_server_calls_local(self):
        class _Http:
            def __init__(self):
                self.posts = []

            def post(self, url, data=None, timeout=None, allow_redirects=None):
                self.posts.append((url, data))
                return _Response({"access_token": "access"})

            def get(self, url, headers=None, timeout=None, allow_redirects=None):
                return _Response({"user_id": "42", "username": "alice", "sid": "shared-session"})

            def close(self):
                return None

        with patch.dict(os.environ, {"AGENT_OAUTH_FLEXIBLE_HOST": "true"}):
            location, state = begin_login("/project", request_origin="http://192.168.1.20:8008")
            ignored, _ = begin_login("/", request_origin="https://evil.example")
        parsed = urlparse(location)
        query = parse_qs(parsed.query)
        self.assertEqual(parsed.scheme, "https")
        self.assertEqual(parsed.netloc, "192.168.1.20")
        self.assertEqual(query["redirect_uri"], ["http://192.168.1.20:8008/auth/oauth/callback"])
        ignored_query = parse_qs(urlparse(ignored).query)
        self.assertEqual(urlparse(ignored).netloc, "identity.test")
        self.assertEqual(ignored_query["redirect_uri"], ["https://agent.test/auth/oauth/callback"])

        http = _Http()
        with patch("auth.oauth._oauth_http", return_value=http):
            complete_login("oauth-code", state, state)
        self.assertEqual(http.posts[0][1]["redirect_uri"], "http://192.168.1.20:8008/auth/oauth/callback")
        self.assertTrue(http.posts[0][0].startswith("https://identity.test/"))

    def test_flexible_host_accepts_a_lan_address(self):
        import importlib.util
        from auth import AuthError

        spec = importlib.util.spec_from_file_location(
            "bioagent_interfaces_auth_flexible",
            Path(__file__).resolve().parents[1] / "interfaces" / "auth.py",
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        class Handler:
            command = "GET"
            headers = {"Host": "192.168.1.20:8008"}
            client_address = ("192.168.1.20", 1234)

        with patch.dict(os.environ, {"AGENT_OAUTH_FLEXIBLE_HOST": "true"}):
            module._check_origin(Handler())
        Handler.headers = {"Host": "evil.example"}
        with patch.dict(os.environ, {"AGENT_OAUTH_FLEXIBLE_HOST": "true"}):
            with self.assertRaises(AuthError):
                module._check_origin(Handler())

    def test_anonymous_home_redirects_straight_to_login(self):
        from interfaces.web import AgentRequestHandler

        server = ThreadingHTTPServer(("127.0.0.1", 0), AgentRequestHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(lambda: thread.join(timeout=2))
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)

        def get(path: str, cookie: str = "") -> tuple[int, str, str]:
            connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
            headers = {"Host": "agent.test"}
            if cookie:
                headers["Cookie"] = cookie
            connection.request("GET", path, headers=headers)
            response = connection.getresponse()
            response.read()
            location = response.getheader("Location") or ""
            set_cookie = response.getheader("Set-Cookie") or ""
            status = response.status
            connection.close()
            return status, location, set_cookie

        status, location, _ = get("/")
        self.assertEqual(status, 302)
        self.assertTrue(location.startswith("/auth/oauth/login?"), location)
        self.assertEqual(parse_qs(urlparse(location).query)["return_to"], ["/"])

        status, location, _ = get("/index.html?logged_out=1&tab=files")
        self.assertEqual(status, 302)
        self.assertEqual(parse_qs(urlparse(location).query)["return_to"], ["/?tab=files"])

        AuthStore().add_user("alice", "alice-password-123")
        token, _ = AuthStore().login("alice", "alice-password-123", "127.0.0.1")
        status, location, _ = get("/", cookie="bioagent_session=" + token)
        self.assertEqual(status, 302)
        self.assertIn("/auth/oauth/login", location)

        prefix = "/OneMicro/agent"
        with patch.dict(os.environ, {
            "AGENT_PUBLIC_BASE_URL": "https://agent.test" + prefix,
            "AGENT_OAUTH_REDIRECT_URI": "",
            "AGENT_OAUTH_PUBLIC_URL": "https://identity.test/OneMicro/oauth",
            "AGENT_OAUTH_SERVER_URL": "http://127.0.0.1:8090",
        }):
            status, login, _ = get("/?tab=files")
            self.assertEqual(status, 302)
            self.assertTrue(login.startswith(prefix + "/auth/oauth/login?"))
            status, authorization, cookie = get(login.removeprefix(prefix))
            self.assertEqual(status, 302)
            self.assertTrue(authorization.startswith("https://identity.test/OneMicro/oauth/authorize?"))
            self.assertIn(f"Path={prefix}/auth/oauth/callback", cookie)
            state = parse_qs(urlparse(authorization).query)["state"][0]
            with patch("auth.oauth.requests.Session.post", return_value=_Response({"access_token": "access"})) as exchange, \
                    patch("auth.oauth.requests.Session.get", return_value=_Response({
                        "user_id": "42", "username": "sso-user", "sid": "shared-session",
                    })):
                status, destination, session_cookie = get(
                    f"/auth/oauth/callback?code=oauth-code&state={state}", cookie.split(";", 1)[0],
                )
            self.assertEqual(exchange.call_args.args[0], "http://127.0.0.1:8090/oauth/token")
            self.assertEqual(status, 302)
            self.assertEqual(destination, prefix + "/?tab=files")
            self.assertTrue(session_cookie.startswith("bioagent_session="))

    def _start_auth_callback_server(self):
        import importlib.util
        from http.server import BaseHTTPRequestHandler

        spec = importlib.util.spec_from_file_location(
            "bioagent_interfaces_auth_recovery",
            Path(__file__).resolve().parents[1] / "interfaces" / "auth.py",
        )
        auth_http = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(auth_http)

        class _TestHandler(BaseHTTPRequestHandler):
            def end_headers(self) -> None:
                cookies = getattr(self, "_auth_cookie", None)
                if isinstance(cookies, (list, tuple)):
                    for cookie in cookies:
                        if cookie:
                            self.send_header("Set-Cookie", cookie)
                elif cookies:
                    self.send_header("Set-Cookie", cookies)
                super().end_headers()

            def log_message(self, *_args) -> None:
                return

            def _send_json(self, payload: dict, status: int = 200) -> None:
                body = json.dumps(payload).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            @auth_http.authenticated_request
            def do_GET(self) -> None:
                self._send_json({"ok": True})

        server = ThreadingHTTPServer(("127.0.0.1", 0), _TestHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(lambda: thread.join(timeout=2))
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)

        def get(path: str, cookie: str = "") -> tuple[int, str, list[str], bytes]:
            connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
            headers = {"Host": "agent.test"}
            if cookie:
                headers["Cookie"] = cookie
            connection.request("GET", path, headers=headers)
            response = connection.getresponse()
            body = response.read()
            location = response.getheader("Location") or ""
            set_cookies = response.headers.get_all("Set-Cookie") or []
            status = response.status
            connection.close()
            return status, location, set_cookies, body

        return get

    def test_login_expired_callback_restarts_oauth_and_preserves_return_to(self):
        import time as time_mod
        from auth.store import database

        get = self._start_auth_callback_server()
        status, auth_url, cookies, _ = get("/auth/oauth/login?return_to=/sessions?view=recent")
        self.assertEqual(status, 302)
        self.assertEqual(len(cookies), 1)
        old_state = parse_qs(urlparse(auth_url).query)["state"][0]

        with database(Path(os.environ["AGENT_AUTH_DB"])) as db:
            db.execute(
                "UPDATE oauth_client_states SET expires_at=? WHERE digest=?",
                (time_mod.time() - 36000, hashlib.sha256(old_state.encode()).hexdigest()),
            )

        status, retry_url, retry_cookies, _ = get(
            f"/auth/oauth/callback?error=login_expired&state={old_state}"
        )
        self.assertEqual(status, 302)
        self.assertTrue(retry_url.startswith("https://identity.test/authorize?"), retry_url)
        new_state = parse_qs(urlparse(retry_url).query)["state"][0]
        self.assertTrue(new_state.startswith("r1."), new_state)
        self.assertTrue(any(c.startswith(f"bioagent_oauth_state={new_state};") for c in retry_cookies))
        self.assertTrue(any(c.startswith("bioagent_oauth_retry=1;") for c in retry_cookies))

        cookie_header = "; ".join(c.split(";", 1)[0] for c in retry_cookies)
        with patch("auth.oauth.requests.Session.post", return_value=_Response({"access_token": "access"})), \
                patch("auth.oauth.requests.Session.get", return_value=_Response({
                    "user_id": "42", "username": "alice", "sid": "shared-session",
                })):
            status, destination, done_cookies, _ = get(
                f"/auth/oauth/callback?code=fresh-code&state={new_state}",
                cookie=cookie_header,
            )
        self.assertEqual(status, 302)
        self.assertEqual(destination, "/sessions?view=recent")
        self.assertTrue(done_cookies[0].startswith("bioagent_session="))
        self.assertTrue(any("bioagent_oauth_retry=;" in c and "Max-Age=0" in c for c in done_cookies))

    def test_login_expired_callback_stops_immediate_loop_and_recovers_after_expiry(self):
        import time as time_mod
        from auth.store import database

        get = self._start_auth_callback_server()
        _, retry_url, retry_cookies, _ = get("/auth/oauth/callback?error=login_expired&state=stale-state")
        retry_state = parse_qs(urlparse(retry_url).query)["state"][0]
        retry_cookie = next(c.split(";", 1)[0] for c in retry_cookies if c.startswith("bioagent_oauth_retry="))

        # Immediate repeat with retry cookie stops the loop.
        status, _, cleared_cookies, body = get(
            f"/auth/oauth/callback?error=login_expired&state={retry_state}",
            cookie=retry_cookie,
        )
        self.assertEqual(status, 401)
        self.assertIn(b"expired", body.lower())
        self.assertTrue(any("bioagent_oauth_retry=;" in c and "Max-Age=0" in c for c in cleared_cookies))

        # Immediate repeat even without cookies stops the loop via recent r1. state.
        _, retry_url2, _, _ = get("/auth/oauth/callback?error=login_expired&state=stale-state-2")
        retry_state2 = parse_qs(urlparse(retry_url2).query)["state"][0]
        status, _, _, _ = get(f"/auth/oauth/callback?error=login_expired&state={retry_state2}")
        self.assertEqual(status, 401)

        # Once a retried login page itself expires later (>10 min), recovery works again.
        _, retry_url3, _, _ = get("/auth/oauth/callback?error=login_expired&state=stale-state-3")
        retry_state3 = parse_qs(urlparse(retry_url3).query)["state"][0]
        with database(Path(os.environ["AGENT_AUTH_DB"])) as db:
            db.execute(
                "UPDATE oauth_client_states SET expires_at=? WHERE digest=?",
                (time_mod.time() - 60, hashlib.sha256(retry_state3.encode()).hexdigest()),
            )
        status, retry_url4, _, _ = get(f"/auth/oauth/callback?error=login_expired&state={retry_state3}")
        self.assertEqual(status, 302)
        self.assertTrue(retry_url4.startswith("https://identity.test/authorize?"), retry_url4)

    def test_login_expired_when_already_signed_in_and_state_mismatch_with_code(self):
        from auth.oauth import _create_login

        get = self._start_auth_callback_server()
        token, _ = _create_login("42", "alice", "alice@example.org", "sid-1")
        status, destination, _, _ = get(
            "/auth/oauth/callback?error=login_expired&state=old-state",
            cookie=f"bioagent_session={token}",
        )
        self.assertEqual(status, 302)
        self.assertEqual(destination, "/")

        # State cookie missing/expired right as broker returned a code -> restart OAuth once.
        status, retry_url, retry_cookies, _ = get(
            "/auth/oauth/callback?code=late-code&state=expired-state"
        )
        self.assertEqual(status, 302)
        self.assertTrue(retry_url.startswith("https://identity.test/authorize?"), retry_url)
        self.assertTrue(any(c.startswith("bioagent_oauth_retry=1;") for c in retry_cookies))

        # Non-expired OAuth errors still fail explicitly.
        status, _, _, body = get("/auth/oauth/callback?error=access_denied&state=any-state")
        self.assertEqual(status, 401)
        self.assertIn(b"The identity service declined the sign-in request.", body)


if __name__ == "__main__":
    unittest.main()
