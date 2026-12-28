import { useEffect, useMemo, useRef, useState } from 'react';
import type { DragEvent, KeyboardEvent } from 'react';
import type { WorkspaceFile } from '../../types';
import { workspacePathOf } from '../../types';
import { LineIcon } from '../../components/icons';
import { applicationUrl } from '../../applicationUrl';
import renderMarkdown from '../messages/markdown';
import { TableExplorer } from './TableExplorer';
import { PlotlyViewer } from '../messages/PlotlyViewer';
import { detectTaxonomyTable, TaxonomyViewer } from '../messages/TaxonomyViewer';
import { PhyloTreeViewer } from '../messages/PhyloTreeViewer';
import { detectVariantTable, VariantLollipopViewer } from '../messages/VariantLollipopViewer';

export interface WorkspacePanelProps {
  sessionId: string;
  files: WorkspaceFile[];
  maxFileBytes?: number;
  search: string;
  filter: 'all' | 'uploads' | 'outputs' | string;
  busy?: boolean;
  uploading?: boolean;
  mobileOpen?: boolean;
  onClose?: () => void;
  onSearch: (value: string) => void;
  onFilter: (value: string) => void;
  onUpload: (files: File[]) => void | Promise<void>;
  onRefresh: () => void | Promise<void>;
  onDelete: (path: string) => void | Promise<void>;
}

function bytes(value: number | string | undefined) {
  const size = Number(value || 0);
  if (!size) return '0 B';
  const units = ['B', 'KB', 'MB', 'GB']; const index = Math.min(Math.floor(Math.log(size) / Math.log(1024)), units.length - 1);
  return `${(size / (1024 ** index)).toFixed(index ? 1 : 0)} ${units[index]}`;
}
function cleanName(raw: string) {
  return raw.replace(/^[0-9a-fA-F]{32}_/, '') || raw;
}
function nameOf(file: WorkspaceFile, path: string) {
  return cleanName(file.name || path.split('/').pop() || path);
}
function extOf(name: string) {
  const clean = name.toLowerCase().replace(/\.gz$/, '');
  const parts = clean.split('.');
  return parts.length > 1 ? parts.pop() || '' : '';
}
type FileTone = 'image' | 'table' | 'doc' | 'seq' | 'struct' | 'code' | 'archive' | 'default';
type SortMode = 'default' | 'type' | 'name' | 'size';

const TONE_META: Record<FileTone, { label: string; rank: number }> = {
  image: { label: 'Figures', rank: 0 },
  doc: { label: 'Reports', rank: 1 },
  table: { label: 'Tables', rank: 2 },
  seq: { label: 'Sequences', rank: 3 },
  struct: { label: 'Structures', rank: 4 },
  code: { label: 'Code & Data', rank: 5 },
  archive: { label: 'Archives', rank: 6 },
  default: { label: 'Other', rank: 7 },
};

