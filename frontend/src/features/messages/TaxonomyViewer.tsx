import { useMemo, useState } from 'react';

export type TaxonomyMode = 'profile' | 'matrix';

interface TaxonEntry {
  name: string;
  rank: string;
  count: number;
  fraction: number;
}

interface MatrixData {
  samples: string[];
  taxa: string[];
  values: number[][]; // [sampleIdx][taxonIdx]
}

const PALETTE = [
  '#087f72', '#28759b', '#d9822b', '#7c5cbf', '#c94a59',
  '#2f9e66', '#3b82f6', '#e07a5f', '#6b7280', '#0ea5e9',
  '#a855f7', '#eab308', '#14b8a6', '#f43f5e', '#84cc16',
];

export function detectTaxonomyTable(rows: string[][]): { mode: TaxonomyMode } | null {
  if (rows.length < 2) return null;
  const header = rows[0].map(h => h.trim().toLowerCase());
  // 1) StrobeTaxa / Kraken / MetaX single-sample profile
  const hasName = header.some(h => ['name', 'taxon', 'clade_name', 'species', 'taxonomy'].includes(h));
  const hasMetric = header.some(h => ['count', 'fraction', 'relative_abundance', 'abundance', 'reads', 'percentage'].includes(h));
  const hasRank = header.includes('rank') || header.includes('tax_id') || header.includes('clade_name');
  if (hasName && hasMetric && hasRank) return { mode: 'profile' };

  // 2) Multi-sample species abundance matrix: sample_id + >= 4 numeric taxon columns
  if (header.length >= 5 && ['sample_id', 'sample', 'id'].includes(header[0])) {
    const sampleRow = rows[1];
    const numericCols = sampleRow.slice(1).filter(v => v !== '' && Number.isFinite(Number(v))).length;
    const looksTaxa = header.slice(1).some(h => /_|prausnitzii|bacteroides|escherichia|klebsiella|lactobacillus|enterococcus|streptococcus|clostrid|pseudomonas|candida|staphylococcus|prevotella|bifidobacterium/i.test(h));
    if (numericCols >= header.length - 2 && looksTaxa) return { mode: 'matrix' };
  }
  return null;
}

function parseProfile(rows: string[][]): TaxonEntry[] {
  const header = rows[0].map(h => h.trim().toLowerCase());
  const iName = header.findIndex(h => ['name', 'taxon', 'clade_name', 'species', 'taxonomy'].includes(h));
  const iRank = header.indexOf('rank');
  const iCount = header.findIndex(h => ['count', 'reads', 'num_reads'].includes(h));
  const iFrac = header.findIndex(h => ['fraction', 'relative_abundance', 'abundance', 'percentage'].includes(h));
  const entries: TaxonEntry[] = [];
  for (const row of rows.slice(1)) {
    const name = String(row[iName] ?? '').trim();
    if (!name) continue;
    const rank = iRank >= 0 ? String(row[iRank] ?? 'unranked').trim().toLowerCase() : 'species';
    const count = iCount >= 0 ? Number(row[iCount] ?? 0) || 0 : 0;
    const rawFrac = iFrac >= 0 ? Number(row[iFrac] ?? 0) || 0 : 0;
    const fraction = rawFrac > 1 ? rawFrac / 100 : rawFrac;
    if (count > 0 || fraction > 0) entries.push({ name, rank, count, fraction });
  }
  return entries;
}

function parseMatrix(rows: string[][]): MatrixData {
  const taxa = rows[0].slice(1).map(t => t.replace(/_/g, ' '));
  const samples: string[] = [];
  const values: number[][] = [];
  for (const row of rows.slice(1)) {
    const sample = String(row[0] ?? '').trim();
    if (!sample) continue;
    samples.push(sample);
    values.push(taxa.map((_, i) => Math.max(0, Number(row[i + 1] ?? 0) || 0)));
  }
  return { samples, taxa, values };
}

