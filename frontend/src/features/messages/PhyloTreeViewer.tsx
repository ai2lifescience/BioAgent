import { useMemo, useRef, useState } from 'react';
import { useViewerWidth } from './useViewerWidth';

interface TreeNode {
  id: number;
  name: string;
  length: number;
  children: TreeNode[];
}

interface LayoutNode {
  node: TreeNode;
  x: number;
  y: number;
  parent?: LayoutNode;
  isLeaf: boolean;
}

function parseNewick(raw: string): TreeNode | null {
  const s = raw.trim().replace(/\s+/g, '');
  if (!s) return null;
  let pos = 0;
  let nextId = 1;

  const parseNode = (): TreeNode => {
    const node: TreeNode = { id: nextId++, name: '', length: 0, children: [] };
    if (s[pos] === '(') {
      pos += 1;
      while (pos < s.length) {
        node.children.push(parseNode());
        if (s[pos] === ',') {
          pos += 1;
        } else if (s[pos] === ')') {
          pos += 1;
          break;
        } else {
          break;
        }
      }
    }
    // Read label
    let label = '';
    while (pos < s.length && ![',', ')', ':', ';'].includes(s[pos])) {
      label += s[pos++];
    }
    node.name = label.replace(/^['"]|['"]$/g, '');
    // Read branch length
    if (s[pos] === ':') {
      pos += 1;
      let lenStr = '';
      while (pos < s.length && ![',', ')', ';'].includes(s[pos])) {
        lenStr += s[pos++];
      }
      const parsed = Number(lenStr);
      node.length = Number.isFinite(parsed) && parsed >= 0 ? parsed : 0;
    }
    return node;
  };

  try {
    const root = parseNode();
    return root;
  } catch {
    return null;
  }
}

// Reserve space for the monospaced 11.5px tip labels and their 8px offset.
// Shrink branches first so the names stay legible in a narrow chat column.
function tipLabelWidth(leaves: TreeNode[]) {
  const characters = leaves.reduce((longest, leaf) => Math.max(longest, leaf.name.length), 0);
  return Math.ceil(characters * 7.5) + 12;
}

function buildRectangularLayout(root: TreeNode, useBranchLengths: boolean, viewportWidth: number) {
  const leaves: TreeNode[] = [];
  const collectLeaves = (n: TreeNode) => {
    if (!n.children.length) leaves.push(n);
    else n.children.forEach(collectLeaves);
  };
  collectLeaves(root);

  const ROW_H = 24;
  const PAD_X = viewportWidth < 480 ? 12 : 24;
  const PAD_Y = 20;
  const LABEL_W = tipLabelWidth(leaves);
  const TREE_W = Math.max(100, viewportWidth - PAD_X * 2 - LABEL_W);

  let maxDepth = 0;
  const computeDepth = (n: TreeNode, d: number) => {
    const cur = d + (useBranchLengths ? (n.length || 0.01) : 1);
    if (!n.children.length) {
      if (cur > maxDepth) maxDepth = cur;
    } else {
      n.children.forEach(c => computeDepth(c, cur));
    }
  };
  computeDepth(root, 0);
  if (maxDepth <= 0) maxDepth = 1;

  const nodes: LayoutNode[] = [];
  let leafIdx = 0;

  const place = (n: TreeNode, depthAcc: number, parent?: LayoutNode): LayoutNode => {
    const isLeaf = n.children.length === 0;
    const step = parent ? (useBranchLengths ? (n.length || 0.01) : 1) : 0;
    const curDepth = depthAcc + step;
    const x = isLeaf && !useBranchLengths ? PAD_X + TREE_W : PAD_X + (curDepth / maxDepth) * TREE_W;
    const current: LayoutNode = { node: n, x, y: 0, parent, isLeaf };
    if (isLeaf) {
      current.y = PAD_Y + leafIdx * ROW_H;
      leafIdx += 1;
    } else {
      const placedChildren = n.children.map(c => place(c, curDepth, current));
      current.y = (placedChildren[0].y + placedChildren[placedChildren.length - 1].y) / 2;
    }
    nodes.push(current);
    return current;
  };
  place(root, 0);

  const height = Math.max(180, PAD_Y * 2 + Math.max(1, leaves.length - 1) * ROW_H);
  const width = PAD_X * 2 + TREE_W + LABEL_W;
  return { nodes, width, height, leafCount: leaves.length, maxDepth };
}

function formatRadialLabel(name: string) {
  if (name.length <= 24) return name;
  return `${name.slice(0, 8)}…${name.slice(-14)}`;
}

function buildRadialLayout(root: TreeNode, viewportWidth: number) {
  const leaves: TreeNode[] = [];
  const collect = (n: TreeNode) => {
    if (!n.children.length) leaves.push(n);
    else n.children.forEach(collect);
  };
  collect(root);

  const longestLabel = leaves.reduce((m, l) => Math.max(m, formatRadialLabel(l.name).length), 0);
  const labelSpace = Math.min(185, Math.max(72, Math.ceil(longestLabel * 7.2) + 16));
  const canvasSide = Math.min(Math.max(360, viewportWidth - 24), 520);
  const RADIUS = Math.max(64, Math.floor(canvasSide / 2) - labelSpace);
  const CY = RADIUS + labelSpace;
  const CX = Math.max(Math.floor(viewportWidth / 2), CY);
  let maxDepth = 0;
  const depthScan = (n: TreeNode, d: number) => {
    const cur = d + (n.length || 0.01);
    if (!n.children.length) maxDepth = Math.max(maxDepth, cur);
    else n.children.forEach(c => depthScan(c, cur));
  };
  depthScan(root, 0);
  if (maxDepth <= 0) maxDepth = 1;

  const nodes: Array<LayoutNode & { angle: number }> = [];
  let leafIdx = 0;
  const place = (n: TreeNode, dAcc: number, parent?: LayoutNode & { angle: number }): LayoutNode & { angle: number } => {
    const isLeaf = n.children.length === 0;
    const curD = parent ? dAcc + (n.length || 0.01) : 0;
    const r = (curD / maxDepth) * RADIUS;
    let angle = 0;
    const cur: LayoutNode & { angle: number } = { node: n, x: CX, y: CY, parent, isLeaf, angle: 0 };
    if (isLeaf) {
      angle = (leafIdx / Math.max(1, leaves.length)) * Math.PI * 2;
      leafIdx += 1;
    } else {
      const ch = n.children.map(c => place(c, curD, cur));
      angle = ch.reduce((s, item) => s + item.angle, 0) / ch.length;
    }
    cur.angle = angle;
    cur.x = CX + r * Math.cos(angle);
    cur.y = CY + r * Math.sin(angle);
    nodes.push(cur);
    return cur;
  };
  place(root, 0);
  return { nodes, width: CX * 2, height: CY * 2, leafCount: leaves.length };
}

export function PhyloTreeViewer({ newick, title }: { newick: string; title?: string }) {
  const root = useMemo(() => parseNewick(newick), [newick]);
  const [layoutMode, setLayoutMode] = useState<'phylogram' | 'cladogram' | 'radial'>('phylogram');
  const [query, setQuery] = useState('');
  const [zoom, setZoom] = useState(1);
  const [hovered, setHovered] = useState<TreeNode | null>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const [canvasRef, width] = useViewerWidth();

  const rectLayout = useMemo(
    () => (root && layoutMode !== 'radial' ? buildRectangularLayout(root, layoutMode === 'phylogram', width || 748) : null),
    [root, layoutMode, width],
  );
  const radialLayout = useMemo(
    () => (root && layoutMode === 'radial' ? buildRadialLayout(root, width || 620) : null),
    [root, layoutMode, width],
  );

  if (!root) return <div className="workspace-error">Could not parse Newick phylogenetic tree.</div>;

  const q = query.trim().toLowerCase();

  const downloadSvg = () => {
    if (!svgRef.current) return;
    const xml = new XMLSerializer().serializeToString(svgRef.current);
    const blob = new Blob([xml], { type: 'image/svg+xml' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${(title || 'phylogenetic_tree').replace(/[^a-z0-9._-]+/gi, '_')}.svg`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <section className="viz-card phylo-viewer-card" aria-label={title || 'Phylogenetic tree'}>
      <div className="viz-toolbar">
        <div className="viz-segmented" role="tablist">
          <button type="button" className={layoutMode === 'phylogram' ? 'is-active' : ''} onClick={() => setLayoutMode('phylogram')}>Phylogram</button>
          <button type="button" className={layoutMode === 'cladogram' ? 'is-active' : ''} onClick={() => setLayoutMode('cladogram')}>Cladogram</button>
          <button type="button" className={layoutMode === 'radial' ? 'is-active' : ''} onClick={() => setLayoutMode('radial')}>Radial</button>
        </div>
        <input
          className="viz-search-input"
          value={query}
          onChange={e => setQuery(e.target.value)}
          placeholder="Highlight isolate / tip…"
          aria-label="Highlight tree tip"
        />
        <div className="viz-zoom-controls">
          <button type="button" onClick={() => setZoom(z => Math.max(0.6, +(z - 0.2).toFixed(1)))} aria-label="Zoom out">−</button>
          <span>{Math.round(zoom * 100)}%</span>
          <button type="button" onClick={() => setZoom(z => Math.min(2.4, +(z + 0.2).toFixed(1)))} aria-label="Zoom in">+</button>
          <button type="button" onClick={() => setZoom(1)}>Reset</button>
        </div>
        <button type="button" className="viz-link-btn" onClick={downloadSvg}>Export SVG</button>
      </div>

      <div className={`viz-hover-readout ${hovered ? '' : 'is-placeholder'}`} aria-live="polite">
        {hovered ? (
          <>
            <strong>{hovered.name || 'Internal node'}</strong> · branch length: <code>{hovered.length.toFixed(5)}</code>
          </>
        ) : (
          <span>Hover any tip or internal node to inspect branch length.</span>
        )}
      </div>

      <div className="phylo-canvas-scroll" ref={canvasRef}>
        {rectLayout && (
          <svg
            ref={svgRef}
            className="phylo-svg"
            viewBox={`0 0 ${rectLayout.width} ${rectLayout.height}`}
            style={{ width: `${Math.round(rectLayout.width * zoom)}px`, height: `${Math.round(rectLayout.height * zoom)}px` }}
            role="img"
            aria-label={`Phylogenetic tree with ${rectLayout.leafCount} leaves`}
          >
            {rectLayout.nodes.map(n =>
              n.parent ? (
                <path
                  key={`e-${n.node.id}`}
                  d={`M ${n.parent.x} ${n.parent.y} L ${n.parent.x} ${n.y} L ${n.x} ${n.y}`}
                  className="phylo-branch"
                />
              ) : null,
            )}
            {rectLayout.nodes.map(n => {
              const matched = Boolean(q && n.node.name.toLowerCase().includes(q));
              return (
                <g
                  key={`n-${n.node.id}`}
                  className={`phylo-node ${n.isLeaf ? 'is-leaf' : 'is-internal'} ${matched ? 'is-match' : ''}`}
                  onMouseEnter={() => setHovered(n.node)}
                  onMouseLeave={() => setHovered(null)}
                >
                  <circle cx={n.x} cy={n.y} r={matched ? 5 : n.isLeaf ? 3.5 : 2.5} />
                  {n.isLeaf ? (
                    <text x={n.x + 8} y={n.y + 4} className="phylo-tip-label">
                      {n.node.name}
                    </text>
                  ) : n.node.name ? (
                    <text x={n.x - 4} y={n.y - 5} textAnchor="end" className="phylo-support-label">
                      {n.node.name}
                    </text>
                  ) : null}
                </g>
              );
            })}
          </svg>
        )}

        {radialLayout && (
          <svg
            ref={svgRef}
            className="phylo-svg"
            viewBox={`0 0 ${radialLayout.width} ${radialLayout.height}`}
            style={{ width: `${Math.round(radialLayout.width * zoom)}px`, height: `${Math.round(radialLayout.height * zoom)}px` }}
            role="img"
            aria-label={`Radial phylogenetic tree with ${radialLayout.leafCount} leaves`}
          >
            {radialLayout.nodes.map(n =>
              n.parent ? (
                <line key={`re-${n.node.id}`} x1={n.parent.x} y1={n.parent.y} x2={n.x} y2={n.y} className="phylo-branch" />
              ) : null,
            )}
            {radialLayout.nodes.map(n => {
              const matched = Boolean(q && n.node.name.toLowerCase().includes(q));
              const deg = (n.angle * 180) / Math.PI;
              const flip = deg > 90 && deg < 270;
              return (
                <g
                  key={`rn-${n.node.id}`}
                  className={`phylo-node ${n.isLeaf ? 'is-leaf' : 'is-internal'} ${matched ? 'is-match' : ''}`}
                  onMouseEnter={() => setHovered(n.node)}
                  onMouseLeave={() => setHovered(null)}
                >
                  <circle cx={n.x} cy={n.y} r={matched ? 5 : n.isLeaf ? 3.2 : 2.2} />
                  {n.isLeaf && (
                    <text
                      x={n.x}
                      y={n.y}
                      dx={flip ? -8 : 8}
                      dy="3.5"
                      textAnchor={flip ? 'end' : 'start'}
                      transform={`rotate(${flip ? deg + 180 : deg}, ${n.x}, ${n.y})`}
                      className="phylo-tip-label"
                    >
                      <title>{n.node.name}</title>
                      {formatRadialLabel(n.node.name)}
                    </text>
                  )}
                </g>
              );
            })}
          </svg>
        )}
      </div>
    </section>
  );
}
