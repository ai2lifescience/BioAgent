import { useEffect, useState } from 'react';
import { useViewerWidth } from './useViewerWidth';

interface Props {
  spec: Record<string, unknown>;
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

export function PlotlyViewer({ spec, height = 380 }: Props) {
  const [hostRef, width] = useViewerWidth();
  const [error, setError] = useState('');

  useEffect(() => {
    if (!width || !hostRef.current) return;
    let disposed = false;
    const el = hostRef.current;

    const renderChart = async () => {
      try {
        const Plotly = await loadPlotly();
        if (disposed) return;
        const dark = document.documentElement.getAttribute('data-theme') === 'dark';
        const baseLayout = (spec.layout && typeof spec.layout === 'object' ? spec.layout : {}) as Record<string, unknown>;
        const gridColor = dark ? 'rgba(143, 166, 172, 0.18)' : 'rgba(98, 122, 129, 0.16)';
        const inkColor = dark ? '#e8f2f3' : '#13292f';
        const mergedLayout: Record<string, unknown> = {
          margin: { l: 56, r: 24, t: 44, b: 48 },
          ...baseLayout,
          autosize: true,
          height,
          width,
          // A right-hand legend can leave almost no plotting area in chat.
          ...(width < 460 && {
            margin: { l: 54, r: 14, t: 48, b: 56 },
            legend: {
              ...(baseLayout.legend as Record<string, unknown> | undefined),
              orientation: 'h', x: 0.5, xanchor: 'center', y: -0.25, yanchor: 'top',
            },
          }),
          paper_bgcolor: 'transparent',
          plot_bgcolor: 'transparent',
          font: {
            ...(baseLayout.font as Record<string, unknown> | undefined),
            color: inkColor,
            family: 'Inter, system-ui, sans-serif',
            size: width < 360 ? 10 : 12,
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
  }, [spec, height, hostRef, width]);

  return (
    <section className="viz-card plotly-viewer-card" aria-label="Interactive chart">
      {error && <div className="workspace-error" role="status">{error}</div>}
      <div ref={hostRef} className="plotly-host" style={{ minHeight: error ? 0 : height }} />
    </section>
  );
}
