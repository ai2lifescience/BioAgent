import { useEffect, useId, useMemo, useRef, useState, type KeyboardEvent } from 'react';
import { LineIcon } from '../../components/icons';
import type { RunResult, WorkspaceFile } from '../../types';
import { FilePreview, fileUrl, previewKind } from '../workspace/FilePreview';
import './ChatResults.css';

type ResultFile = WorkspaceFile & { path: string; name: string };

// Names provide short navigation labels before any files are fetched.
// FilePreview chooses the actual viewer from the content of the selected file.
function tabLabel(file: ResultFile, request: string) {
  const stem = file.name.replace(/(?:\.plotly)?\.[^.]+$/i, '').replace(/[_.-]+/g, ' ');
  const kind = previewKind(file);
  if (kind === 'phylo') return 'Tree';
  if (kind === 'plotly') {
    // The historical showcase names its PCA chart cohort_pcoa.plotly.json.
    if (/\bpca\b/i.test(stem) || (/^cohort pcoa$/i.test(stem) && /\bpca\b/.test(request))) return 'PCA';
    if (/\bpcoa\b/i.test(stem)) return 'PCoA';
  }
  if (kind === 'html' && /\b(?:multi|fast)?qc\b|quality control/i.test(stem)) return 'QC report';
  if (kind === 'table') {
    if (/\bamr\b|antimicrobial resistance/i.test(stem)) return 'AMR';
    if (/\babundance\b/i.test(stem)) return 'Abundance';
    if (/\btaxonom(?:y|ic)\b/i.test(stem)) return 'Taxonomy';
    if (/\bvariants?\b/i.test(stem)) return 'Variants';
    if (/\b(?:segments?|coverage|depth)\b/i.test(stem)) return 'Coverage';
  }
  return stem.charAt(0).toUpperCase() + stem.slice(1) || file.name;
}

function resultTabs(files: ResultFile[], result: RunResult) {
  const request = Array.isArray(result.messages)
    ? String(result.messages.find(message => message?.role === 'user')?.content || '').toLowerCase()
    : '';
  const seen = new Map<string, number>();
  const tabs = files.map(file => {
    const label = tabLabel(file, request);
    const count = (seen.get(label) || 0) + 1;
    seen.set(label, count);
    const keyword = label === 'QC report' ? 'qc' : label === 'Variants' ? 'variant' : label.toLowerCase();
    return {
      file, label: count === 1 ? label : `${label} ${count}`,
      requested: request.includes(file.name.toLowerCase()) || request.includes(keyword),
    };
  });
  const requested = tabs.filter(tab => tab.requested);
  return { tabs, initial: requested.length === 1 ? requested[0] : tabs[0] };
}

interface Props { files: ResultFile[]; result: RunResult; sessionId: string }

