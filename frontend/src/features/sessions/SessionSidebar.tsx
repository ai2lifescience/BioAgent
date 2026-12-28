import { useEffect, useMemo, useRef, useState } from 'react';
import type { KeyboardEvent as ReactKeyboardEvent } from 'react';
import type { SessionSummary } from '../../types';
import { AgentIcon, LineIcon, type LineIconName } from '../../components/icons';
import { useAuth } from '../../components/AuthGate';

export interface SessionSidebarProps {
  sessions: SessionSummary[];
  activeId: string;
  collapsed?: boolean;
  mobileOpen?: boolean;
  disabled?: boolean;
  creating?: boolean;
  statuses?: Record<string, string>;
  theme?: 'light' | 'dark';
  onToggleTheme?: () => void;
  onToggle: () => void;
  onMobileClose?: () => void;
  onSelect: (id: string) => void | Promise<void>;
  onNew: () => void | Promise<void>;
  onRename: (id: string, title: string) => void | Promise<void>;
  onPin: (id: string, pinned: boolean) => void | Promise<void>;
  onDelete: (id: string) => void | Promise<void>;
}

function Icon({ name, size = 16 }: { name: LineIconName; size?: number }) {
  return <LineIcon name={name} size={size} />;
}

function formatTime(value: string | undefined) {
  if (!value) return 'No activity';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? 'No activity' : date.toLocaleString([], { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
}

function dateBucket(item: SessionSummary): 'Pinned' | 'Today' | 'Previous 7 days' | 'Older' {
  if (item.pinned) return 'Pinned';
  const ts = new Date(item.updated_at || item.created_at).getTime();
  if (Number.isNaN(ts)) return 'Older';
  const now = new Date();
  const startOfToday = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
  if (ts >= startOfToday) return 'Today';
  if (ts >= startOfToday - 6 * 86400_000) return 'Previous 7 days';
  return 'Older';
}

export function SessionSidebar({
  sessions, activeId, collapsed = false, mobileOpen = false, disabled = false, creating = false, statuses = {},
  theme = 'light', onToggleTheme, onToggle, onMobileClose, onSelect, onNew, onRename, onPin, onDelete,
}: SessionSidebarProps) {
  const auth = useAuth();
  const [search, setSearch] = useState('');
  const [menuId, setMenuId] = useState<string | null>(null);
  const [menuUp, setMenuUp] = useState(false);
  const [renameId, setRenameId] = useState<string | null>(null);
  const [renameValue, setRenameValue] = useState('');
  const [deleteId, setDeleteId] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState('');
  const renameRef = useRef<HTMLInputElement>(null);

  const ordered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return [...sessions]
      .filter(item => !q || (item.title || 'New chat').toLowerCase().includes(q))
      .sort((left, right) => {
        if (Boolean(left.pinned) !== Boolean(right.pinned)) return left.pinned ? -1 : 1;
        return new Date(right.updated_at || right.created_at).getTime() - new Date(left.updated_at || left.created_at).getTime();
      });
  }, [sessions, search]);

  const grouped = useMemo(() => {
    const order: Array<'Pinned' | 'Today' | 'Previous 7 days' | 'Older'> = ['Pinned', 'Today', 'Previous 7 days', 'Older'];
    const map = new Map<string, SessionSummary[]>();
    for (const label of order) map.set(label, []);
    for (const item of ordered) map.get(dateBucket(item))!.push(item);
    return order.map(label => [label, map.get(label)!] as const).filter(([, items]) => items.length > 0);
  }, [ordered]);

  const session = (id: string | null) => sessions.find(item => item.id === id);
  const closeMobile = () => { if (mobileOpen) onMobileClose?.(); };
  const closeActions = () => { setMenuId(null); setRenameId(null); setDeleteId(null); };

  useEffect(() => { if (renameId) renameRef.current?.focus(); }, [renameId]);
  useEffect(() => {
    setMenuId(null); setRenameId(null); setDeleteId(null);
  }, [activeId, disabled, collapsed, mobileOpen]);
  useEffect(() => {
    if (!menuId) return;
    const closeOutsideMenu = (event: PointerEvent) => {
      if (!(event.target instanceof Element) || !event.target.closest('.session-menu, .session-more')) setMenuId(null);
    };
    document.addEventListener('pointerdown', closeOutsideMenu);
    return () => document.removeEventListener('pointerdown', closeOutsideMenu);
  }, [menuId]);
  useEffect(() => {
    const close = (event: globalThis.KeyboardEvent) => { if (event.key === 'Escape') { setMenuId(null); setRenameId(null); setDeleteId(null); } };
    window.addEventListener('keydown', close); return () => window.removeEventListener('keydown', close);
  }, []);

  const run = async (id: string, action: () => void | Promise<void>) => {
    setError(''); setBusyId(id);
    try { await action(); setMenuId(null); setRenameId(null); setDeleteId(null); }
    catch (caught) { setError(caught instanceof Error ? caught.message : 'Could not update this chat.'); }
    finally { setBusyId(null); }
  };
  const beginRename = (item: SessionSummary) => { setError(''); setMenuId(null); setDeleteId(null); setRenameId(item.id); setRenameValue(item.title || 'New chat'); };
  const submitRename = (event?: ReactKeyboardEvent<HTMLInputElement>) => {
    if (event?.key === 'Escape') { setRenameId(null); return; }
    if (event?.key === 'Enter') event.preventDefault(); else if (event) return;
    const value = renameValue.replace(/\s+/g, ' ').trim().slice(0, 80);
    const item = session(renameId);
    if (!item || !value || value === item.title) { setRenameId(null); return; }
    void run(item.id, () => onRename(item.id, value));
  };

  const userName = auth?.user?.name || 'bioagent';
  const showSignOut = Boolean(auth && auth.mode !== 'singleuser' && auth.user);

  return <aside className={`left-sidebar ${collapsed ? 'sidebar-collapsed' : ''} ${mobileOpen ? 'mobile-open' : ''}`} aria-label="Conversation navigation">
    <div className="brand">
      <div className="robot-mark" aria-hidden="true"><AgentIcon size={40} /></div>
      <div className="brand-copy"><strong>Pipeline2Agent</strong><span>Bioinformatics workspace</span></div>
      <button className="collapse-button" type="button" onClick={() => { closeActions(); onToggle(); }} aria-expanded={!collapsed} aria-label={collapsed ? 'Expand conversations' : 'Collapse conversations'}><Icon name="chevron" /></button>
    </div>
    {mobileOpen && onMobileClose && <button className="sidebar-scrim" type="button" aria-label="Close navigation" onClick={onMobileClose} />}
    <div className="side-content">
      <button className="new-chat" type="button" disabled={disabled || creating} onClick={() => { closeActions(); setError(''); void Promise.resolve(onNew()).then(closeMobile).catch(caught => setError(caught instanceof Error ? caught.message : 'Could not create a new chat.')); }}><Icon name="plus" /><span>New chat</span></button>
      <section className="panel sessions-panel" aria-labelledby="sessions-heading">
        <div className="panel-heading"><div><span id="sessions-heading" className="eyebrow">Conversations</span><span className="panel-subtitle">{search.trim() ? `${ordered.length} of ${sessions.length}` : `${sessions.length} saved`}</span></div></div>
        <div className="session-search">
          <Icon name="search" size={14} />
          <input value={search} onChange={event => setSearch(event.target.value)} placeholder="Search chats…" aria-label="Search conversations" />
          {search && <button type="button" className="session-search-clear" onClick={() => setSearch('')} aria-label="Clear search"><Icon name="close" size={13} /></button>}
        </div>
        {error && <div className="session-action-error" role="status">{error}</div>}
        <div className="session-list" role="list">
          {grouped.length ? grouped.map(([groupLabel, items]) => <div className="session-group" key={groupLabel}>
            <div className="session-group-label">{groupLabel}</div>
            {items.map(item => {
              const state = statuses[item.id];
              const protectedSession = ['queued', 'running', 'cancelling', 'pending_approval', 'uploading', 'reconnecting'].includes(state);
              const selected = activeId === item.id; const actionBusy = busyId === item.id;
              return <div key={item.id} className={`session-row ${selected ? 'active' : ''}`} role="listitem" data-session-id={item.id}>
                {renameId === item.id ? <form className="session-rename" onSubmit={event => { event.preventDefault(); submitRename(); }}>
                  <input ref={renameRef} value={renameValue} maxLength={80} aria-label="Chat name" onChange={event => setRenameValue(event.target.value)} onKeyDown={submitRename} disabled={actionBusy} />
                  <button type="submit" disabled={actionBusy || !renameValue.trim()}>Save</button><button type="button" onClick={() => setRenameId(null)}>Cancel</button>
                </form> : <>
                  <button className="session-button" type="button" disabled={disabled || actionBusy} onClick={() => { closeActions(); setError(''); void Promise.resolve(onSelect(item.id)).catch(caught => setError(caught instanceof Error ? caught.message : 'Could not open this chat.')); closeMobile(); }}>
                    <strong>{item.title || 'New chat'}</strong>{state && state !== 'idle' && <span className={`session-run-status status-${state}`} role="status">{({ queued: 'Queued', running: 'Running', cancelling: 'Stopping', cancelled: 'Stopped', pending_approval: 'Needs approval', uploading: 'Uploading', reconnecting: 'Reconnecting', succeeded: 'Completed', failed: 'Failed' } as Record<string, string>)[state]}</span>}<span>{formatTime(item.updated_at)} · {item.message_count || item.messages?.length || 0} {Number(item.message_count || item.messages?.length || 0) === 1 ? 'message' : 'messages'}</span>
                  </button>
                  {item.pinned && <span className="pinned" title="Pinned"><Icon name="pin" size={12} /></span>}
                  <button className="session-more" type="button" disabled={disabled || actionBusy || protectedSession} aria-haspopup="menu" aria-expanded={menuId === item.id} aria-label={`Actions for ${item.title || 'chat'}`} onClick={event => {
                    if (menuId === item.id) { setMenuId(null); return; }
                    const rect = event.currentTarget.getBoundingClientRect();
                    setMenuUp(window.innerHeight - rect.bottom < 190);
                    setMenuId(item.id);
                  }}><Icon name="more" /></button>
                  {menuId === item.id && <div className={`session-menu ${menuUp ? 'open-up' : ''}`} role="menu">
                    <button type="button" role="menuitem" onClick={() => void run(item.id, () => onPin(item.id, !item.pinned))}><Icon name="pin" size={15} />{item.pinned ? 'Unpin chat' : 'Pin chat'}</button>
                    <button type="button" role="menuitem" onClick={() => beginRename(item)}><Icon name="edit" size={15} />Rename chat</button>
                    <button type="button" role="menuitem" className="danger" onClick={() => { setMenuId(null); setDeleteId(item.id); }}><Icon name="trash" size={15} />Delete chat</button>
                  </div>}
                  {deleteId === item.id && <div className="session-delete-confirm" role="alertdialog" aria-label="Delete chat confirmation"><span>Delete this chat?</span><button type="button" onClick={() => void run(item.id, () => onDelete(item.id))} disabled={actionBusy || protectedSession}>Delete</button><button type="button" onClick={() => setDeleteId(null)}>Cancel</button></div>}
                </>}
              </div>;
            })}
          </div>) : <div className="session-empty">{search.trim() ? 'No matching conversations.' : 'Your conversations will appear here.'}</div>}
        </div>
      </section>
    </div>
    <footer className="sidebar-footer">
      <div className="sidebar-user" title={userName}>
        <span className="sidebar-avatar" aria-hidden="true">{userName.slice(0, 1).toUpperCase()}</span>
        <span className="sidebar-username">{userName}</span>
      </div>
      <div className="sidebar-footer-actions">
        {onToggleTheme && <button type="button" className="sidebar-icon-btn" onClick={onToggleTheme} aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'} title={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}><Icon name={theme === 'dark' ? 'sun' : 'moon'} size={15} /></button>}
        {showSignOut && <button type="button" className="sidebar-signout" disabled={auth?.busy} onClick={() => void auth?.logout()} aria-label="Sign out" title="Sign out"><Icon name="logout" size={15} /><span>Sign out</span></button>}
      </div>
      {auth?.error && <div className="session-action-error" role="alert">{auth.error}</div>}
    </footer>
  </aside>;
}

export { SessionSidebar as Sidebar };
