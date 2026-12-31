import { createContext, useContext, useEffect, useLayoutEffect, useRef, useState, type FormEvent, type ReactNode } from 'react';
import './auth.css';
import { applicationUrl } from '../applicationUrl';

export interface AuthContextValue {
  mode: 'singleuser' | 'multiuser' | 'cas' | 'oauth';
  user: { id: string; name: string } | null;
  busy: boolean;
  error: string;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);
export function useAuth() { return useContext(AuthContext); }

type Status = {
  mode: 'singleuser' | 'multiuser' | 'cas' | 'oauth';
  registration_enabled?: boolean;
  login_url?: string | null;
  user: { id: string; name: string } | null;
};
const CHANGE_KEY = 'bioagent.auth.changed';
const endpoint = (path: string) => applicationUrl(`auth/${path}`);

// Covers normal API requests, streaming handshakes, and iframe bridge calls.
// Credentials stay in an HttpOnly cookie and never enter model context.
export function installAuthEvents() {
  const original = window.fetch.bind(window);
  window.fetch = async (...args: Parameters<typeof fetch>) => {
    const response = await original(...args);
    if (response.status === 401 && !new URL(response.url).pathname.includes('/auth/')) {
      window.dispatchEvent(new Event('bioagent-auth-expired'));
    }
    return response;
  };
}

