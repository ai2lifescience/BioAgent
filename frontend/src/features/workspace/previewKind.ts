import type { WorkspaceFile } from '../../types';
import { workspacePathOf } from '../../types';

export function bytes(value: number | string | undefined) {
  const size = Number(value || 0);
  if (!size) return '0 B';
  const units = ['B', 'KB', 'MB', 'GB'];
  const index = Math.min(Math.floor(Math.log(size) / Math.log(1024)), units.length - 1);
  return `${(size / (1024 ** index)).toFixed(index ? 1 : 0)} ${units[index]}`;
}

export function previewName(file: WorkspaceFile, path = workspacePathOf(file)) {
  const name = (typeof file.name === 'string' && file.name) || path.split('/').pop() || path;
  return name.replace(/^[0-9a-fA-F]{32}_/, '') || name;
}

export type PreviewKind = 'image' | 'markdown' | 'table' | 'html' | 'plotly' | 'phylo' | 'text';
export function previewLimit(kind: PreviewKind) {
  return kind === 'html' ? 15_000_000 : kind === 'plotly' ? 4_000_000 : 400_000;
}

export function previewKind(file: WorkspaceFile): PreviewKind | null {
  const path = workspacePathOf(file);
  if (!path || path.startsWith('pipeline-bundles/')) return null;
  const lower = previewName(file, path).toLowerCase();
  const size = Number(file.size || 0);
  if (lower.endsWith('.plotly.json')) return 'plotly';
  if (/\.(?:png|jpe?g|gif|webp|svg)$/.test(lower)) {
    if (file.remote && size > 15 * 1024 * 1024) return null;
    return 'image';
  }
  if (/\.(?:html?)$/.test(lower)) {
    if (size > previewLimit('html')) return null;
    return 'html';
  }
  if (/\.(?:nwk|newick|tree|tre)$/.test(lower)) return 'phylo';
  if (/\.(?:md|markdown)$/.test(lower)) return 'markdown';
  if (/\.(?:csv|tsv)$/.test(lower)) return 'table';
  if (/\.(?:txt|json|py|sh|wdl|ya?ml|fasta|fa|fna|faa|bed|gff3?|gtf|vcf|log|xml|r|js|ts|css)$/.test(lower)) return 'text';
  return null;
}