function badgeOf(name: string, file: WorkspaceFile): { label: string; tone: FileTone } {
  const lower = name.toLowerCase();
  if (lower.endsWith('.plotly.json')) return { label: 'CHART', tone: 'image' };
  const ext = extOf(name);
  if (['png', 'jpg', 'jpeg', 'gif', 'webp', 'svg', 'pdf'].includes(ext)) return { label: ext.toUpperCase(), tone: 'image' };
  if (['csv', 'tsv'].includes(ext)) return { label: ext.toUpperCase(), tone: 'table' };
  if (['md', 'markdown', 'txt', 'html', 'htm', 'docx', 'rtf'].includes(ext)) return { label: ext === 'markdown' ? 'MD' : ext.toUpperCase(), tone: 'doc' };
  if (['nwk', 'newick', 'tree', 'tre'].includes(ext)) return { label: 'TREE', tone: 'seq' };
  if (['fasta', 'fa', 'fna', 'faa', 'fastq', 'fq', 'gff', 'gff3', 'gtf', 'gbk', 'bed', 'vcf', 'bam', 'sam'].includes(ext)) return { label: ext.slice(0, 5).toUpperCase(), tone: 'seq' };
  if (['cif', 'mmcif', 'pdb', 'sdf', 'mol2'].includes(ext)) return { label: ext === 'mmcif' ? 'CIF' : ext.toUpperCase(), tone: 'struct' };
  if (['py', 'r', 'sh', 'wdl', 'json', 'yaml', 'yml', 'log'].includes(ext)) return { label: ext.toUpperCase(), tone: 'code' };
  if (['zip', 'tar', 'gz', 'tgz'].includes(ext)) return { label: ext === 'tgz' ? 'TGZ' : ext.toUpperCase(), tone: 'archive' };
  return { label: (ext || file.kind || 'FILE').slice(0, 5).toUpperCase(), tone: 'default' };
}
type PreviewKind = 'image' | 'markdown' | 'table' | 'html' | 'plotly' | 'phylo' | 'text';
function isPreviewable(name: string, file: WorkspaceFile): PreviewKind | null {
  const path = workspacePathOf(file);
  if (path.startsWith('pipeline-bundles/')) return null;
  const lower = name.toLowerCase();
  const size = Number(file.size || 0);
  if (lower.endsWith('.plotly.json')) return 'plotly';
  if (/\.(?:png|jpe?g|gif|webp|svg)$/.test(lower)) {
    if (file.remote && size > 15 * 1024 * 1024) return null;
    return 'image';
  }
  if (/\.(?:html?)$/.test(lower)) {
    if (size > 15 * 1024 * 1024) return null;
    return 'html';
  }
  if (/\.(?:nwk|newick|tree|tre)$/.test(lower)) return 'phylo';
  if (/\.(?:md|markdown)$/.test(lower)) return 'markdown';
  if (/\.(?:csv|tsv)$/.test(lower)) return 'table';
  if (/\.(?:txt|json|py|sh|wdl|ya?ml|fasta|fa|fna|faa|bed|gff3?|gtf|vcf|log|xml|r|js|ts|css)$/.test(lower)) return 'text';
  return null;
}
function contextOf(file: WorkspaceFile, path: string, disambiguate = false) {
  const parts = path.split('/').filter(Boolean);
  let base = file.remote ? 'remote output' : file.kind || 'file';
  if (path.startsWith('uploads/imported/')) base = 'imported artifact';
  else if (path.startsWith('uploads/examples/')) base = 'example input';
  else if (parts[0] === 'outputs' && parts.length >= 3) base = parts[1].replaceAll('_', ' ');
  if (disambiguate && parts.length >= 3) {
    const parent = parts[parts.length - 2];
    if (parent && parent !== parts[1]) {
      const shortParent = parent.length > 12 ? parent.slice(-8) : parent;
      return `${base} · ${shortParent}`;
    }
  }
  return base;
}
function fileUrl(sessionId: string, path: string, download = false) {
  return applicationUrl(`workspace/file?session_id=${encodeURIComponent(sessionId)}&path=${encodeURIComponent(path)}${download ? '&download=1' : ''}`);
}
function parseDelimited(text: string, sep: string): string[][] {
  const rows: string[][] = [];
  for (const line of text.replace(/\r\n/g, '\n').split('\n')) {
    if (!line.trim()) continue;
    if (sep === '\t') {
      rows.push(line.split('\t'));
    } else {
      const cells: string[] = [];
      let cur = ''; let inQuotes = false;
      for (let i = 0; i < line.length; i += 1) {
        const ch = line[i];
        if (ch === '"' && line[i + 1] === '"' && inQuotes) { cur += '"'; i += 1; continue; }
        if (ch === '"') { inQuotes = !inQuotes; continue; }
        if (ch === sep && !inQuotes) { cells.push(cur); cur = ''; continue; }
        cur += ch;
      }
      cells.push(cur);
      rows.push(cells);
    }
    if (rows.length >= 1001) break;
  }
  return rows;
}

