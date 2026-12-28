import { useEffect, useRef, useState } from 'react';

interface Props {
  src?: string;
  spec?: Record<string, unknown> | null;
  title?: string;
  height?: number;
}

declare global {
  interface Window {
    Plotly?: {
      newPlot: (el: HTMLElement, data: unknown[], layout: Record<string, unknown>, config: Record<string, unknown>) => Promise<unknown>;
      purge?: (el: HTMLElement) => void;
    };
  }
}

let plotlyLoader: Promise<NonNullable<Window['Plotly']>> | null = null;

function loadPlotly(): Promise<NonNullable<Window['Plotly']>> {
  if (window.Plotly) return Promise.resolve(window.Plotly);
  if (!plotlyLoader) {
    plotlyLoader = new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.src = 'https://cdn.jsdelivr.net/npm/plotly.js-dist-min@2.35.2/plotly.min.js';
      script.async = true;
      script.onload = () => {
        if (window.Plotly) resolve(window.Plotly);
        else reject(new Error('Plotly loaded without global window.Plotly.'));
      };
      script.onerror = () => {
        plotlyLoader = null;
        reject(new Error('Could not load Plotly from CDN.'));
      };
      document.head.appendChild(script);
    });
  }
  return plotlyLoader;
}

export function PlotlyViewer({ src, spec: initialSpec, title, height = 380 }: Props) {
  const hostRef = useRef<HTMLDivElement>(null);
  const [spec, setSpec] = useState<Record<string, unknown> | null>(initialSpec || null);
  const [status, setStatus] = useState<string>(initialSpec ? '' : 'Loading interactive chart…');
  const [error, setError] = useState('');

  useEffect(() => {
    if (initialSpec) { setSpec(initialSpec); setStatus(''); return; }
    if (!src) return;
    let alive = true;
    setStatus('Loading chart data…');
    setError('');
    fetch(src)
      .then(async res => {
        if (!res.ok) throw new Error(`Chart data request failed (${res.status}).`);
        return res.json();
      })
      .then(data => {
        if (!alive) return;
        if (!data || typeof data !== 'object' || !Array.isArray((data as Record<string, unknown>).data)) {
          throw new Error('Invalid Plotly JSON (expected top-level "data" array).');
        }
        setSpec(data as Record<string, unknown>);
        setStatus('');
      })
      .catch(caught => {
        if (alive) {
          setError(caught instanceof Error ? caught.message : 'Failed to load chart.');
          setStatus('');
        }
      });
    return () => { alive = false; };
  }, [src, initialSpec]);

  useEffect(() => {
    if (!spec || !hostRef.current) return;
    let disposed = false;
    const el = hostRef.current;

    const renderChart = async () => {
      try {
        const Plotly = await loadPlotly();
        if (disposed || !el) return;
        const dark = document.documentElement.getAttribute('data-theme') === 'dark';
        const baseLayout = (spec.layout && typeof spec.layout === 'object' ? spec.layout : {}) as Record<string, unknown>;
        const gridColor = dark ? 'rgba(143, 166, 172, 0.18)' : 'rgba(98, 122, 129, 0.16)';
        const inkColor = dark ? '#e8f2f3' : '#13292f';
        const mergedLayout: Record<string, unknown> = {
          autosize: true,
          height,
          margin: { l: 56, r: 24, t: 44, b: 48 },
          ...baseLayout,
          paper_bgcolor: 'transparent',
          plot_bgcolor: 'transparent',
          font: {
            ...(baseLayout.font as Record<string, unknown> | undefined),
            color: inkColor,
            family: 'Inter, system-ui, sans-serif',
            size: 12,
          },
          xaxis: {
            ...(baseLayout.xaxis as Record<string, unknown> | undefined),
            gridcolor: gridColor,
            zerolinecolor: gridColor,
          },
          yaxis: {
            ...(baseLayout.yaxis as Record<string, unknown> | undefined),
            gridcolor: gridColor,
            zerolinecolor: gridColor,
          },
        };
        await Plotly.newPlot(el, spec.data as unknown[], mergedLayout, {
          responsive: true,
          displaylogo: false,
          modeBarButtonsToRemove: ['lasso2d', 'select2d'],
        });
        setError('');
      } catch (caught) {
        if (!disposed) setError(caught instanceof Error ? caught.message : 'Could not render interactive chart.');
      }
    };

    void renderChart();

    const observer = new MutationObserver(() => { void renderChart(); });
    observer.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });

    return () => {
      disposed = true;
      observer.disconnect();
      window.Plotly?.purge?.(el);
    };
  }, [spec, height]);

  return (
    <section className="viz-card plotly-viewer-card" aria-label={title || 'Interactive chart'}>
      {title && (
        <header className="viz-card-header">
          <div>
            <span className="viz-eyebrow">INTERACTIVE CHART</span>
            <strong>{title}</strong>
          </div>
          {src && (
            <a className="viz-link-btn" href={`${src}${src.includes('?') ? '&' : '?'}download=1`} download>
              Download JSON
            </a>
          )}
        </header>
      )}
      {status && <div className="viz-status">{status}</div>}
      {error && <div className="workspace-error">{error}</div>}
      <div ref={hostRef} className="plotly-host" style={{ minHeight: `${height}px` }} />
    </section>
  );
}
