import { useLayoutEffect, useRef, useState } from 'react';

// The same viewer can be in a chat column, a dialog, or a full-screen panel.
// Sidebar changes can resize it without a window resize event.
export function useViewerWidth() {
  const ref = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(0);
  useLayoutEffect(() => {
    const host = ref.current;
    if (!host) return;
    const measure = () => {
      if (host.clientWidth) setWidth(host.clientWidth);
    };
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(host);
    return () => observer.disconnect();
  }, []);
  return [ref, width] as const;
}