function FilePreviewModal({ sessionId, file, onClose }: { sessionId: string; file: { path: string; name: string; kind: PreviewKind; size?: number; remote?: boolean }; onClose: () => void }) {
  const [content, setContent] = useState<string>('');
  const [truncated, setTruncated] = useState(false);
  const [loading, setLoading] = useState(file.kind !== 'image');
  const [err, setErr] = useState('');
  const [viewTab, setViewTab] = useState<'visual' | 'raw'>('visual');

  useEffect(() => {
    const onKey = (event: globalThis.KeyboardEvent) => { if (event.key === 'Escape') onClose(); };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);

  useEffect(() => {
    setViewTab('visual');
    if (file.kind === 'image') return;
    let alive = true;
    setLoading(true); setErr(''); setTruncated(false);
    const limit = file.kind === 'html' ? 15_000_000 : file.kind === 'plotly' ? 4_000_000 : 400_000;
    const useRange = Boolean(file.remote && file.kind !== 'html' && file.kind !== 'plotly' && (file.size || 0) > limit);
    fetch(fileUrl(sessionId, file.path), useRange ? { headers: { Range: `bytes=0-${limit - 1}` } } : undefined)
      .then(async res => {
        if (!res.ok && res.status !== 206) throw new Error(`Could not load preview (${res.status}).`);
        const raw = await res.text();
        if (!alive) return;
        if (res.status === 206 || raw.length > limit) {
          setContent(raw.slice(0, limit));
          setTruncated(true);
        } else {
          setContent(raw);
        }
      })
      .catch(caught => { if (alive) setErr(caught instanceof Error ? caught.message : 'Preview failed.'); })
      .finally(() => { if (alive) setLoading(false); });
    return () => { alive = false; };
  }, [sessionId, file.path, file.kind, file.remote, file.size]);

  const tableRows = useMemo(() => {
    if (file.kind !== 'table' || !content) return [];
    const sep = file.name.toLowerCase().endsWith('.tsv') ? '\t' : ',';
    return parseDelimited(content, sep);
  }, [file.kind, file.name, content]);

  const taxonomyMatch = useMemo(() => (tableRows.length ? detectTaxonomyTable(tableRows) : null), [tableRows]);
  const variantMatch = useMemo(() => (tableRows.length && !taxonomyMatch ? detectVariantTable(tableRows) : null), [tableRows, taxonomyMatch]);
  const plotlySpec = useMemo(() => {
    if (file.kind !== 'plotly' || !content) return null;
    try { return JSON.parse(content) as Record<string, unknown>; } catch { return null; }
  }, [file.kind, content]);

  const hasVisualToggle =
    file.kind === 'html' ||
    file.kind === 'phylo' ||
    file.kind === 'plotly' ||
    Boolean(taxonomyMatch || variantMatch);
  const visualTabLabel =
    file.kind === 'html' ? 'Rendered'
      : file.kind === 'phylo' ? 'Tree'
        : file.kind === 'plotly' ? 'Interactive'
          : taxonomyMatch ? 'Taxonomy'
            : variantMatch?.mode === 'coverage' ? 'Coverage'
              : 'Variants';
  const rawTabLabel = file.kind === 'table' ? 'Table' : 'Source';

  return <div className="preview-modal-backdrop" role="dialog" aria-modal="true" aria-label={`Preview ${file.name}`} onClick={event => { if (event.target === event.currentTarget) onClose(); }}>
    <div className={`preview-modal ${file.kind === 'html' || taxonomyMatch || variantMatch || file.kind === 'phylo' || file.kind === 'plotly' ? 'is-wide' : ''}`}>
      <header className="preview-modal-header">
        <div className="preview-modal-title">
          <strong>{file.name}</strong>
          <small title={file.path}>{file.size ? `${bytes(file.size)} · ` : ''}{file.path}</small>
        </div>
        <div className="preview-modal-actions">
          {hasVisualToggle && !loading && !err && (
            <div className="viz-segmented" role="tablist" aria-label="Preview mode">
              <button type="button" role="tab" aria-selected={viewTab === 'visual'} className={viewTab === 'visual' ? 'is-active' : ''} onClick={() => setViewTab('visual')}>{visualTabLabel}</button>
              <button type="button" role="tab" aria-selected={viewTab === 'raw'} className={viewTab === 'raw' ? 'is-active' : ''} onClick={() => setViewTab('raw')}>{rawTabLabel}</button>
            </div>
          )}
          <a className="preview-download-btn" href={fileUrl(sessionId, file.path, true)} download={file.name}>Download</a>
          <button type="button" className="icon-button" onClick={onClose} aria-label="Close preview"><LineIcon name="close" size={16} /></button>
        </div>
      </header>
      <div className="preview-modal-body">
        {loading && <div className="preview-loading"><span className="spinner" /> Loading preview…</div>}
        {err && <div className="workspace-error">{err}</div>}
        {!loading && !err && file.kind === 'image' && (
          <div className="preview-image-wrap"><img src={fileUrl(sessionId, file.path)} alt={file.name} /></div>
        )}
        {!loading && !err && file.kind === 'html' && (
          viewTab === 'visual' ? (
            <iframe className="preview-html-frame" title={file.name} sandbox="allow-scripts" srcDoc={content} />
          ) : (
            <pre className="preview-text">{content.slice(0, 200_000)}</pre>
          )
        )}
        {!loading && !err && file.kind === 'plotly' && (
          viewTab === 'visual' && plotlySpec ? (
            <PlotlyViewer spec={plotlySpec} height={460} />
          ) : (
            <pre className="preview-text">{content.slice(0, 200_000)}</pre>
          )
        )}
        {!loading && !err && file.kind === 'phylo' && (
          viewTab === 'visual' ? (
            <PhyloTreeViewer newick={content} title={file.name} />
          ) : (
            <pre className="preview-text">{content}</pre>
          )
        )}
        {!loading && !err && file.kind === 'markdown' && (
          <div className="preview-markdown message-body">{renderMarkdown(content)}</div>
        )}
        {!loading && !err && file.kind === 'table' && (
          viewTab === 'visual' && taxonomyMatch ? (
            <TaxonomyViewer rows={tableRows} mode={taxonomyMatch.mode} />
          ) : viewTab === 'visual' && variantMatch ? (
            <VariantLollipopViewer rows={tableRows} mode={variantMatch.mode} />
          ) : (
            <TableExplorer
              rows={tableRows}
              maxRowsNote={tableRows.length >= 1001 ? 'Showing first 1,000 rows. Download the file to view all rows.' : undefined}
            />
          )
        )}
        {!loading && !err && file.kind === 'text' && (
          <pre className="preview-text">{content}</pre>
        )}
        {truncated && <p className="preview-note">Preview truncated to first 400 KB. Download the file for full contents.</p>}
      </div>
    </div>
  </div>;
}

export function WorkspacePanel({
  sessionId, files, maxFileBytes, search, filter, busy = false, uploading = false, mobileOpen = false, onClose,
  onSearch, onFilter, onUpload, onRefresh, onDelete,
}: WorkspacePanelProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const dragDepthRef = useRef(0);
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState('');
  const [pendingDelete, setPendingDelete] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [preview, setPreview] = useState<{ path: string; name: string; kind: PreviewKind; size?: number; remote?: boolean } | null>(null);
  const [typeFilter, setTypeFilter] = useState<'all' | FileTone>('all');
  const [sortBy, setSortBy] = useState<SortMode>('default');
  const [collapsed, setCollapsed] = useState<Record<'uploads' | 'outputs', boolean>>({ uploads: false, outputs: false });

  useEffect(() => { setTypeFilter('all'); }, [sessionId]);

  const totalBytes = useMemo(() => files.reduce((sum, file) => sum + Number(file.size || 0), 0), [files]);

  const enriched = useMemo(() => {
    const nameCounts = new Map<string, number>();
    const items = files.map((file, index) => {
      const path = workspacePathOf(file);
      const name = nameOf(file, path);
      const badge = badgeOf(name, file);
      const category: 'uploads' | 'outputs' =
        path.startsWith('uploads/') && !path.startsWith('uploads/imported/') ? 'uploads' : 'outputs';
      nameCounts.set(name, (nameCounts.get(name) || 0) + 1);
      return { file, index, path, name, badge, category, size: Number(file.size || 0) };
    });
    return items.map(item => ({
      ...item,
      context: contextOf(item.file, item.path, (nameCounts.get(item.name) || 0) > 1),
    }));
  }, [files]);

  const scopeMatched = useMemo(() => enriched.filter(item => filter === 'all' || filter === item.category), [enriched, filter]);

  const typeCounts = useMemo(() => {
    const counts = new Map<FileTone, number>();
    for (const item of scopeMatched) counts.set(item.badge.tone, (counts.get(item.badge.tone) || 0) + 1);
    return Array.from(counts.entries()).sort((a, b) => TONE_META[a[0]].rank - TONE_META[b[0]].rank);
  }, [scopeMatched]);

  useEffect(() => {
    if (typeFilter !== 'all' && !typeCounts.some(([tone]) => tone === typeFilter)) setTypeFilter('all');
  }, [typeCounts, typeFilter]);

  const visible = useMemo(() => {
    const q = search.trim().toLowerCase();
    const filtered = scopeMatched.filter(item => {
      if (typeFilter !== 'all' && item.badge.tone !== typeFilter) return false;
      if (!q) return true;
      const toneLabel = TONE_META[item.badge.tone].label.toLowerCase();
      return (
        item.path.toLowerCase().includes(q)
        || item.name.toLowerCase().includes(q)
        || item.context.toLowerCase().includes(q)
        || item.badge.label.toLowerCase().includes(q)
        || toneLabel.includes(q)
      );
    });
    if (sortBy === 'default') return filtered;
    return [...filtered].sort((a, b) => {
      if (sortBy === 'name') return a.name.localeCompare(b.name);
      if (sortBy === 'size') return b.size - a.size || a.name.localeCompare(b.name);
      return (TONE_META[a.badge.tone].rank - TONE_META[b.badge.tone].rank) || a.name.localeCompare(b.name);
    });
  }, [scopeMatched, search, typeFilter, sortBy]);

  const groups = useMemo(() => ({
    uploads: visible.filter(item => item.category === 'uploads'),
    outputs: visible.filter(item => item.category === 'outputs'),
  }), [visible]);
  const hasActiveFilter = Boolean(search.trim()) || filter !== 'all' || typeFilter !== 'all';

  const selectFiles = (list: FileList | File[] | null | undefined, source: 'picker' | 'drop' = 'picker') => {
    const chosen = Array.from(list || []);
    if (uploading) { setError('Wait for the current upload to finish.'); return; }
    if (busy) { setError('Resolve the active run or pending approval before uploading files.'); return; }
    if (!chosen.length) {
      if (source === 'drop') setError('No readable file was found in that drop. Click "Upload files" to select from disk.');
      return;
    }
    const empty = chosen.find(file => !file.size);
    if (empty) { setError(`${empty.name}: empty (0-byte) files cannot be uploaded.`); return; }
    if (maxFileBytes && chosen.some(file => file.size > maxFileBytes)) { setError(`Maximum file size: ${bytes(maxFileBytes)}.`); return; }
    setError('');
    void Promise.resolve(onUpload(chosen)).catch(caught => setError(caught instanceof Error ? caught.message : 'Upload failed.'));
  };
  const extractDroppedFiles = (dt: DataTransfer | null): { files: File[]; sawDirectory: boolean } => {
    if (!dt) return { files: [], sawDirectory: false };
    const collected: File[] = [];
    let sawDirectory = false;
    if (dt.items && dt.items.length > 0) {
      for (const item of Array.from(dt.items)) {
        if (item.kind !== 'file') continue;
        const entry = (item as DataTransferItem & { webkitGetAsEntry?: () => { isDirectory?: boolean } | null }).webkitGetAsEntry?.();
        if (entry?.isDirectory) { sawDirectory = true; continue; }
        const file = item.getAsFile();
        if (file) collected.push(file);
      }
    }
    if (!collected.length && dt.files && dt.files.length > 0) {
      collected.push(...Array.from(dt.files));
    }
    return { files: collected, sawDirectory };
  };
  const refresh = () => {
    if (busy || uploading || refreshing) return;
    setError('');
    setRefreshing(true);
    void Promise.resolve()
      .then(() => onRefresh())
      .catch(caught => setError(caught instanceof Error ? caught.message : 'Refresh failed.'))
      .finally(() => setRefreshing(false));
  };
  const onDragEnter = (event: DragEvent<HTMLElement>) => {
    event.preventDefault();
    event.stopPropagation();
    dragDepthRef.current += 1;
    setDragging(true);
  };
  const onDragOver = (event: DragEvent<HTMLElement>) => {
    event.preventDefault();
    event.stopPropagation();
    if (event.dataTransfer) event.dataTransfer.dropEffect = busy || uploading ? 'none' : 'copy';
    if (!dragging) setDragging(true);
  };
  const onDragLeave = (event: DragEvent<HTMLElement>) => {
    event.preventDefault();
    event.stopPropagation();
    dragDepthRef.current = Math.max(0, dragDepthRef.current - 1);
    if (dragDepthRef.current === 0) setDragging(false);
  };
  const drop = (event: DragEvent<HTMLElement>) => {
    event.preventDefault();
    event.stopPropagation();
    dragDepthRef.current = 0;
    setDragging(false);
    const { files: dropped, sawDirectory } = extractDroppedFiles(event.dataTransfer);
    if (!dropped.length && sawDirectory) {
      setError('Folders cannot be dropped directly — upload individual files or a .zip archive.');
      return;
    }
    selectFiles(dropped, 'drop');
  };
  const onDropKey = (event: KeyboardEvent<HTMLDivElement>) => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); inputRef.current?.click(); } };
  const importRemote = async (path: string) => {
    setRefreshing(true); setError('');
    try {
      const response = await fetch(applicationUrl('workspace/pipeline-artifacts/materialize'), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ session_id: sessionId, path }) });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || 'Import failed.');
      await onRefresh();
    } catch (caught) { setError(caught instanceof Error ? caught.message : 'Import failed.'); }
    finally { setRefreshing(false); }
  };
  const remove = (path: string) => { setError(''); setPendingDelete(path); };
  const confirmRemove = () => {
    if (!pendingDelete) return;
    const path = pendingDelete; setPendingDelete(null);
    void Promise.resolve(onDelete(path)).catch(caught => setError(caught instanceof Error ? caught.message : 'Remove failed.'));
  };
  const clearAllFilters = () => { onSearch(''); onFilter('all'); setTypeFilter('all'); };

  return <aside className={`right-sidebar workspace-drawer ${mobileOpen ? 'mobile-open' : ''}`} aria-label="Workspace files" onDragEnter={onDragEnter} onDragOver={onDragOver} onDragLeave={onDragLeave} onDrop={drop}>
    {mobileOpen && onClose && <button className="workspace-scrim" type="button" aria-label="Close workspace" onClick={onClose} />}
    <section className={`panel workspace-panel ${dragging ? 'is-dragging' : ''}`}>
      <div className="panel-heading workspace-heading"><div><span className="eyebrow">Workspace</span><span className="panel-subtitle">{files.length} files{maxFileBytes ? ` · Up to ${bytes(maxFileBytes)}` : ''}</span></div>{mobileOpen && onClose && <button className="icon-button workspace-close" type="button" onClick={onClose} aria-label="Close workspace"><LineIcon name="close" /></button>}</div>
      <div className="workspace-actions" aria-label="Workspace actions"><button className="workspace-refresh-button" type="button" onClick={refresh} disabled={busy || uploading || refreshing} aria-busy={refreshing} aria-label={refreshing ? 'Refreshing workspace' : 'Refresh workspace'} title={refreshing ? 'Refreshing workspace' : 'Refresh workspace'}><LineIcon name="refresh" size={15} /><span>{refreshing ? 'Refreshing…' : 'Refresh'}</span></button><button className="upload-button" type="button" onClick={() => inputRef.current?.click()} disabled={busy || uploading || refreshing}><LineIcon name="clip" size={15} /><span>{uploading ? 'Uploading…' : 'Upload files'}</span></button></div>
      <input ref={inputRef} hidden type="file" multiple onChange={event => { selectFiles(event.target.files, 'picker'); event.currentTarget.value = ''; }} />
      <div className={`dropzone ${dragging ? 'dragging' : ''} ${files.length > 0 && !dragging ? 'compact' : ''}`} role="button" tabIndex={0} onClick={() => { if (!busy && !uploading) inputRef.current?.click(); }} onKeyDown={onDropKey}>
        <strong>{uploading ? 'Uploading files…' : dragging ? (busy ? 'Finish current run or approval first' : 'Release to upload') : files.length > 0 ? `${bytes(totalBytes)} · Drop files here to add` : 'Drop files here'}</strong>
        {(!files.length || dragging) && <span>or choose Upload</span>}
      </div>
      {error && <div className="workspace-error" role="status"><span>{error}</span><button type="button" className="workspace-error-dismiss" onClick={() => setError('')} aria-label="Dismiss error"><LineIcon name="close" size={12} /></button></div>}
      <div className="workspace-search">
        <LineIcon name="search" size={13} />
        <input value={search} onChange={event => onSearch(event.target.value)} placeholder="Find by name, type, or tool…" aria-label="Find a workspace file" />
        {search && <button type="button" onClick={() => onSearch('')} aria-label="Clear file search"><LineIcon name="close" size={12} /></button>}
      </div>
      <div className="workspace-filters">
        <select value={filter} onChange={event => onFilter(event.target.value)} aria-label="Filter workspace files"><option value="all">All files</option><option value="uploads">Inputs</option><option value="outputs">Outputs</option></select>
        <select value={sortBy} onChange={event => setSortBy(event.target.value as SortMode)} aria-label="Sort workspace files"><option value="default">Sort: Default</option><option value="type">Sort: Type</option><option value="name">Sort: Name</option><option value="size">Sort: Largest</option></select>
      </div>
      {typeCounts.length > 1 && (
        <div className="workspace-type-chips" role="tablist" aria-label="Filter by file type">
          <button type="button" role="tab" aria-selected={typeFilter === 'all'} className={`workspace-type-chip ${typeFilter === 'all' ? 'is-active' : ''}`} onClick={() => setTypeFilter('all')}>All <small>{scopeMatched.length}</small></button>
          {typeCounts.map(([tone, count]) => (
            <button key={tone} type="button" role="tab" aria-selected={typeFilter === tone} className={`workspace-type-chip tone-${tone} ${typeFilter === tone ? 'is-active' : ''}`} onClick={() => setTypeFilter(prev => prev === tone ? 'all' : tone)}>
              <span className="type-dot" aria-hidden="true" />
              <span>{TONE_META[tone].label}</span>
              <small>{count}</small>
            </button>
          ))}
        </div>
      )}
      <div className="workspace-list">
        {!visible.length ? <div className="workspace-empty"><div>{files.length ? 'No matching files.' : 'No files in this workspace yet.'}</div>{files.length > 0 && hasActiveFilter && <button type="button" className="workspace-reset-btn" onClick={clearAllFilters}>Clear filters</button>}</div> : (['uploads', 'outputs'] as const).map(group => groups[group].length ? <div className="file-group" key={group}><button type="button" className="file-group-title" aria-expanded={!collapsed[group]} onClick={() => setCollapsed(prev => ({ ...prev, [group]: !prev[group] }))}><span className="file-group-title-left"><LineIcon name="chevron" size={11} className={`file-group-chevron ${collapsed[group] ? '' : 'is-open'}`} /><span>{group === 'uploads' ? 'Inputs' : 'Outputs'}</span></span><span>{groups[group].length}</span></button>{!collapsed[group] && groups[group].map(({ file, path, name, badge, context, size }) => {
          const previewKind = isPreviewable(name, file);
          return <div className={`file-item tone-${badge.tone}`} key={path}>
            <div className="file-info">
              <div className="file-title-row">
                <span className="file-badge">{badge.label}</span>
                {previewKind ? (
                  <button type="button" className="file-name-btn" title={`Preview ${name}\n${path}`} onClick={() => setPreview({ path, name, kind: previewKind, size, remote: Boolean(file.remote) })}>{name}</button>
                ) : (
                  <strong title={`${name}\n${path}`}>{name}</strong>
                )}
              </div>
              <span title={path}>{bytes(size)} · {context}</span>
            </div>
            <div className="file-actions">
              {previewKind && <button type="button" className="file-action-icon file-preview-action" onClick={() => setPreview({ path, name, kind: previewKind, size, remote: Boolean(file.remote) })} aria-label={`Preview ${name}`} title="Preview"><LineIcon name="eye" size={14} /></button>}
              <a className="file-action-icon" href={fileUrl(sessionId, path, true)} download={name} aria-label={`Download ${name}`} title="Download"><LineIcon name="download" size={14} /></a>
              <button type="button" className={`file-action-icon ${file.remote ? 'file-import-action' : 'file-remove-action'}`} onClick={() => file.remote ? void importRemote(path) : remove(path)} disabled={busy || uploading || refreshing} aria-label={file.remote ? `Import ${name}` : `Remove ${name}`} title={file.remote ? 'Import to workspace' : 'Remove'}><LineIcon name={file.remote ? 'import' : 'trash'} size={14} /></button>
            </div>
          </div>;
        })}</div> : null)}
      </div>
    </section>
    {pendingDelete && <div className="workspace-delete-confirm" role="alertdialog" aria-label="Remove file confirmation"><span>Remove this file?</span><button type="button" onClick={confirmRemove}>Remove</button><button type="button" onClick={() => setPendingDelete(null)}>Cancel</button></div>}
    {preview && <FilePreviewModal sessionId={sessionId} file={preview} onClose={() => setPreview(null)} />}
  </aside>;
}

export { WorkspacePanel as Workspace };