export function ChatResults({ files, result, sessionId }: Props) {
  const id = useId();
  const panel = useRef<HTMLElement>(null);
  const workspaceButton = useRef<HTMLButtonElement>(null);
  const { tabs, initial } = useMemo(() => resultTabs(files, result), [files, result]);
  const [selected, setSelected] = useState('');
  const [open, setOpen] = useState(true);
  const [visible, setVisible] = useState(false);
  const [mode, setMode] = useState<'inline' | 'fullscreen' | 'workspace'>('inline');
  const [inlineHeight, setInlineHeight] = useState(0);
  const expanded = mode === 'fullscreen';
  const current = tabs.find(tab => tab.file.path === selected) || initial;
  const { file } = current;
  const fullscreenLabel = expanded ? 'Exit full screen' : 'Full screen';

  // Defer older answers and background conversations until they approach the viewport.
  useEffect(() => {
    if (!panel.current || !('IntersectionObserver' in window)) { setVisible(true); return; }
    const observer = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) { setVisible(true); observer.disconnect(); }
    }, { rootMargin: '200px' });
    observer.observe(panel.current);
    return () => observer.disconnect();
  }, []);

  function leaveFullscreen() {
    if (document.fullscreenElement === panel.current) void document.exitFullscreen();
    setMode('inline');
  }

  useEffect(() => {
    if (!expanded) return;
    const onEscape = (event: globalThis.KeyboardEvent) => { if (event.key === 'Escape') leaveFullscreen(); };
    const sync = () => { if (!document.fullscreenElement) setMode('inline'); };
    document.addEventListener('keydown', onEscape);
    document.addEventListener('fullscreenchange', sync);
    return () => {
      document.removeEventListener('keydown', onEscape);
      document.removeEventListener('fullscreenchange', sync);
    };
  }, [expanded]);

  function toggleFullscreen() {
    if (expanded) { leaveFullscreen(); return; }
    setInlineHeight(panel.current?.offsetHeight || 0);
    setMode('fullscreen');
    // Keep an in-page full-window layout in embeds that deny the browser API.
    void panel.current?.requestFullscreen?.().catch(() => undefined);
  }

  function navigate(event: KeyboardEvent<HTMLButtonElement>, index: number) {
    const n = tabs.length;
    const next = { ArrowRight: (index + 1) % n, ArrowLeft: (index + n - 1) % n, Home: 0, End: n - 1 }[event.key];
    if (next === undefined) return;
    event.preventDefault();
    setSelected(tabs[next].file.path);
    document.getElementById(`${id}-tab-${next}`)?.focus();
  }

  return (
    <div style={{ minHeight: mode === 'inline' ? undefined : inlineHeight }}>
      <section ref={panel} className={`chat-results${expanded ? ' is-fullscreen' : ''}`}
        aria-label="Interactive results">
        <header className="chat-results-heading">
          <button type="button" className="chat-results-toggle" aria-expanded={open} aria-controls={id}
            onClick={() => { if (expanded) leaveFullscreen(); setOpen(!open); }}>
            <LineIcon name="chevron" size={15} />
            Interactive results <span>{tabs.length}</span>
          </button>
          {open && <div className="chat-results-actions">
            <button type="button" ref={workspaceButton} title="Open in Workspace" aria-label="Open in Workspace"
              onClick={() => {
                if (expanded) leaveFullscreen();
                else setInlineHeight(panel.current?.offsetHeight || 0);
                setMode('workspace');
              }}>
              <LineIcon name="sidebar" size={16} /><span>Open in Workspace</span>
            </button>
            <a href={fileUrl(sessionId, file.path, true)} download={file.name} aria-label="Download result" title={`Download ${file.name}`}>
              <LineIcon name="download" size={17} />
            </a>
            <button type="button" aria-label={fullscreenLabel} title={fullscreenLabel} onClick={toggleFullscreen}>
              <LineIcon name={expanded ? 'shrink' : 'expand'} size={17} />
            </button>
          </div>}
        </header>
        <div id={id} hidden={!open}>
          {tabs.length > 1 && <div className="chat-results-tabs" role="tablist" aria-label="Result files">
            {tabs.map((tab, index) => (
              <button type="button" role="tab" id={`${id}-tab-${index}`} key={tab.file.path}
                aria-selected={tab === current} aria-controls={`${id}-preview`} tabIndex={tab === current ? 0 : -1}
                title={tab.file.path} onClick={() => setSelected(tab.file.path)} onKeyDown={event => navigate(event, index)}>
                {tab.label}
              </button>
            ))}
          </div>}
          <div id={`${id}-preview`} role={tabs.length > 1 ? 'tabpanel' : 'group'} aria-label={current.label}>
            {visible && open && <FilePreview file={file} sessionId={sessionId} expanded={expanded}
              onClose={mode !== 'workspace' ? undefined : () => {
                setMode('inline');
                workspaceButton.current?.focus({ preventScroll: true });
              }} />}
          </div>
        </div>
      </section>
    </div>
  );
}
