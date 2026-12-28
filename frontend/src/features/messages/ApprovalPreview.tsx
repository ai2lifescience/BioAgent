import { Fragment, useMemo, useState } from 'react';
import type { ReactNode } from 'react';
import type { Approval } from '../../types';

interface WorkflowStep {
  id: string;
  pipeline: string;
  depends_on?: string[];
  inputs?: Record<string, unknown>;
  params?: Record<string, unknown>;
  cores?: number;
  timeout?: number;
  reason?: string;
  input_reasons?: Record<string, string>;
  status?: string;
}

interface WorkflowPlan {
  workflow_id: string;
  status?: string;
  step_count?: number;
  steps: WorkflowStep[];
}

interface PipelineInputItem {
  path?: string;
  size?: number;
  sha256?: string;
}

interface SinglePipelinePlan {
  pipeline_name: string;
  engine?: string;
  wdl_engine?: string;
  cores?: number;
  timeout_seconds?: number;
  max_memory_mb?: number;
  inputs?: Record<string, PipelineInputItem[] | string | string[]>;
  parameters?: Record<string, unknown>;
  outputs?: Record<string, unknown> | string[];
}

export interface LiveStepState {
  status: string;
  elapsedSeconds?: number;
}

export interface ApprovalSummaryMeta {
  kind: 'workflow' | 'pipeline' | 'python' | 'generic';
  title: string;
  subtitle: string;
  approveLabel: string;
  destructive: boolean;
  badges: string[];
}

function cleanFileName(raw: string): string {
  const leaf = String(raw || '').split('/').pop() || String(raw || '');
  return leaf.replace(/^[0-9a-fA-F]{32}_/, '') || leaf;
}