export function AuthGate({ children, hideTopBar = false }: { children: ReactNode; hideTopBar?: boolean }) {
  const [status, setStatus] = useState<Status | null>(null);
  const [error, setError] = useState('');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [registering, setRegistering] = useState(false);
  const [confirmPassword, setConfirmPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const generation = useRef(0);
  const oauthStarted = useRef(false);
  useEffect(() => {
    let alive = true;
    const refresh = async () => {
      const version = ++generation.current;
      try {
        const response = await fetch(endpoint('status'), { cache: 'no-store' });
        if (!response.ok) throw new Error('Could not check your login.');
        const next = await response.json() as Status;
        if (alive && version === generation.current) { setStatus(next); setError(''); }
      } catch (e) {
        if (alive && version === generation.current) { setStatus(null); setError((e as Error).message); }
      }
    };
    const expired = () => {
      ++generation.current;
      setStatus(previous => previous && previous.mode !== 'singleuser'
        ? { ...previous, user: null } : previous);
      setPassword('');
    };
    const changed = (event: StorageEvent) => {
      if (event.key === CHANGE_KEY) { setStatus(null); void refresh(); }
    };
    const onInterval = () => {
      if (document.visibilityState !== 'hidden') { void refresh(); }
    };
    const onVisibility = () => {
      if (document.visibilityState === 'visible') { void refresh(); }
    };
    const timer = window.setInterval(onInterval, 30000);
    window.addEventListener('focus', refresh);
    document.addEventListener('visibilitychange', onVisibility);
    window.addEventListener('storage', changed);
    window.addEventListener('bioagent-auth-expired', expired);
    void refresh();
    return () => {
      alive = false;
      window.clearInterval(timer);
      window.removeEventListener('focus', refresh);
      document.removeEventListener('visibilitychange', onVisibility);
      window.removeEventListener('storage', changed);
      window.removeEventListener('bioagent-auth-expired', expired);
    };
  }, []);
  const startOAuthLogin = () => {
    const target = status?.login_url || '/auth/oauth/login';
    const url = new URL(applicationUrl(target));
    const returnUrl = new URL(window.location.href);
    returnUrl.searchParams.delete('logged_out');
    url.searchParams.set('return_to', returnUrl.pathname + returnUrl.search + returnUrl.hash);
    window.location.assign(url.toString());
  };
  const loggedOut = new URLSearchParams(window.location.search).get('logged_out') === '1';
  const externalLogin = (status?.mode === 'cas' || status?.mode === 'oauth') && !status.user && !loggedOut;
  useLayoutEffect(() => {
    if (externalLogin && !oauthStarted.current) {
      oauthStarted.current = true;
      startOAuthLogin();
    }
  }, [externalLogin, status]);
  const announce = () => {
    ++generation.current;
    localStorage.removeItem('agent.web.active_session_id.v1');
    // This is a notification marker, not a credential; randomUUID is absent on LAN HTTP.
    localStorage.setItem(CHANGE_KEY, `${Date.now()}-${Math.random()}`);
  };
  const login = async (event: FormEvent) => {
    event.preventDefault(); ++generation.current; setBusy(true); setError('');
    try {
      if (registering && password !== confirmPassword) throw new Error('Passwords do not match.');
      const response = await fetch(endpoint(registering ? 'register' : 'login'), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ username, password }) });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.error || 'Sign-in failed.');
      setPassword(''); setConfirmPassword(''); setStatus(previous => ({ ...previous, mode: 'multiuser', user: payload.user })); announce();
    } catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  };
  const logout = async () => {
    if (status?.mode === 'cas' || status?.mode === 'oauth') {
      setBusy(true);
      try {
        const logoutEndpoint = status.mode === 'oauth' ? endpoint('logout') : endpoint('cas/logout');
        const response = await fetch(logoutEndpoint, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: '{}'
        });
        const payload = await response.json();
        if (!response.ok) throw new Error(payload.error || 'Sign-out failed.');
        if (typeof payload.logout_url !== 'string' || !payload.logout_url) {
          throw new Error('Identity service did not return a logout URL.');
        }
        announce();
        window.location.assign(payload.logout_url);
      } catch (e) {
        setError((e as Error).message);
        setBusy(false);
      }
      return;
    }
    ++generation.current;
    setBusy(true);
    try {
      const response = await fetch(endpoint('logout'), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
      if (!response.ok && response.status !== 401) throw new Error('Sign-out failed. Please try again.');
      setStatus(previous => previous ? { ...previous, user: null } : previous);
      setPassword(''); setConfirmPassword(''); setRegistering(false); announce();
    } catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  };
  if (!status) return <main className="auth-screen"><p role="status">{error || 'Connecting…'}</p>{error && <button onClick={() => window.location.reload()}>Retry</button>}</main>;
  if ((status.mode === 'cas' || status.mode === 'oauth') && !status.user) {
    if (!loggedOut) return <main className="auth-screen"><p role="status">Redirecting to sign-in…</p></main>;
    return <main className="auth-screen"><section className="auth-card">
      <h1>Sign in to Pipeline2Agent</h1><p>Use your CNCB account to continue.</p>
      {error && <p role="alert">{error}</p>}
      <button disabled={busy} onClick={startOAuthLogin}>Continue with CNCB SSO</button>
    </section></main>;
  }
  if (!status.user) return <main className="auth-screen"><form className="auth-card" onSubmit={login}>
    <h1>{registering ? 'Create your account' : 'Sign in to Pipeline2Agent'}</h1><p>Your conversations and files stay with your account.</p>
    <label>Username<input autoComplete="username" required maxLength={100} pattern={registering ? '[A-Za-z0-9_.@\\-]+' : undefined} value={username} onChange={event => setUsername(event.target.value)} /></label>
    <label>Password<input type="password" autoComplete={registering ? 'new-password' : 'current-password'} required minLength={registering ? 12 : undefined} maxLength={1024} value={password} onChange={event => setPassword(event.target.value)} /></label>
    {registering && <><p>Use at least 12 characters.</p><label>Confirm password<input type="password" autoComplete="new-password" required value={confirmPassword} onChange={event => setConfirmPassword(event.target.value)} /></label></>}
    {error && <p role="alert">{error}</p>}<button disabled={busy} type="submit">{busy ? 'Please wait…' : registering ? 'Create account' : 'Sign in'}</button>
    {status.registration_enabled && <button className="auth-switch" type="button" disabled={busy} onClick={() => { setRegistering(!registering); setError(''); setPassword(''); setConfirmPassword(''); }}>{registering ? 'Already registered? Sign in' : 'Create account'}</button>}
  </form></main>;
  return <AuthContext.Provider value={{ mode: status.mode, user: status.user, busy, error, logout }}>
    <div className="auth-shell" key={status.user.id}>
      {!hideTopBar && status.mode !== 'singleuser' && <div className="auth-bar"><span>{status.user.name}</span>{error && <span role="alert">{error}</span>}<button disabled={busy} onClick={logout}>Sign out</button></div>}
      <div className="auth-content">{children}</div>
    </div>
  </AuthContext.Provider>;
}
