import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import type { EChartsOption } from 'echarts';
import { CHART_FONT_FAMILY, CHART_INK, DIFFICULTY_CHART_COLORS, baseTooltip } from '@/lib/echarts';
import { DIFFICULTY_ORDER } from '@/utils/constants';
import { formatDifficulty } from '@/utils/formatters';
import type { RouteDistribution } from '@/types';

export function useDistributionChart(distribution: RouteDistribution | null) {
  const { t } = useTranslation();

  const data = useMemo(
    () =>
      DIFFICULTY_ORDER.map((difficulty) => ({
        name: formatDifficulty(difficulty, t),
        value: distribution?.[difficulty] ?? 0,
        itemStyle: { color: DIFFICULTY_CHART_COLORS[difficulty] },
      })),
    [distribution, t]
  );

  const total = data.reduce((sum, d) => sum + d.value, 0);

  const option = useMemo<EChartsOption>(
    () => ({
      textStyle: { fontFamily: CHART_FONT_FAMILY },
      tooltip: {
        ...baseTooltip(),
        trigger: 'item',
        formatter: (params) => {
          const p = Array.isArray(params) ? params[0] : params;
          const value = typeof p?.value === 'number' ? p.value : 0;
          const percent = typeof p?.percent === 'number' ? p.percent : 0;
          const label = typeof p?.name === 'string' ? p.name : '';
          const unit = t('stats.distribution.tooltipUnit', { count: value });
          return (
            `<div style="font-weight:600;color:${CHART_INK.primary}">${value} ${unit} (${percent}%)</div>` +
            `<div style="color:${CHART_INK.secondary};margin-top:2px">${label}</div>`
          );
        },
      },
      legend: {
        orient: 'vertical',
        right: 4,
        top: 'middle',
        // Pixel theme: a square swatch reads as flat/blocky; a circle would be the one rounded shape left on the page.
        icon: 'rect',
        itemWidth: 10,
        itemHeight: 10,
        itemGap: 14,
        textStyle: { color: CHART_INK.secondary, fontFamily: CHART_FONT_FAMILY, fontSize: 13 },
      },
      series: [
        {
          type: 'pie',
          radius: ['55%', '75%'],
          center: ['34%', '50%'],
          avoidLabelOverlap: true,
          // Pixel theme: a thicker, dark segment border reads as a hard pixel outline instead of a soft anti-aliased gap.
          itemStyle: { borderColor: CHART_INK.primary, borderWidth: 3 },
          label: {
            show: true,
            position: 'outside',
            color: CHART_INK.secondary,
            fontFamily: CHART_FONT_FAMILY,
            fontSize: 12,
            formatter: '{b}\n{c} ({d}%)',
          },
          labelLine: { length: 8, length2: 8, lineStyle: { color: CHART_INK.axisLine } },
          data,
        },
      ],
    }),
    [data, t]
  );

  const ariaLabel = t('stats.distribution.ariaLabel', {
    summary: data.map((d) => `${d.name} ${d.value}`).join(', '),
  });

  return { option, total, ariaLabel };
}
