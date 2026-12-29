import { useMemo, useState } from 'react';
import { LineIcon } from '../../components/icons';

interface Props {
  rows: string[][];
  maxRowsNote?: string;
}

type SortDir = 'asc' | 'desc';

const BAR_COL_RE = /(fraction|percent|pct|abundance|rpkm|depth|pident|identity|cov|coverage|score|count|reads|tpm|fpkm)/i;
const RISK_VAL_RE = /^(high|medium|low|none|covered|uncovered|succeeded|failed)$/i;

function numericValue(raw: string): number | null {
  const cleaned = String(raw ?? '').trim().replace(/[,%×x]+$/g, '');
  if (!cleaned || cleaned === 'NA' || cleaned === 'NaN' || cleaned === '—' || cleaned === '-') return null;
  const num = Number(cleaned);
  return Number.isFinite(num) ? num : null;
}

function riskTone(raw: string): string | null {
  const v = String(raw ?? '').trim().toLowerCase();
  if (v === 'high' || v === 'failed' || v === 'uncovered') return 'danger';
  if (v === 'medium') return 'warning';
  if (v === 'low' || v === 'covered' || v === 'succeeded') return 'ok';
  if (v === 'none') return 'muted';
  return null;
}

export function TableExplorer({ rows, maxRowsNote }: Props) {
  const [query, setQuery] = useState('');
  const [sortCol, setSortCol] = useState<number | null>(null);
  const [sortDir, setSortDir] = useState<SortDir>('desc');
  const [page, setPage] = useState(0);
  const [copied, setCopied] = useState(false);
  const pageSize = 50;

  const header = rows[0] || [];
  const dataRows = useMemo(() => rows.slice(1), [rows]);

  // Compute max numeric value per numeric bar-eligible column for inline mini bars
  const colMax = useMemo(() => {
    const map = new Map<number, number>();
    header.forEach((col, c) => {
      if (!BAR_COL_RE.test(col)) return;
      let max = 0;
      let numericCount = 0;
      for (const row of dataRows.slice(0, 300)) {
        const n = numericValue(row[c] ?? '');
        if (n !== null && n >= 0) {
          numericCount += 1;
          if (n > max) max = n;
        }
      }
      if (numericCount >= Math.min(2, dataRows.length) && max > 0) {
        map.set(c, max <= 1 && /fraction/i.test(col) ? 1 : max);
      }
    });
    return map;
  }, [header, dataRows]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return dataRows;
    return dataRows.filter(row => row.some(cell => String(cell ?? '').toLowerCase().includes(q)));
  }, [dataRows, query]);

  const sorted = useMemo(() => {
    if (sortCol === null) return filtered;
    const col = sortCol;
    const factor = sortDir === 'asc' ? 1 : -1;
    return [...filtered].sort((a, b) => {
      const av = a[col] ?? '';
      const bv = b[col] ?? '';
      const an = numericValue(av);
      const bn = numericValue(bv);
      if (an !== null && bn !== null) return (an - bn) * factor;
      if (an !== null) return -1;
      if (bn !== null) return 1;
      return String(av).localeCompare(String(bv)) * factor;
    });
  }, [filtered, sortCol, sortDir]);

  const totalPages = Math.max(1, Math.ceil(sorted.length / pageSize));
  const safePage = Math.min(page, totalPages - 1);
  const visible = sorted.slice(safePage * pageSize, (safePage + 1) * pageSize);

  const toggleSort = (colIdx: number) => {
    setPage(0);
    if (sortCol === colIdx) {
      if (sortDir === 'desc') setSortDir('asc');
      else setSortCol(null);
    } else {
      setSortCol(colIdx);
      setSortDir('desc');
    }
  };

  const copyTsv = async () => {
    try {
      const lines = [header.join('\t'), ...sorted.slice(0, 500).map(r => header.map((_, i) => r[i] ?? '').join('\t'))];
      await navigator.clipboard.writeText(lines.join('\n'));
      setCopied(true);
      setTimeout(() => setCopied(false), 1600);
    } catch {
      /* ignore */
    }
  };

  if (!header.length) return <div className="workspace-empty">Table is empty.</div>;

  return (
    <div className="table-explorer">
      <div className="table-explorer-toolbar">
        <div className="table-explorer-search">
          <LineIcon name="search" size={13} />
          <input
            value={query}
            onChange={e => { setQuery(e.target.value); setPage(0); }}
            placeholder={`Search ${dataRows.length.toLocaleString()} rows across ${header.length} columns…`}
            aria-label="Filter table rows"
          />
          {query && (
            <button type="button" onClick={() => { setQuery(''); setPage(0); }} aria-label="Clear table filter">
              <LineIcon name="close" size={12} />
            </button>
          )}
        </div>
        <div className="table-explorer-meta">
          <span>
            {filtered.length === dataRows.length
              ? `${dataRows.length.toLocaleString()} rows · ${header.length} cols`
              : `${filtered.length.toLocaleString()} / ${dataRows.length.toLocaleString()} rows`}
          </span>
          <button type="button" className="table-explorer-btn" onClick={() => void copyTsv()}>
            {copied ? 'Copied TSV' : 'Copy TSV'}
          </button>
        </div>
      </div>

      <div className="markdown-table-wrap preview-table-wrap">
        <table>
          <thead>
            <tr>
              {header.map((col, i) => (
                <th key={i} title={`Sort by ${col}`}>
                  <button type="button" className={`table-sort-btn ${sortCol === i ? 'is-sorted' : ''}`} onClick={() => toggleSort(i)}>
                    <span>{col}</span>
                    <span className="table-sort-arrow" aria-hidden="true">
                      {sortCol === i ? (sortDir === 'asc' ? '▲' : '▼') : '⇅'}
                    </span>
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {visible.length ? visible.map((row, r) => (
              <tr key={`${safePage}-${r}`}>
                {header.map((_, c) => {
                  const val = row[c] ?? '';
                  const max = colMax.get(c);
                  const num = max ? numericValue(val) : null;
                  const pct = max && num !== null ? Math.min(100, Math.max(0, (num / max) * 100)) : null;
                  const tone = RISK_VAL_RE.test(val.trim()) ? riskTone(val) : null;
                  return (
                    <td key={c} title={val}>
                      {tone ? (
                        <span className={`table-badge tone-${tone}`}>{val}</span>
                      ) : pct !== null ? (
                        <div className="table-bar-cell">
                          <span className="table-bar-fill" style={{ width: `${pct}%` }} aria-hidden="true" />
                          <span className="table-bar-val">{val}</span>
                        </div>
                      ) : (
                        val
                      )}
                    </td>
                  );
                })}
              </tr>
            )) : (
              <tr>
                <td colSpan={header.length} className="table-empty-row">No rows match &ldquo;{query}&rdquo;.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="table-explorer-footer">
        {maxRowsNote ? <span className="preview-note">{maxRowsNote}</span> : <span />}
        {totalPages > 1 && (
          <div className="table-pager">
            <button type="button" className="table-explorer-btn" disabled={safePage === 0} onClick={() => setPage(p => Math.max(0, p - 1))}>Prev</button>
            <span>Page {safePage + 1} / {totalPages}</span>
            <button type="button" className="table-explorer-btn" disabled={safePage >= totalPages - 1} onClick={() => setPage(p => Math.min(totalPages - 1, p + 1))}>Next</button>
          </div>
        )}
      </div>
    </div>
  );
}
