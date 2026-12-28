import { useEffect, useMemo, useState } from 'react';
import { createPortal } from 'react-dom';
import { applicationUrl } from '../../applicationUrl';
import { LineIcon } from '../../components/icons';
import type { WorkspaceFile } from '../../types';
import { workspacePathOf } from '../../types';
import { bytes, previewKind, previewLimit, previewName, type PreviewKind } from './previewKind';
import renderMarkdown from '../messages/markdown';
import { TableExplorer } from './TableExplorer';
import { PlotlyViewer } from '../messages/PlotlyViewer';
import { detectTaxonomyTable, TaxonomyViewer } from '../messages/TaxonomyViewer';
import { PhyloTreeViewer } from '../messages/PhyloTreeViewer';
import { detectVariantTable, VariantLollipopViewer } from '../messages/VariantLollipopViewer';

export { previewKind };

export function fileUrl(sessionId: string, path: string, download = false) {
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

interface FilePreviewProps {
  sessionId: string;
  file: WorkspaceFile;
  onClose?: () => void;
  expanded?: boolean;
}

/** Pass onClose for the Workspace dialog, or leave it out for the chat panel. */
export function FilePreview(props: FilePreviewProps) {
  const { file, sessionId } = props;
  const kind = previewKind(file);
  if (!kind) return null;
  const path = workspacePathOf(file);
  return (
    <PreviewContent
      key={`${sessionId}:${path}`}
      {...props}
      file={{ path, kind, name: previewName(file, path), size: file.size }}
    />
  );
}

type PreviewFile = { path: string; kind: PreviewKind; name: string; size?: number };

async function loadPreview(url: string, size: number | undefined, limit: number, signal: AbortSignal) {
  // History may only include the path. Request one extra byte to detect truncation.
  const headers = !size || size > limit ? { Range: `bytes=0-${limit}` } : undefined;
  const response = await fetch(url, { signal, headers });
  if (response.status === 416 && response.headers.get('Content-Range') === 'bytes */0') {
    return { content: '', truncated: false };
  }
  if (!response.ok) throw new Error(`Could not load preview (${response.status}).`);

  // A stale size or a server ignoring Range must not turn a preview into a full download.
  const reader = response.body?.getReader();
  const decoder = new TextDecoder();
  let content = '';
  let remaining = limit;
  while (reader) {
    const { done, value } = await reader.read();
    if (done) break;
    content += decoder.decode(value.subarray(0, remaining), { stream: true });
    remaining -= value.length;
    if (remaining < 0) {
      await reader.cancel();
      return { content, truncated: true };
    }
  }
  return { content: content + decoder.decode(), truncated: false };
}

function PreviewContent({ sessionId, file, onClose, expanded }: Omit<FilePreviewProps, 'file'> & { file: PreviewFile }) {
  const [preview, setPreview] = useState<{ content: string; truncated: boolean } | null>(null);
  const [err, setErr] = useState('');
  const [viewTab, setViewTab] = useState<'visual' | 'raw'>('visual');
  const loading = file.kind !== 'image' && !preview && !err;
  const { content = '', truncated = false } = preview || {};
  const limit = previewLimit(file.kind);

  useEffect(() => {
    if (!onClose) return;
    const onKey = (event: globalThis.KeyboardEvent) => { if (event.key === 'Escape') onClose(); };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);

  useEffect(() => {
    if (file.kind === 'image') return;
    const controller = new AbortController();
    const { signal } = controller;
    setErr('');
    loadPreview(fileUrl(sessionId, file.path), file.size, limit, signal)
      .then(result => { if (!signal.aborted) setPreview(result); })
      .catch(caught => { if (!signal.aborted) setErr(caught instanceof Error ? caught.message : 'Preview failed.'); });
    return () => controller.abort();
  }, [sessionId, file.path, file.kind, file.size, limit]);

  const tableRows = useMemo(() => {
    if (file.kind !== 'table' || !content) return [];
    const sep = file.name.toLowerCase().endsWith('.tsv') ? '\t' : ',';
    // Never chart a partial record at the byte limit.
    const completeRows = truncated ? content.slice(0, content.lastIndexOf('\n') + 1) : content;
    return parseDelimited(completeRows, sep);
  }, [file.kind, file.name, content, truncated]);

  const taxonomyMatch = useMemo(() => (tableRows.length ? detectTaxonomyTable(tableRows) : null), [tableRows]);
  const variantMatch = useMemo(() => (tableRows.length && !taxonomyMatch ? detectVariantTable(tableRows) : null), [tableRows, taxonomyMatch]);
  const plotlySpec = useMemo(() => {
    if (file.kind !== 'plotly' || !content) return null;
    try {
      const spec = JSON.parse(content);
      return Array.isArray(spec?.data) ? spec as Record<string, unknown> : null;
    } catch { return null; }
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
          : taxonomyMatch ? (taxonomyMatch.mode === 'matrix' ? 'Abundance' : 'Taxonomy')
            : variantMatch?.mode === 'coverage' ? 'Coverage'
              : 'Variants';
  const rawTabLabel = file.kind === 'table' ? 'Table' : 'Source';

  const toggle = hasVisualToggle && !loading && !err && (
    <div className="viz-segmented" role="tablist" aria-label="Preview mode">
      <button type="button" role="tab" aria-selected={viewTab === 'visual'} className={viewTab === 'visual' ? 'is-active' : ''} onClick={() => setViewTab('visual')}>{visualTabLabel}</button>
      <button type="button" role="tab" aria-selected={viewTab === 'raw'} className={viewTab === 'raw' ? 'is-active' : ''} onClick={() => setViewTab('raw')}>{rawTabLabel}</button>
    </div>
  );

  function renderBody() {
    if (loading) return <div className="preview-loading" role="status"><span className="spinner" /> Loading preview…</div>;
    if (err) return <div className="workspace-error" role="status">{err}</div>;
    if (file.kind === 'image') {
      return <div className="preview-image-wrap"><img src={fileUrl(sessionId, file.path)} alt={file.name} /></div>;
    }
    if (file.kind === 'markdown') {
      return <div className="preview-markdown message-body">{renderMarkdown(content)}</div>;
    }
    if (file.kind === 'table') {
      if (viewTab === 'visual' && taxonomyMatch) return <TaxonomyViewer rows={tableRows} mode={taxonomyMatch.mode} />;
      if (viewTab === 'visual' && variantMatch) return <VariantLollipopViewer rows={tableRows} mode={variantMatch.mode} />;
      return <TableExplorer
        rows={tableRows}
        maxRowsNote={tableRows.length >= 1001 ? 'Showing first 1,000 rows. Download the file to view all rows.' : undefined}
      />;
    }
    if (viewTab === 'raw' || file.kind === 'text') {
      const raw = file.kind === 'html' || file.kind === 'plotly' ? content.slice(0, 200_000) : content;
      return <pre className="preview-text">{raw}</pre>;
    }
    if (truncated) return null; // Partial trees, reports and charts can give misleading results.
    if (file.kind === 'html') {
      return <iframe className="preview-html-frame" title={file.name} sandbox="allow-scripts" srcDoc={content} />;
    }
    if (file.kind === 'plotly') {
      return plotlySpec
        ? <PlotlyViewer spec={plotlySpec} height={expanded ? 580 : onClose ? 460 : 380} />
        : <div className="workspace-error" role="status">Invalid Plotly chart. Select Source to inspect the file.</div>;
    }
    return <PhyloTreeViewer newick={content} title={file.name} />;
  }

  const body = <>
    {renderBody()}
    {truncated && <p className="preview-note">Preview limited to {limit / 1000} KB. Download the file for full contents.</p>}
  </>;

  if (!onClose) {
    return <div className="inline-preview">
      <header className="inline-preview-header">
        <span className="inline-preview-name" title={file.path}>{file.name}</span>
        {toggle}
      </header>
      <div className="inline-preview-body">{body}</div>
    </div>;
  }

  return createPortal(
    <div className="preview-modal-backdrop" role="dialog" aria-modal="true" aria-label={`Preview ${file.name}`} onClick={event => { if (event.target === event.currentTarget) onClose(); }}>
      <div className={`preview-modal ${hasVisualToggle ? 'is-wide' : ''}`}>
        <header className="preview-modal-header">
          <div className="preview-modal-title">
            <strong>{file.name}</strong>
            <small title={file.path}>{file.size ? `${bytes(file.size)} · ` : ''}{file.path}</small>
          </div>
          <div className="preview-modal-actions">
            {toggle}
            <a className="preview-download-btn" href={fileUrl(sessionId, file.path, true)} download={file.name}>Download</a>
            <button type="button" className="icon-button" onClick={onClose} aria-label="Close preview" autoFocus><LineIcon name="close" size={16} /></button>
          </div>
        </header>
        <div className="preview-modal-body">{body}</div>
      </div>
    </div>, document.body,
  );
}
