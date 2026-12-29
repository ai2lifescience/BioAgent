import { useMemo, useState } from 'react';
import { useViewerWidth } from './useViewerWidth';

export type VariantVisualMode = 'lollipop' | 'coverage';

interface VariantPoint {
  pos: number;
  gene: string;
  ntChange: string;
  aaChange: string;
  effect: string;
  risk: 'High' | 'Medium' | 'Low' | 'None';
  riskDetails: string[];
  confidence: string;
}

interface SegmentDepth {
  segment: string;
  accession: string;
  meanDepth: number;
  status: string;
}

const RISK_COLOR: Record<VariantPoint['risk'], string> = {
  High: '#dc2626',
  Medium: '#d97706',
  Low: '#087f72',
  None: '#64748b',
};

const RISK_RANK: Record<VariantPoint['risk'], number> = {
  High: 3,
  Medium: 2,
  Low: 1,
  None: 0,
};

export function detectVariantTable(rows: string[][]): { mode: VariantVisualMode } | null {
  if (rows.length < 2) return null;
  const header = rows[0].map(h => h.trim().toLowerCase());
  if (header.includes('segment') && header.some(h => h.includes('mean_depth') || h === 'depth')) {
    return { mode: 'coverage' };
  }
  const hasPos = header.some(h => ['position', 'pos', 'nt_pos', 'aa_pos'].includes(h));
  const hasVar = header.some(h => ['variant_effect', 'amino_acid_variant', 'nucleotide_change', 'alt', 'immune_escape_risk'].includes(h));
  if (hasPos && hasVar) return { mode: 'lollipop' };
  return null;
}

function classifyRiskLevel(pairs: { label: string; val: string }[]): { level: VariantPoint['risk']; details: string[] } {
  let best: VariantPoint['risk'] = 'None';
  const details: string[] = [];
  for (const { label, val } of pairs) {
    const v = val.trim();
    if (!v || /^na$/i.test(v) || /^none$/i.test(v) || v === '0' || /^non-antigen/i.test(v)) continue;
    details.push(`${label}: ${v}`);
    const num = Number(v);
    if (Number.isFinite(num)) {
      if (num >= 2) best = 'High';
      else if (num >= 1 && RISK_RANK[best] < 2) best = 'Medium';
    } else if (/\bhigh\b|\bresistant\b|\bstrong\b/i.test(v)) {
      best = 'High';
    } else if (/\bmedium\b|\bmoderate\b|\bincreased\b/i.test(v) && RISK_RANK[best] < 2) {
      best = 'Medium';
    } else if ((/\blow\b|\bdetected\b|\byes\b/i.test(v) || /antigen\s*site/i.test(v)) && RISK_RANK[best] < 1) {
      best = 'Low';
    }
  }
  return { level: best, details };
}

function parseVariants(rows: string[][]): VariantPoint[] {
  const header = rows[0].map(h => h.trim().toLowerCase());
  const iPos = header.findIndex(h => ['position', 'pos', 'nt_pos', 'aa_pos'].includes(h));
  const iGene = header.findIndex(h => ['gene', 'segment', 'chrom', 'chr'].includes(h));
  const iNt = header.findIndex(h => ['nucleotide_change', 'nt_change', 'alt'].includes(h));
  const iAa = header.findIndex(h => ['amino_acid_variant', 'aa_change', 'protein_change'].includes(h));
  const iEff = header.findIndex(h => ['variant_effect', 'effect', 'consequence', 'annotation'].includes(h));
  const iConf = header.findIndex(h => ['call_confidence', 'confidence', 'filter'].includes(h));
  const riskCols = header
    .map((h, i) => ({ h, i }))
    .filter(({ h }) => /risk|resistance|escape|antigenic/i.test(h));

  const out: VariantPoint[] = [];
  for (const row of rows.slice(1)) {
    const pos = Number(row[iPos] ?? '');
    if (!Number.isFinite(pos)) continue;
    const gene = iGene >= 0 ? String(row[iGene] ?? 'Genome').trim() || 'Genome' : 'Genome';
    const ntChange = iNt >= 0 ? String(row[iNt] ?? '').trim() : '';
    const aaChange = iAa >= 0 ? String(row[iAa] ?? '').trim() : '';
    const effect = iEff >= 0 ? String(row[iEff] ?? '').trim() : '';
    const confidence = iConf >= 0 ? String(row[iConf] ?? '').trim() : '';
    const riskPairs = riskCols.map(({ h, i }) => ({
      label: h.replace(/_/g, ' '),
      val: String(row[i] ?? '').trim(),
    }));
    const { level, details } = classifyRiskLevel(riskPairs);
    out.push({ pos, gene, ntChange, aaChange, effect, risk: level, riskDetails: details, confidence });
  }
  return out;
}

