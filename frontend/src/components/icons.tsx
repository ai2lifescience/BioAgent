import { useId } from 'react';

/**
 * Shared visual language for the product.  This is the same blue robot mark
 * used by the original vanilla app and the embed launcher.  Keeping it in one
 * component prevents the shell, assistant and website demo from drifting into
 * different logos as each feature evolves.
 */
export function AgentIcon({ size = 40, className = '', title }: { size?: number; className?: string; title?: string }) {
  const rawId = useId();
  const gradientId = `agent-screen-${rawId.replace(/[^a-zA-Z0-9_-]/g, '')}`;
  return (
    <svg
      className={`agent-icon ${className}`.trim()}
      width={size}
      height={size}
      viewBox="0 0 512 512"
      fill="none"
      role={title ? 'img' : undefined}
      aria-label={title}
      aria-hidden={title ? undefined : true}
    >
      {title ? <title>{title}</title> : null}
      <defs>
        <linearGradient id={gradientId} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#159BEA" />
          <stop offset="1" stopColor="#1486D8" />
        </linearGradient>
      </defs>
      <path d="M256 112c-4-38 10-58 34-67" stroke="#25283A" strokeWidth="10" strokeLinecap="round" />
      <circle cx="300" cy="40" r="18" fill="#159BEA" stroke="#25283A" strokeWidth="8" />
      <rect x="79" y="164" width="35" height="118" rx="17" fill="#D3D2D1" stroke="#25283A" strokeWidth="9" />
      <rect x="398" y="164" width="35" height="118" rx="17" fill="#D3D2D1" stroke="#25283A" strokeWidth="9" />
      <rect x="101" y="126" width="310" height="213" rx="48" fill={`url(#${gradientId})`} stroke="#25283A" strokeWidth="10" />
      <path d="M128 162c23-19 52-27 87-27h94c34 0 62 8 77 25" stroke="#63C6F3" strokeWidth="9" strokeLinecap="round" opacity=".7" />
      <rect x="181" y="204" width="13" height="52" rx="6.5" fill="#202332" />
      <rect x="318" y="204" width="13" height="52" rx="6.5" fill="#202332" />
      <ellipse cx="166" cy="275" rx="23" ry="12" fill="#F58FAE" />
      <ellipse cx="346" cy="275" rx="23" ry="12" fill="#F58FAE" />
      <path d="M241 275c7 9 23 9 30 0" stroke="#63D2F5" strokeWidth="8" strokeLinecap="round" />
      <path d="M104 319c-23 17-28 44-14 61 9 11 23 11 30 1l20-31" fill="#D3D2D1" stroke="#25283A" strokeWidth="9" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M408 319c23 17 28 44 14 61-9 11-23 11-30 1l-20-31" fill="#D3D2D1" stroke="#25283A" strokeWidth="9" strokeLinecap="round" strokeLinejoin="round" />
      <rect x="171" y="331" width="170" height="105" rx="25" fill="#F1F0ED" stroke="#25283A" strokeWidth="9" />
      <rect x="224" y="352" width="64" height="53" rx="8" fill="#168EDC" stroke="#25283A" strokeWidth="7" />
      <rect x="244" y="368" width="24" height="18" rx="3" fill="#82D8F5" />
      <path d="M190 433v39c0 9 7 16 16 16h31v-55" fill="#C9C8C6" stroke="#25283A" strokeWidth="9" strokeLinejoin="round" />
      <path d="M322 433v39c0 9-7 16-16 16h-31v-55" fill="#C9C8C6" stroke="#25283A" strokeWidth="9" strokeLinejoin="round" />
    </svg>
  );
}

export type LineIconName =
  | 'plus' | 'chevron' | 'more' | 'pin' | 'edit' | 'trash' | 'clip' | 'arrow' | 'refresh' | 'close'
  | 'search' | 'copy' | 'check' | 'sun' | 'moon' | 'eye' | 'logout' | 'down'
  | 'dna' | 'cube' | 'book' | 'chart' | 'filter' | 'sparkles'
  | 'download' | 'sidebar' | 'import' | 'expand' | 'shrink';

export function LineIcon({ name, size = 18, className = '' }: { name: LineIconName; size?: number; className?: string }) {
  const paths: Record<LineIconName, string> = {
    plus: 'M12 5v14M5 12h14',
    chevron: 'm9 18 6-6-6-6',
    more: 'M5 12h.01M12 12h.01M19 12h.01',
    pin: 'M12 17v5M7 5h10l-1 6 3 3H5l3-3-1-6z',
    edit: 'm4 16.5-.8 4.3 4.3-.8L19 8.5 15.5 5 4 16.5ZM13.8 6.7l3.5 3.5',
    trash: 'M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3',
    clip: 'm20.5 11.5-7.9 7.9a5 5 0 0 1-7.1-7.1l8.6-8.6a3.5 3.5 0 1 1 5 5l-8.6 8.6a2 2 0 1 1-2.8-2.8l7.9-7.9',
    arrow: 'M5 12h14M13 6l6 6-6 6',
    refresh: 'M21 12a9 9 0 1 1-2.64-6.36M21 3v6h-6',
    close: 'M6 6l12 12M18 6 6 18',
    search: 'M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16ZM21 21l-4.35-4.35',
    copy: 'M9 9h10a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2ZM5 15H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v1',
    check: 'M20 6 9 17l-5-5',
    sun: 'M12 3v2M12 19v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M3 12h2M19 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8Z',
    moon: 'M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79Z',
    eye: 'M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7ZM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6Z',
    logout: 'M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9',
    down: 'M12 5v14M6 13l6 6 6-6',
    dna: 'M2 15c6.667-6 13.333 0 20-6M9 22c1.798-1.998 2.518-3.995 2.807-5.993M15 2c-1.798 1.998-2.518 3.995-2.807 5.993M17 6l-2.5-2.5M14 8l-1-1M7 18l2.5 2.5M3.5 14.5l.5.5M20 9l.5.5M6.5 12.5l1 1M16.5 10.5l1 1M10 16l1.5 1.5',
    cube: 'M12 2 3 7v10l9 5 9-5V7l-9-5ZM3 7l9 5 9-5M12 22V12',
    book: 'M4 19.5A2.5 2.5 0 0 1 6.5 17H20M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2Z',
    chart: 'M4 20h16M7 16v-5M12 16V7M17 16v-8',
    filter: 'M3 5h18l-7 8v6l-4-2v-4L3 5Z',
    sparkles: 'M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3ZM19 3v4M17 5h4',
    download: 'M12 4v11M7 11l5 5 5-5M5 20h14',
    expand: 'M9 4H4v5M15 4h5v5M4 15v5h5M20 15v5h-5',
    shrink: 'M4 9h5V4M15 4v5h5M4 15h5v5M20 15h-5v5',
    sidebar: 'M4 5a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V5ZM9 3v18',
    import: 'M12 3v12M8 11l4 4 4-4M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2',
  };
  return <svg className={className} width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d={paths[name]} stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" /></svg>;
}