function polarToCartesian(cx: number, cy: number, r: number, angleDeg: number) {
  const rad = ((angleDeg - 90) * Math.PI) / 180;
  return { x: cx + r * Math.cos(rad), y: cy + r * Math.sin(rad) };
}

function donutArcPath(cx: number, cy: number, rIn: number, rOut: number, startAngle: number, endAngle: number): string {
  const span = Math.min(359.9, Math.max(0.2, endAngle - startAngle));
  const end = startAngle + span;
  const p1 = polarToCartesian(cx, cy, rOut, startAngle);
  const p2 = polarToCartesian(cx, cy, rOut, end);
  const p3 = polarToCartesian(cx, cy, rIn, end);
  const p4 = polarToCartesian(cx, cy, rIn, startAngle);
  const large = span > 180 ? 1 : 0;
  return `M ${p1.x} ${p1.y} A ${rOut} ${rOut} 0 ${large} 1 ${p2.x} ${p2.y} L ${p3.x} ${p3.y} A ${rIn} ${rIn} 0 ${large} 0 ${p4.x} ${p4.y} Z`;
}

function ProfileTaxonomyView({ rows }: { rows: string[][] }) {
  const entries = useMemo(() => parseProfile(rows), [rows]);
  const ranks = useMemo(() => {
    const set = Array.from(new Set(entries.map(e => e.rank).filter(Boolean)));
    const preferred = ['species', 'genus', 'family', 'order', 'class', 'phylum', 'kingdom', 'domain'];
    return set.sort((a, b) => {
      const ia = preferred.indexOf(a);
      const ib = preferred.indexOf(b);
      if (ia === -1 && ib === -1) return a.localeCompare(b);
      if (ia === -1) return 1;
      if (ib === -1) return -1;
      return ia - ib;
    });
  }, [entries]);

  const [selectedRank, setSelectedRank] = useState<string>(() => (ranks.includes('species') ? 'species' : ranks[0] || 'all'));
  const [viewMode, setViewMode] = useState<'sunburst' | 'bar'>('sunburst');
  const [topN, setTopN] = useState(12);
  const [hovered, setHovered] = useState<TaxonEntry | null>(null);

  const filtered = useMemo(() => {
    const base = selectedRank === 'all' ? entries : entries.filter(e => e.rank === selectedRank);
    return [...base].sort((a, b) => (b.count || b.fraction) - (a.count || a.fraction));
  }, [entries, selectedRank]);

  const topItems = filtered.slice(0, topN);
  const totalMetric = filtered.reduce((s, e) => s + (e.count || e.fraction), 0) || 1;
  const shownMetric = topItems.reduce((s, e) => s + (e.count || e.fraction), 0);
  const otherMetric = Math.max(0, totalMetric - shownMetric);

  const wedges = useMemo(() => {
    const items = otherMetric > 0
      ? [...topItems, { name: `Other (${filtered.length - topItems.length} taxa)`, rank: selectedRank, count: Math.round(otherMetric), fraction: otherMetric / totalMetric }]
      : topItems;
    let angle = 0;
    return items.map((item, idx) => {
      const share = (item.count || item.fraction) / totalMetric;
      const sweep = share * 360;
      const start = angle;
      angle += sweep;
      return {
        item,
        share,
        start,
        end: angle,
        color: idx === topItems.length ? '#94a3b8' : PALETTE[idx % PALETTE.length],
      };
    });
  }, [topItems, otherMetric, filtered.length, selectedRank, totalMetric]);

  const maxBar = Math.max(...topItems.map(e => e.count || e.fraction * 100), 1);

  return (
    <div className="taxonomy-viewer">
      <div className="viz-toolbar">
        <div className="viz-segmented" role="tablist">
          <button type="button" className={viewMode === 'sunburst' ? 'is-active' : ''} onClick={() => setViewMode('sunburst')}>Sunburst</button>
          <button type="button" className={viewMode === 'bar' ? 'is-active' : ''} onClick={() => setViewMode('bar')}>Top-N Bar</button>
        </div>
        <label className="viz-control">
          Rank
          <select value={selectedRank} onChange={e => setSelectedRank(e.target.value)}>
            {ranks.map(r => <option key={r} value={r}>{r}</option>)}
            <option value="all">all ranks</option>
          </select>
        </label>
        <label className="viz-control">
          Top {topN}
          <input type="range" min={5} max={25} value={topN} onChange={e => setTopN(Number(e.target.value))} />
        </label>
        <span className="viz-count-pill">{filtered.length.toLocaleString()} taxa</span>
      </div>

      {viewMode === 'sunburst' ? (
        <div className="taxonomy-sunburst-grid">
          <svg viewBox="0 0 320 320" className="taxonomy-sunburst-svg" role="img" aria-label="Taxonomic abundance sunburst">
            {wedges.map((w, i) => (
              <path
                key={w.item.name + i}
                d={donutArcPath(160, 160, 74, hovered?.name === w.item.name ? 142 : 134, w.start, w.end)}
                fill={w.color}
                className={`sunburst-wedge ${hovered && hovered.name !== w.item.name ? 'is-dim' : ''}`}
                onMouseEnter={() => setHovered(w.item)}
                onMouseLeave={() => setHovered(null)}
              >
                <title>{`${w.item.name}: ${(w.share * 100).toFixed(2)}%${w.item.count ? ` (${w.item.count.toLocaleString()} reads)` : ''}`}</title>
              </path>
            ))}
            <text x="160" y="151" textAnchor="middle" className="sunburst-center-val">
              {hovered ? `${(((hovered.count || hovered.fraction) / totalMetric) * 100).toFixed(1)}%` : `${topItems.length} shown`}
            </text>
            <text x="160" y="170" textAnchor="middle" className="sunburst-center-sub">
              {hovered ? (hovered.name.length > 20 ? `${hovered.name.slice(0, 19)}…` : hovered.name) : selectedRank}
            </text>
            {hovered && hovered.count > 0 && (
              <text x="160" y="186" textAnchor="middle" className="sunburst-center-reads">
                {hovered.count.toLocaleString()} reads
              </text>
            )}
          </svg>
          <ul className="taxonomy-legend">
            {wedges.map((w, i) => (
              <li
                key={w.item.name + i}
                className={hovered?.name === w.item.name ? 'is-active' : ''}
                onMouseEnter={() => setHovered(w.item)}
                onMouseLeave={() => setHovered(null)}
              >
                <span className="taxonomy-swatch" style={{ background: w.color }} />
                <span className="taxonomy-name" title={w.item.name}>{w.item.name}</span>
                <strong>{(w.share * 100).toFixed(2)}%</strong>
              </li>
            ))}
          </ul>
        </div>
      ) : (
        <div className="taxonomy-bars">
          {topItems.map((item, idx) => {
            const metric = item.count || item.fraction * 100;
            const pct = (metric / maxBar) * 100;
            const share = ((item.count || item.fraction) / totalMetric) * 100;
            return (
              <div className="taxonomy-bar-row" key={item.name + idx}>
                <span className="taxonomy-bar-label" title={item.name}>{item.name}</span>
                <div className="taxonomy-bar-track">
                  <div className="taxonomy-bar-fill" style={{ width: `${pct}%`, background: PALETTE[idx % PALETTE.length] }} />
                </div>
                <span className="taxonomy-bar-num">
                  {item.count ? `${item.count.toLocaleString()} (${share.toFixed(1)}%)` : `${share.toFixed(2)}%`}
                </span>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

function MatrixTaxonomyView({ rows }: { rows: string[][] }) {
  const data = useMemo(() => parseMatrix(rows), [rows]);
  const [topN, setTopN] = useState(10);
  const [hovered, setHovered] = useState<{ sample: string; taxon: string; value: number } | null>(null);

  const rankedIndices = useMemo(() => {
    const totals = data.taxa.map((_, tIdx) => ({
      tIdx,
      mean: data.values.reduce((s, row) => s + row[tIdx], 0) / Math.max(1, data.samples.length),
    }));
    return totals.sort((a, b) => b.mean - a.mean).map(x => x.tIdx);
  }, [data]);

  const topIndices = rankedIndices.slice(0, topN);
  const restIndices = rankedIndices.slice(topN);

  return (
    <div className="taxonomy-viewer">
      <div className="viz-toolbar">
        <span className="viz-eyebrow">COHORT STACKED COMPOSITION</span>
        <label className="viz-control">
          Top {topN} taxa
          <input type="range" min={5} max={Math.min(18, data.taxa.length)} value={topN} onChange={e => setTopN(Number(e.target.value))} />
        </label>
        <span className="viz-count-pill">{data.samples.length} samples · {data.taxa.length} taxa</span>
      </div>

      <div className={`viz-hover-readout ${hovered ? '' : 'is-placeholder'}`} aria-live="polite">
        {hovered ? (
          <>
            <strong>{hovered.sample}</strong> · {hovered.taxon}: <strong>{hovered.value.toFixed(2)}%</strong>
          </>
        ) : (
          <span>Hover any bar segment to inspect sample and taxon abundance.</span>
        )}
      </div>

      <div className="taxonomy-stacked-scroll">
        <div className="taxonomy-stacked-bars">
          {data.samples.map((sample, sIdx) => {
            const row = data.values[sIdx];
            const total = row.reduce((a, b) => a + b, 0) || 1;
            const other = restIndices.reduce((s, idx) => s + row[idx], 0);
            return (
              <div className="stacked-col" key={sample}>
                <div className="stacked-col-track">
                  {topIndices.map((tIdx, colorIdx) => {
                    const val = row[tIdx];
                    const hPct = (val / total) * 100;
                    if (hPct < 0.2) return null;
                    return (
                      <div
                        key={tIdx}
                        className="stacked-seg"
                        style={{ height: `${hPct}%`, background: PALETTE[colorIdx % PALETTE.length] }}
                        onMouseEnter={() => setHovered({ sample, taxon: data.taxa[tIdx], value: (val / total) * 100 })}
                        onMouseLeave={() => setHovered(null)}
                        title={`${sample} · ${data.taxa[tIdx]}: ${((val / total) * 100).toFixed(2)}%`}
                      />
                    );
                  })}
                  {other > 0 && (
                    <div
                      className="stacked-seg"
                      style={{ height: `${(other / total) * 100}%`, background: '#94a3b8' }}
                      onMouseEnter={() => setHovered({ sample, taxon: 'Other taxa', value: (other / total) * 100 })}
                      onMouseLeave={() => setHovered(null)}
                    />
                  )}
                </div>
                <span className="stacked-col-label" title={sample}>{sample}</span>
              </div>
            );
          })}
        </div>
      </div>

      <div className="taxonomy-inline-legend">
        {topIndices.map((tIdx, colorIdx) => (
          <span className="taxonomy-legend-pill" key={tIdx}>
            <i style={{ background: PALETTE[colorIdx % PALETTE.length] }} />
            {data.taxa[tIdx]}
          </span>
        ))}
        {restIndices.length > 0 && (
          <span className="taxonomy-legend-pill">
            <i style={{ background: '#94a3b8' }} />
            Other ({restIndices.length})
          </span>
        )}
      </div>
    </div>
  );
}

export function TaxonomyViewer({ rows, mode }: { rows: string[][]; mode: TaxonomyMode }) {
  return mode === 'matrix' ? <MatrixTaxonomyView rows={rows} /> : <ProfileTaxonomyView rows={rows} />;
}