function parseSegments(rows: string[][]): SegmentDepth[] {
  const header = rows[0].map(h => h.trim().toLowerCase());
  const iSeg = header.indexOf('segment');
  const iAcc = header.indexOf('accession');
  const iDepth = header.findIndex(h => h.includes('mean_depth') || h === 'depth');
  const iStat = header.findIndex(h => h.includes('status'));
  const out: SegmentDepth[] = [];
  for (const row of rows.slice(1)) {
    const segment = String(row[iSeg] ?? '').trim();
    if (!segment) continue;
    out.push({
      segment,
      accession: iAcc >= 0 ? String(row[iAcc] ?? '').trim() : '',
      meanDepth: Number(row[iDepth] ?? 0) || 0,
      status: iStat >= 0 ? String(row[iStat] ?? '').trim() : 'covered',
    });
  }
  return out;
}

function LollipopTrack({ rows }: { rows: string[][] }) {
  const variants = useMemo(() => parseVariants(rows), [rows]);
  const genes = useMemo(() => {
    const uniq = Array.from(new Set(variants.map(v => v.gene)));
    const score = (g: string) =>
      variants.reduce((acc, v) => acc + (v.gene === g ? (v.risk === 'High' ? 10 : v.risk === 'Medium' ? 4 : v.risk === 'Low' ? 1 : 0) : 0), 0);
    return uniq.sort((a, b) => score(b) - score(a));
  }, [variants]);
  const [selectedGene, setSelectedGene] = useState<string>(() => genes[0] || 'All');
  const [onlyNonSyn, setOnlyNonSyn] = useState(false);
  const [active, setActive] = useState<VariantPoint | null>(null);

  const visible = useMemo(() => {
    return variants
      .filter(v => {
        if (selectedGene !== 'All' && v.gene !== selectedGene) return false;
        if (onlyNonSyn && /^synonymous$/i.test(v.effect)) return false;
        return true;
      })
      .sort((a, b) => RISK_RANK[a.risk] - RISK_RANK[b.risk]);
  }, [variants, selectedGene, onlyNonSyn]);

  const maxPos = Math.max(100, ...visible.map(v => v.pos));
  const [trackRef, width] = useViewerWidth();
  const W = Math.max(270, width - 8);
  const H = 180;
  const PAD_L = W < 450 ? 20 : 42;
  const PAD_R = 24;
  const TRACK_Y = 142;

  const riskCounts = useMemo(() => {
    const c = { High: 0, Medium: 0, Low: 0, None: 0 };
    for (const v of visible) c[v.risk] += 1;
    return c;
  }, [visible]);

  return (
    <div className="variant-viewer">
      <div className="viz-toolbar">
        <label className="viz-control">
          Gene / Segment
          <select value={selectedGene} onChange={e => { setSelectedGene(e.target.value); setActive(null); }}>
            {genes.map(g => <option key={g} value={g}>{g}</option>)}
            {genes.length > 1 && <option value="All">All ({variants.length})</option>}
          </select>
        </label>
        <label className="viz-check">
          <input type="checkbox" checked={onlyNonSyn} onChange={e => setOnlyNonSyn(e.target.checked)} />
          Non-synonymous only
        </label>
        <div className="variant-risk-legend">
          {(['High', 'Medium', 'Low', 'None'] as const).map(level => (
            <span className="variant-legend-chip" key={level}>
              <i style={{ background: RISK_COLOR[level] }} />
              {level}: <strong>{riskCounts[level]}</strong>
            </span>
          ))}
        </div>
      </div>

      <div ref={trackRef} className="variant-svg-scroll">
        <svg viewBox={`0 0 ${W} ${H}`} className="variant-svg" role="img" aria-label="Variant lollipop track">
          {/* Gene backbone track */}
          <rect x={PAD_L} y={TRACK_Y - 5} width={W - PAD_L - PAD_R} height={10} rx="5" className="variant-backbone" />
          {[0, 0.25, 0.5, 0.75, 1].map(frac => {
            const x = PAD_L + frac * (W - PAD_L - PAD_R);
            return (
              <g key={frac}>
                <line x1={x} y1={TRACK_Y + 6} x2={x} y2={TRACK_Y + 12} className="variant-tick" />
                <text x={x} y={TRACK_Y + 25} textAnchor="middle" className="variant-axis-label">
                  {Math.round(frac * maxPos)}
                </text>
              </g>
            );
          })}
          {/* Lollipops */}
          {visible.map((v, idx) => {
            const x = PAD_L + (v.pos / maxPos) * (W - PAD_L - PAD_R);
            const stemH = v.risk === 'High' ? 106 : v.risk === 'Medium' ? 82 : v.risk === 'Low' ? 58 : (idx % 3) * 14 + 28;
            const y = TRACK_Y - stemH;
            const isActive = active === v;
            return (
              <g
                key={`${v.gene}-${v.pos}-${idx}`}
                className={`variant-lollipop ${isActive ? 'is-active' : ''}`}
                onMouseEnter={() => setActive(v)}
                onClick={() => setActive(v)}
              >
                <line x1={x} y1={TRACK_Y - 5} x2={x} y2={y} stroke={RISK_COLOR[v.risk]} strokeWidth={isActive ? 2.2 : 1.4} opacity={0.75} />
                <circle cx={x} cy={y} r={isActive ? 7 : v.risk === 'High' ? 6 : 4.5} fill={RISK_COLOR[v.risk]} stroke="var(--surface)" strokeWidth="1.5" />
                <title>{`${v.gene} pos ${v.pos} (${v.aaChange || v.ntChange}) · ${v.effect} · Risk: ${v.risk}`}</title>
              </g>
            );
          })}
        </svg>
      </div>

      <div className={`variant-detail-card ${active ? '' : 'is-placeholder'}`} aria-live="polite">
        {active ? (
          <>
            <div>
              <strong>{active.gene} · pos {active.pos}</strong>
              {active.aaChange && <code>{active.aaChange}</code>}
              {active.ntChange && <code>{active.ntChange}</code>}
              {active.effect && <span className="variant-effect-pill">{active.effect}</span>}
            </div>
            <div className="variant-detail-meta">
              <span>Risk: <strong style={{ color: RISK_COLOR[active.risk] }}>{active.risk}</strong></span>
              {active.confidence && <span>Confidence: {active.confidence}</span>}
              {active.riskDetails.length > 0 && <span>{active.riskDetails.join(' · ')}</span>}
            </div>
          </>
        ) : (
          <span className="variant-detail-placeholder">Hover or click any lollipop marker to inspect mutation details and risk annotations.</span>
        )}
      </div>
    </div>
  );
}