function humanizeSlug(raw: string): string {
  return String(raw || '')
    .replace(/[_-]+/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
    .replace(/\b([a-z])/g, (_, ch: string) => ch.toUpperCase())
    .replace(/\bQc\b/g, 'QC')
    .replace(/\bPhi\b/g, 'PHI')
    .replace(/\bTcdb\b/g, 'TCDB')
    .replace(/\bKmer\b/g, 'k-mer')
    .replace(/\bMlst\b/g, 'MLST')
    .replace(/\bUnivec\b/g, 'UniVec')
    .replace(/\bCovid19\b/g, 'COVID-19')
    .replace(/\bMetax\b/g, 'MetaX')
    .replace(/\bWdl\b/g, 'WDL');
}

function formatBytes(value: number | undefined): string {
  const size = Number(value || 0);
  if (!size) return '';
  const units = ['B', 'KB', 'MB', 'GB'];
  const idx = Math.min(Math.floor(Math.log(size) / Math.log(1024)), units.length - 1);
  return `${(size / 1024 ** idx).toFixed(idx ? 1 : 0)} ${units[idx]}`;
}

function formatDuration(seconds: number | undefined): string {
  const s = Number(seconds || 0);
  if (!s) return '';
  if (s < 60) return `${s}s`;
  if (s < 3600) return `${Math.round(s / 60)}m`;
  const hrs = s / 3600;
  return Number.isInteger(hrs) ? `${hrs}h` : `${hrs.toFixed(1)}h`;
}

function commandStringOf(item: Approval): string {
  const args = item.arguments;
  if (args && typeof args === 'object' && Array.isArray(args.commands) && typeof args.commands[0] === 'string') {
    return args.commands[0];
  }
  return '';
}

function isWorkflowPlan(plan: unknown): plan is WorkflowPlan {
  return Boolean(
    plan &&
      typeof plan === 'object' &&
      'workflow_id' in plan &&
      Array.isArray((plan as WorkflowPlan).steps),
  );
}

function isSinglePipelinePlan(plan: unknown): plan is SinglePipelinePlan {
  return Boolean(
    plan &&
      typeof plan === 'object' &&
      'pipeline_name' in plan &&
      typeof (plan as SinglePipelinePlan).pipeline_name === 'string',
  );
}

function formatDagSummary(steps: WorkflowStep[]): string {
  if (!steps.length) return '';
  const dag = layoutDag(steps);
  const byLayer = new Map<number, string[]>();
  for (const node of dag.nodes) {
    const list = byLayer.get(node.layer) || [];
    list.push(node.step.id);
    byLayer.set(node.layer, list);
  }
  return Array.from(byLayer.entries())
    .sort((a, b) => a[0] - b[0])
    .map(([, ids]) => (ids.length > 1 ? `(${ids.join(' ‖ ')})` : ids[0]))
    .join(' → ');
}

export function describeApproval(item: Approval): ApprovalSummaryMeta {
  const cmd = commandStringOf(item);
  const isCancel = /\b(workflow-cancel|cancel)\b/.test(cmd);
  const rawArgs = item.arguments && typeof item.arguments === 'object' ? (item.arguments as Record<string, unknown>) : null;

  if (isWorkflowPlan(item.plan)) {
    const steps = item.plan.steps || [];
    const count = item.plan.step_count || steps.length;
    const summary = formatDagSummary(steps);
    return {
      kind: 'workflow',
      title: isCancel ? `Cancel ${count}-Step Workflow` : `Approve ${count}-Step Workflow`,
      subtitle: summary || `Workflow ${item.plan.workflow_id.slice(0, 8)}`,
      approveLabel: isCancel ? 'Approve Cancel' : 'Approve & Run Workflow',
      destructive: isCancel,
      badges: [`${count} steps`, `ID ${item.plan.workflow_id.slice(0, 8)}`],
    };
  }

  if (isSinglePipelinePlan(item.plan)) {
    const displayName = humanizeSlug(item.plan.pipeline_name);
    const engineParts = [item.plan.engine?.toUpperCase(), item.plan.wdl_engine ? humanizeSlug(item.plan.wdl_engine) : ''].filter(Boolean);
    const badges: string[] = [];
    if (engineParts.length) badges.push(engineParts.join(' · '));
    if (item.plan.cores) badges.push(`${item.plan.cores} ${item.plan.cores === 1 ? 'core' : 'cores'}`);
    if (item.plan.max_memory_mb) badges.push(`${Math.round(item.plan.max_memory_mb / 1024)} GB`);
    const dur = formatDuration(item.plan.timeout_seconds);
    if (dur) badges.push(`max ${dur}`);
    return {
      kind: 'pipeline',
      title: isCancel ? `Cancel Pipeline: ${displayName}` : `Approve Pipeline: ${displayName}`,
      subtitle: item.plan.pipeline_name,
      approveLabel: isCancel ? 'Approve Cancel' : 'Approve & Run',
      destructive: isCancel,
      badges,
    };
  }

  if (rawArgs && typeof rawArgs.code === 'string') {
    const lines = rawArgs.code.split('\n').length;
    const inputs = Array.isArray(rawArgs.input_paths) ? rawArgs.input_paths.length : 0;
    const outputs = Array.isArray(rawArgs.output_paths) ? rawArgs.output_paths.length : 0;
    const timeout = typeof rawArgs.timeout_seconds === 'number' ? rawArgs.timeout_seconds : 60;
    const badges = [`${lines} ${lines === 1 ? 'line' : 'lines'}`, `timeout ${timeout}s`];
    if (inputs) badges.unshift(`reads ${inputs} ${inputs === 1 ? 'file' : 'files'}`);
    if (outputs) badges.push(`${outputs} expected ${outputs === 1 ? 'output' : 'outputs'}`);
    return {
      kind: 'python',
      title: 'Approve Python Analysis',
      subtitle: inputs
        ? `Reads ${inputs} workspace ${inputs === 1 ? 'file' : 'files'} · ${lines} lines`
        : `${lines}-line workspace script`,
      approveLabel: 'Approve & Run Script',
      destructive: false,
      badges,
    };
  }

  return {
    kind: 'generic',
    title: `Review ${humanizeSlug(item.tool_name || 'requested operation')}`,
    subtitle: item.tool_name || 'Tool execution',
    approveLabel: 'Approve',
    destructive: false,
    badges: [],
  };
}

// ---------------------------------------------------------------------------
// Interactive SVG DAG for Multi-Step Workflows
// ---------------------------------------------------------------------------

interface DagNode {
  step: WorkflowStep;
  layer: number;
  row: number;
  x: number;
  y: number;
  deps: string[];
}

function stepDependencies(step: WorkflowStep): string[] {
  const deps = new Set<string>(Array.isArray(step.depends_on) ? step.depends_on : []);
  const collectRefs = (val: unknown) => {
    if (!val) return;
    if (Array.isArray(val)) {
      val.forEach(collectRefs);
    } else if (typeof val === 'object' && 'step' in (val as Record<string, unknown>)) {
      const s = (val as Record<string, unknown>).step;
      if (typeof s === 'string' && s) deps.add(s);
    }
  };
  if (step.inputs && typeof step.inputs === 'object') {
    Object.values(step.inputs).forEach(collectRefs);
  }
  return Array.from(deps);
}

function layoutDag(steps: WorkflowStep[], compact = false) {
  const byId = new Map(steps.map(s => [s.id, s]));
  const depthMemo = new Map<string, number>();
  const visiting = new Set<string>();

  const depthOf = (id: string): number => {
    if (depthMemo.has(id)) return depthMemo.get(id)!;
    if (visiting.has(id)) return 0;
    visiting.add(id);
    const step = byId.get(id);
    if (!step) return 0;
    const deps = stepDependencies(step).filter(d => byId.has(d));
    const d = deps.length ? 1 + Math.max(...deps.map(depthOf)) : 0;
    visiting.delete(id);
    depthMemo.set(id, d);
    return d;
  };

  const layers = new Map<number, WorkflowStep[]>();
  for (const step of steps) {
    const layer = depthOf(step.id);
    const list = layers.get(layer) || [];
    list.push(step);
    layers.set(layer, list);
  }

  const NODE_W = compact ? 118 : 164;
  const NODE_H = compact ? 30 : 52;
  const COL_GAP = compact ? 40 : 56;
  const ROW_GAP = compact ? 8 : 14;
  const PAD_X = compact ? 10 : 16;
  const PAD_Y = compact ? 8 : 14;

  const maxLayer = Math.max(0, ...layers.keys());
  const maxRows = Math.max(1, ...Array.from(layers.values()).map(arr => arr.length));
  const totalH = PAD_Y * 2 + maxRows * NODE_H + (maxRows - 1) * ROW_GAP;
  const totalW = PAD_X * 2 + (maxLayer + 1) * NODE_W + maxLayer * COL_GAP;

  const nodes: DagNode[] = [];
  const nodeMap = new Map<string, DagNode>();

  for (let col = 0; col <= maxLayer; col += 1) {
    const list = layers.get(col) || [];
    const colH = list.length * NODE_H + Math.max(0, list.length - 1) * ROW_GAP;
    const startY = (totalH - colH) / 2;
    list.forEach((step, row) => {
      const node: DagNode = {
        step,
        layer: col,
        row,
        x: PAD_X + col * (NODE_W + COL_GAP),
        y: startY + row * (NODE_H + ROW_GAP),
        deps: stepDependencies(step).filter(d => byId.has(d)),
      };
      nodes.push(node);
      nodeMap.set(step.id, node);
    });
  }

  const edges: Array<{ from: DagNode; to: DagNode }> = [];
  for (const node of nodes) {
    for (const dep of node.deps) {
      const parent = nodeMap.get(dep);
      if (parent) edges.push({ from: parent, to: node });
    }
  }

  return { nodes, edges, width: totalW, height: totalH, nodeW: NODE_W, nodeH: NODE_H };
}

function renderInputValue(value: unknown): ReactNode {
  if (Array.isArray(value)) {
    return (
      <span className="approval-pill-group">
        {value.map((entry, idx) => (
          <Fragment key={idx}>{renderInputValue(entry)}</Fragment>
        ))}
      </span>
    );
  }
  if (value && typeof value === 'object' && 'step' in (value as Record<string, unknown>)) {
    const ref = value as { step?: string; output?: string };
    return (
      <span className="approval-chip approval-chip-link" title={`Output '${ref.output}' from step '${ref.step}'`}>
        ← {ref.step}.{ref.output}
      </span>
    );
  }
  const str = String(value ?? '');
  return (
    <span className="approval-chip approval-chip-file" title={str}>
      {cleanFileName(str)}
    </span>
  );
}

function statusClassOf(status: string | undefined): 'running' | 'succeeded' | 'failed' | 'waiting' {
  const s = String(status || '').toLowerCase();
  if (s === 'running' || s === 'queued' || s === 'cancelling') return 'running';
  if (s === 'succeeded' || s === 'ok' || s === 'completed') return 'succeeded';
  if (s === 'failed' || s === 'error' || s === 'blocked' || s === 'cancelled') return 'failed';
  return 'waiting';
}

function WorkflowDagPreview({ plan, stepStatuses }: { plan: WorkflowPlan; stepStatuses?: Record<string, LiveStepState> }) {
  const steps = plan.steps || [];
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const dag = useMemo(() => layoutDag(steps), [steps]);

  const highlightedIds = useMemo(() => {
    if (!selectedId) return null;
    const set = new Set<string>([selectedId]);
    for (const e of dag.edges) {
      if (e.from.step.id === selectedId) set.add(e.to.step.id);
      if (e.to.step.id === selectedId) set.add(e.from.step.id);
    }
    return set;
  }, [dag.edges, selectedId]);

  return (
    <div className="approval-structured">
      <div className="approval-dag-wrap" aria-label="Workflow dependency graph">
        <div className="approval-section-label">
          <span>Execution Graph</span>
          <small>Click a step to highlight its connections</small>
        </div>
        <div className="approval-dag-scroll">
          <svg
            className="approval-dag-svg"
            viewBox={`0 0 ${dag.width} ${dag.height}`}
            style={{ width: `${Math.max(dag.width, 320)}px`, height: `${dag.height}px` }}
            role="img"
            aria-label={`${steps.length}-step workflow dependency graph`}
          >
            <defs>
              <marker id="dag-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" className="dag-arrow-fill" />
              </marker>
              <marker id="dag-arrow-active" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" className="dag-arrow-active-fill" />
              </marker>
            </defs>
            {dag.edges.map(({ from, to }) => {
              const x1 = from.x + dag.nodeW;
              const y1 = from.y + dag.nodeH / 2;
              const x2 = to.x;
              const y2 = to.y + dag.nodeH / 2;
              const dx = Math.max(24, (x2 - x1) * 0.5);
              const isActive = selectedId === from.step.id || selectedId === to.step.id;
              const isDim = Boolean(selectedId && !isActive);
              return (
                <path
                  key={`${from.step.id}->${to.step.id}`}
                  d={`M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2 - 2} ${y2}`}
                  className={`dag-edge ${isActive ? 'is-active' : ''} ${isDim ? 'is-dim' : ''}`}
                  markerEnd={isActive ? 'url(#dag-arrow-active)' : 'url(#dag-arrow)'}
                />
              );
            })}
            {dag.nodes.map((node, idx) => {
              const isSelected = selectedId === node.step.id;
              const isDim = Boolean(highlightedIds && !highlightedIds.has(node.step.id));
              const live = stepStatuses?.[node.step.id];
              const stClass = statusClassOf(live?.status || node.step.status);
              const shortLabel = humanizeSlug(node.step.pipeline);
              const clippedLabel = shortLabel.length > 22 ? `${shortLabel.slice(0, 21)}…` : shortLabel;
              return (
                <g
                  key={node.step.id}
                  transform={`translate(${node.x}, ${node.y})`}
                  className={`dag-node dag-state-${stClass} ${isSelected ? 'is-selected' : ''} ${isDim ? 'is-dim' : ''}`}
                  onClick={() => setSelectedId(prev => (prev === node.step.id ? null : node.step.id))}
                >
                  <title>{`${node.step.id}: ${shortLabel}${live?.status ? ` (${live.status})` : ''}`}</title>
                  <rect width={dag.nodeW} height={dag.nodeH} rx="9" ry="9" className="dag-node-box" />
                  <circle cx="17" cy="18" r="8.5" className="dag-node-badge" />
                  <text x="17" y="21.5" textAnchor="middle" className="dag-node-num">
                    {stClass === 'succeeded' ? '✓' : stClass === 'failed' ? '✕' : idx + 1}
                  </text>
                  <text x="31" y="21.5" className="dag-node-id">
                    {node.step.id}
                  </text>
                  {live?.elapsedSeconds !== undefined && stClass === 'succeeded' && (
                    <text x={dag.nodeW - 9} y="21" textAnchor="end" className="dag-node-time">
                      {formatDuration(Math.round(live.elapsedSeconds))}
                    </text>
                  )}
                  <text x="11" y="40" className="dag-node-pipe">
                    {clippedLabel}
                  </text>
                </g>
              );
            })}
          </svg>
        </div>
      </div>

      <div className="approval-steps-list">
        {steps.map((step, index) => {
          const inputEntries = Object.entries(step.inputs || {});
          const paramEntries = Object.entries(step.params || {});
          const noteEntries = Object.entries(step.input_reasons || {});
          const isSelected = selectedId === step.id;
          const isDim = Boolean(highlightedIds && !highlightedIds.has(step.id));
          const hasCaveat = [step.reason || '', ...noteEntries.map(([, v]) => v)].some(text =>
            /\b(does not pair|caveat|warning|demo|separately|not paired)\b/i.test(text),
          );
          return (
            <div
              key={step.id}
              className={`approval-step-card ${isSelected ? 'is-selected' : ''} ${isDim ? 'is-dim' : ''}`}
              onClick={() => setSelectedId(prev => (prev === step.id ? null : step.id))}
            >
              <div className="approval-step-head">
                <span className="approval-step-num">{index + 1}</span>
                <div className="approval-step-titles">
                  <strong>{step.id}</strong>
                  <span>{humanizeSlug(step.pipeline)}</span>
                </div>
                <div className="approval-step-meta">
                  {step.cores ? <span>{step.cores} {step.cores === 1 ? 'core' : 'cores'}</span> : null}
                  {step.timeout ? <span>max {formatDuration(step.timeout)}</span> : null}
                </div>
              </div>

              {inputEntries.length > 0 && (
                <div className="approval-kv-grid">
                  {inputEntries.map(([slot, val]) => (
                    <div className="approval-kv-row" key={slot}>
                      <span className="approval-kv-key">{slot}</span>
                      <div className="approval-kv-val">{renderInputValue(val)}</div>
                    </div>
                  ))}
                </div>
              )}

              {paramEntries.length > 0 && (
                <div className="approval-param-strip">
                  <span className="approval-kv-key">Params</span>
                  <div className="approval-pill-group">
                    {paramEntries.map(([k, v]) => (
                      <span className="approval-chip approval-chip-param" key={k}>
                        {k}: <strong>{typeof v === 'object' ? JSON.stringify(v) : String(v)}</strong>
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {step.reason && (
                <p className={`approval-step-reason ${hasCaveat ? 'has-caveat' : ''}`}>
                  {step.reason}
                  {noteEntries
                    .filter(([, text]) => /\b(does not pair|caveat|warning|demo|separately)\b/i.test(text))
                    .map(([slot, text]) => (
                      <span className="approval-caveat-note" key={slot}>
                        Note ({slot}): {text}
                      </span>
                    ))}
                </p>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Single Pipeline Structured Card
// ---------------------------------------------------------------------------

function SinglePipelinePreview({ plan }: { plan: SinglePipelinePlan }) {
  const [showAllParams, setShowAllParams] = useState(false);
  const inputEntries = Object.entries(plan.inputs || {});
  const allParams = Object.entries(plan.parameters || {}).filter(([, v]) => v !== null && v !== undefined && v !== '');
  // Surface non-path parameters first (sample_id, host_name, flags), tucking long container/DB paths behind "Show all"
  const primaryParams = allParams.filter(([k, v]) => {
    const s = String(v);
    if (s.startsWith('/') && s.length > 26) return false;
    if (/docker_image|index_root|index_prefix|db_dir|script_dir/i.test(k)) return false;
    return true;
  });
  const hiddenCount = allParams.length - primaryParams.length;
  const visibleParams = showAllParams ? allParams : primaryParams.length ? primaryParams : allParams.slice(0, 6);

  const outputNames = Array.isArray(plan.outputs)
    ? plan.outputs.map(String)
    : plan.outputs && typeof plan.outputs === 'object'
      ? Object.keys(plan.outputs)
      : [];

  return (
    <div className="approval-structured">
      {inputEntries.length > 0 && (
        <div className="approval-section">
          <div className="approval-section-label"><span>Inputs</span></div>
          <div className="approval-kv-grid">
            {inputEntries.map(([slot, val]) => {
              const items: PipelineInputItem[] = Array.isArray(val)
                ? val.map(v => (typeof v === 'string' ? { path: v } : (v as PipelineInputItem)))
                : typeof val === 'string'
                  ? [{ path: val }]
                  : [];
              return (
                <div className="approval-kv-row" key={slot}>
                  <span className="approval-kv-key">{slot}</span>
                  <div className="approval-pill-group">
                    {items.map((item, idx) => (
                      <span className="approval-chip approval-chip-file" key={idx} title={item.path || ''}>
                        {cleanFileName(item.path || '')}
                        {item.size ? <small> · {formatBytes(item.size)}</small> : null}
                      </span>
                    ))}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {visibleParams.length > 0 && (
        <div className="approval-section">
          <div className="approval-section-label">
            <span>Parameters</span>
            {hiddenCount > 0 && (
              <button type="button" className="approval-inline-toggle" onClick={() => setShowAllParams(prev => !prev)}>
                {showAllParams ? 'Hide deployment paths' : `+ ${hiddenCount} deployment settings`}
              </button>
            )}
          </div>
          <div className="approval-pill-group">
            {visibleParams.map(([k, v]) => {
              const formatted = typeof v === 'object' ? JSON.stringify(v) : String(v);
              return (
                <span className="approval-chip approval-chip-param" key={k} title={`${k} = ${formatted}`}>
                  {k}: <strong>{formatted.length > 42 ? `${formatted.slice(0, 40)}…` : formatted}</strong>
                </span>
              );
            })}
          </div>
        </div>
      )}

      {outputNames.length > 0 && (
        <div className="approval-section">
          <div className="approval-section-label"><span>Expected Outputs</span></div>
          <div className="approval-pill-group">
            {outputNames.map(name => (
              <span className="approval-chip approval-chip-output" key={name}>{name}</span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Python Code Preview (I/O Scope + Lightweight Syntax Highlighting + Line Numbers)
// ---------------------------------------------------------------------------

const PY_TOKEN_RE =
  /(#.*$|"""[\s\S]*?"""|'''[\s\S]*?'''|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|@\w+|\b(?:import|from|as|def|class|return|if|elif|else|for|while|in|not|and|or|is|None|True|False|try|except|finally|with|raise|yield|lambda|pass|break|continue|assert|async|await)\b|\b(?:print|len|range|dict|list|set|tuple|str|int|float|bool|open|enumerate|zip|sorted|sum|min|max|abs|round|isinstance|Path)\b|\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\b)/gm;

const PY_KEYWORDS = new Set([
  'import', 'from', 'as', 'def', 'class', 'return', 'if', 'elif', 'else', 'for', 'while',
  'in', 'not', 'and', 'or', 'is', 'None', 'True', 'False', 'try', 'except', 'finally',
  'with', 'raise', 'yield', 'lambda', 'pass', 'break', 'continue', 'assert', 'async', 'await',
]);

function highlightPythonLine(line: string): ReactNode {
  if (!line) return ' ';
  const nodes: ReactNode[] = [];
  let last = 0;
  let match: RegExpExecArray | null;
  PY_TOKEN_RE.lastIndex = 0;
  while ((match = PY_TOKEN_RE.exec(line)) !== null) {
    if (match.index > last) nodes.push(line.slice(last, match.index));
    const token = match[0];
    let cls = 'tok-num';
    if (token.startsWith('#')) cls = 'tok-comment';
    else if (token.startsWith('"') || token.startsWith("'")) cls = 'tok-str';
    else if (token.startsWith('@')) cls = 'tok-dec';
    else if (PY_KEYWORDS.has(token)) cls = 'tok-kw';
    else if (/^[A-Za-z_]/.test(token)) cls = 'tok-fn';
    nodes.push(<span className={cls} key={match.index}>{token}</span>);
    last = match.index + token.length;
  }
  if (last < line.length) nodes.push(line.slice(last));
  return nodes;
}

function PythonCodePreview({ args }: { args: Record<string, unknown> }) {
  const code = String(args.code || '');
  const lines = useMemo(() => code.split('\n'), [code]);
  const COLLAPSE_LIMIT = 14;
  const isLong = lines.length > COLLAPSE_LIMIT + 3;
  const [expanded, setExpanded] = useState(false);
  const [copied, setCopied] = useState(false);

  const inputs = Array.isArray(args.input_paths) ? args.input_paths.map(String) : [];
  const outputs = Array.isArray(args.output_paths) ? args.output_paths.map(String) : [];
  const visibleLines = isLong && !expanded ? lines.slice(0, COLLAPSE_LIMIT) : lines;

  const copyCode = async () => {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      setTimeout(() => setCopied(false), 1600);
    } catch {
      /* ignore clipboard errors in headless/insecure contexts */
    }
  };

  return (
    <div className="approval-structured">
      {(inputs.length > 0 || outputs.length > 0) && (
        <div className="approval-io-bar">
          {inputs.length > 0 && (
            <div className="approval-kv-row">
              <span className="approval-kv-key">Reads</span>
              <div className="approval-pill-group">
                {inputs.map(p => (
                  <span className="approval-chip approval-chip-file" key={p} title={p}>{cleanFileName(p)}</span>
                ))}
              </div>
            </div>
          )}
          {outputs.length > 0 && (
            <div className="approval-kv-row">
              <span className="approval-kv-key">Writes</span>
              <div className="approval-pill-group">
                {outputs.map(p => (
                  <span className="approval-chip approval-chip-output" key={p} title={p}>{cleanFileName(p)}</span>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      <div className="approval-code-shell">
        <div className="approval-code-toolbar">
          <span>Python · {lines.length} {lines.length === 1 ? 'line' : 'lines'}</span>
          <div className="approval-code-tools">
            {isLong && (
              <button type="button" className="approval-code-btn" onClick={() => setExpanded(prev => !prev)}>
                {expanded ? 'Collapse' : `Expand all ${lines.length} lines`}
              </button>
            )}
            <button type="button" className="approval-code-btn" onClick={() => void copyCode()}>
              {copied ? 'Copied' : 'Copy'}
            </button>
          </div>
        </div>
        <pre className="approval-code">
          <code>
            {visibleLines.map((line, i) => (
              <span className="approval-code-line" key={i}>
                <span className="approval-line-no">{i + 1}</span>
                <span className="approval-line-src">{highlightPythonLine(line)}</span>
              </span>
            ))}
          </code>
        </pre>
        {isLong && !expanded && (
          <button type="button" className="approval-code-more" onClick={() => setExpanded(true)}>
            Show remaining {lines.length - COLLAPSE_LIMIT} lines…
          </button>
        )}
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Generic Fallback Preview
// ---------------------------------------------------------------------------

function GenericApprovalPreview({ args }: { args: Record<string, unknown> | undefined }) {
  const entries = Object.entries(args || {});
  if (!entries.length) return <p className="approval-empty-note">No arguments supplied.</p>;
  return (
    <div className="approval-structured">
      <div className="approval-kv-grid">
        {entries.map(([k, v]) => (
          <div className="approval-kv-row" key={k}>
            <span className="approval-kv-key">{k}</span>
            <span className="approval-kv-val">
              {typeof v === 'object' ? JSON.stringify(v) : String(v)}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Compact Post-Decision Summary (keeps a simple visual version after approval)
// ---------------------------------------------------------------------------

function CompactWorkflowDag({ plan, stepStatuses }: { plan: WorkflowPlan; stepStatuses?: Record<string, LiveStepState> }) {
  const steps = plan.steps || [];
  const dag = useMemo(() => layoutDag(steps, true), [steps]);
  const markerId = `dag-arrow-mini-${plan.workflow_id.slice(0, 8)}`;

  return (
    <div className="approval-compact approval-compact-dag" aria-label="Compact workflow graph">
      <div className="approval-dag-scroll">
        <svg
          className="approval-dag-svg"
          viewBox={`0 0 ${dag.width} ${dag.height}`}
          style={{ width: `${Math.max(dag.width, 220)}px`, height: `${dag.height}px` }}
          role="img"
          aria-label={`${steps.length}-step workflow graph`}
        >
          <defs>
            <marker id={markerId} viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">
              <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" className="dag-arrow-active-fill" />
            </marker>
          </defs>
          {dag.edges.map(({ from, to }) => {
            const x1 = from.x + dag.nodeW;
            const y1 = from.y + dag.nodeH / 2;
            const x2 = to.x;
            const y2 = to.y + dag.nodeH / 2;
            const dx = Math.max(18, (x2 - x1) * 0.5);
            return (
              <path
                key={`${from.step.id}->${to.step.id}`}
                d={`M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2 - 2} ${y2}`}
                className="dag-edge dag-edge-mini"
                markerEnd={`url(#${markerId})`}
              />
            );
          })}
          {dag.nodes.map((node, idx) => {
            const live = stepStatuses?.[node.step.id];
            const stClass = statusClassOf(live?.status || node.step.status);
            const label = node.step.id.length > 12 ? `${node.step.id.slice(0, 11)}…` : node.step.id;
            return (
              <g key={node.step.id} transform={`translate(${node.x}, ${node.y})`} className={`dag-node-mini dag-state-${stClass}`}>
                <title>{`${node.step.id}: ${humanizeSlug(node.step.pipeline)}${live?.status ? ` · ${live.status}` : ''}`}</title>
                <rect width={dag.nodeW} height={dag.nodeH} rx="7" ry="7" className="dag-node-box" />
                <circle cx="14" cy={dag.nodeH / 2} r="7.5" className="dag-node-badge" />
                <text x="14" y={dag.nodeH / 2 + 3.5} textAnchor="middle" className="dag-node-num">
                  {stClass === 'succeeded' ? '✓' : stClass === 'failed' ? '✕' : idx + 1}
                </text>
                <text x="27" y={dag.nodeH / 2 + 4} className="dag-node-id-mini">
                  {label}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
}

export function ApprovalCompactSummary({ item, stepStatuses }: { item: Approval; stepStatuses?: Record<string, LiveStepState> }) {
  const rawArgs = item.arguments && typeof item.arguments === 'object' ? (item.arguments as Record<string, unknown>) : undefined;

  if (isWorkflowPlan(item.plan)) {
    return <CompactWorkflowDag plan={item.plan} stepStatuses={stepStatuses} />;
  }

  if (isSinglePipelinePlan(item.plan)) {
    const inputChips: string[] = [];
    for (const val of Object.values(item.plan.inputs || {})) {
      const arr = Array.isArray(val) ? val : [val];
      for (const entry of arr) {
        const p = typeof entry === 'string' ? entry : (entry as PipelineInputItem)?.path;
        if (p) inputChips.push(cleanFileName(p));
      }
    }
    const paramChips = Object.entries(item.plan.parameters || {})
      .filter(([k, v]) => v !== null && v !== undefined && v !== '' && !String(v).startsWith('/') && !/docker_image|index_root|index_prefix|db_dir|script_dir/i.test(k))
      .slice(0, 3);
    if (!inputChips.length && !paramChips.length) return null;
    return (
      <div className="approval-compact approval-compact-strip">
        {inputChips.map(name => (
          <span className="approval-chip approval-chip-file" key={name}>{name}</span>
        ))}
        {paramChips.map(([k, v]) => (
          <span className="approval-chip approval-chip-param" key={k}>
            {k}: <strong>{String(v)}</strong>
          </span>
        ))}
      </div>
    );
  }

  if (rawArgs && typeof rawArgs.code === 'string') {
    const inputs = Array.isArray(rawArgs.input_paths) ? rawArgs.input_paths.map(String) : [];
    const outputs = Array.isArray(rawArgs.output_paths) ? rawArgs.output_paths.map(String) : [];
    if (!inputs.length && !outputs.length) return null;
    return (
      <div className="approval-compact approval-compact-strip">
        {inputs.map(p => (
          <span className="approval-chip approval-chip-file" key={`in-${p}`} title={p}>← {cleanFileName(p)}</span>
        ))}
        {outputs.map(p => (
          <span className="approval-chip approval-chip-output" key={`out-${p}`} title={p}>→ {cleanFileName(p)}</span>
        ))}
      </div>
    );
  }

  return null;
}

// ---------------------------------------------------------------------------
// Unified Body + Secondary Raw JSON Toggle
// ---------------------------------------------------------------------------

export function ApprovalPreview({ item, stepStatuses }: { item: Approval; stepStatuses?: Record<string, LiveStepState> }) {
  const rawArgs = item.arguments && typeof item.arguments === 'object' ? (item.arguments as Record<string, unknown>) : undefined;
  const rawPayload = item.plan ? { action: item.arguments, plan: item.plan } : item.arguments;

  return (
    <div className="approval-body">
      {isWorkflowPlan(item.plan) ? (
        <WorkflowDagPreview plan={item.plan} stepStatuses={stepStatuses} />
      ) : isSinglePipelinePlan(item.plan) ? (
        <SinglePipelinePreview plan={item.plan} />
      ) : rawArgs && typeof rawArgs.code === 'string' ? (
        <PythonCodePreview args={rawArgs} />
      ) : (
        <GenericApprovalPreview args={rawArgs} />
      )}
      <details className="approval-raw">
        <summary>View raw JSON</summary>
        <pre>{JSON.stringify(rawPayload, null, 2)}</pre>
      </details>
    </div>
  );
}
