import { useEffect, useRef } from 'react';
import type { EChartsOption } from 'echarts';
import { echarts } from '../lib/echarts';

/**
 * Initializes an ECharts instance on a container div, keeps it sized to its
 * parent via ResizeObserver, and disposes it on unmount. Callers should
 * memoize `option` (e.g. useMemo) — a new object identity triggers setOption.
 */
export function useECharts(option: EChartsOption) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<echarts.ECharts | null>(null);

  useEffect(() => {
    if (!containerRef.current) return;

    const chart = echarts.init(containerRef.current);
    chartRef.current = chart;

    const resizeObserver = new ResizeObserver(() => chart.resize());
    resizeObserver.observe(containerRef.current);

    return () => {
      resizeObserver.disconnect();
      chart.dispose();
      chartRef.current = null;
    };
  }, []);

  useEffect(() => {
    chartRef.current?.setOption(option, { notMerge: true });
  }, [option]);

  return containerRef;
}