function SegmentCoverageChart({ rows }: { rows: string[][] }) {
  const segments = useMemo(() => parseSegments(rows), [rows]);
  const [threshold, setThreshold] = useState(20);
  const maxDepth = Math.max(threshold * 1.2, ...segments.map(s => s.meanDepth), 10);

  return (
    <div className="variant-viewer">
      <div className="viz-toolbar">
        <span className="viz-eyebrow">SEGMENT COVERAGE DEPTH</span>
        <label className="viz-control">
          Threshold ({threshold}×)
          <input type="range" min={5} max={50} step={5} value={threshold} onChange={e => setThreshold(Number(e.target.value))} />
        </label>
        <span className="viz-count-pill">
          {segments.filter(s => s.meanDepth >= threshold).length} / {segments.length} ≥ {threshold}×
        </span>
      </div>

      <div className="coverage-bars">
        {segments.map(seg => {
          const pct = (seg.meanDepth / maxDepth) * 100;
          const threshPct = (threshold / maxDepth) * 100;
          const pass = seg.meanDepth >= threshold;
          return (
            <div className="coverage-row" key={seg.segment}>
              <div className="coverage-label">
                <strong>{seg.segment}</strong>
                {seg.accession && <small>{seg.accession}</small>}
              </div>
              <div className="coverage-track">
                <div className={`coverage-fill ${pass ? 'is-pass' : 'is-low'}`} style={{ width: `${pct}%` }} />
                <span className="coverage-threshold-line" style={{ left: `${threshPct}%` }} title={`Threshold: ${threshold}×`} />
              </div>
              <span className="coverage-value">{seg.meanDepth.toFixed(2)}×</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export function VariantLollipopViewer({ rows, mode }: { rows: string[][]; mode: VariantVisualMode }) {
  return mode === 'coverage' ? <SegmentCoverageChart rows={rows} /> : <LollipopTrack rows={rows} />;
}
