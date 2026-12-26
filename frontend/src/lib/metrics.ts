import type { MetricId, Metrics, Take } from './api'

const seconds = (value: number | null) => (value === null ? '—' : `${value.toFixed(1)} s`)

/** Rows of the before and after table. `ids` are the problems a row covers. */
export const ROWS: { label: string; ids: MetricId[]; show: (m: Metrics) => string }[] = [
  { label: 'Longest pause', ids: ['pause'], show: (m) => seconds(m.longest_pause_s) },
  {
    label: 'Filler words',
    ids: ['fillers'],
    show: (m) => (m.words_per_min === null ? '—' : String(m.fillers.length)),
  },
  { label: 'Time to your point', ids: ['point'], show: (m) => seconds(m.seconds_to_point) },
  {
    label: 'Words per minute',
    ids: ['fast', 'slow'],
    show: (m) => (m.words_per_min === null ? '—' : String(Math.round(m.words_per_min))),
  },
  {
    label: 'Voice fades',
    ids: ['loudness'],
    show: (m) => (m.loudness_drop_at_s === null ? 'No' : `From ${seconds(m.loudness_drop_at_s)}`),
  },
]

/** These happen at one moment. The others describe the whole take. */
export const HAS_MOMENT: MetricId[] = ['pause', 'fillers', 'loudness']

export type Verdict = 'fixed' | 'closer' | 'same' | 'unknown'

/** Lower is better for every number here. Null when there is nothing to compare. */
function badness(metric: MetricId, m: Metrics): number | null {
  switch (metric) {
    case 'pause':
      return m.longest_pause_s
    case 'fillers':
      return m.words_per_min === null ? null : m.fillers.length
    case 'point':
      return m.seconds_to_point
    case 'fast':
      return m.words_per_min
    case 'slow':
      return m.words_per_min === null ? null : -m.words_per_min
    case 'loudness':
      return m.loudness_drop_at_s === null ? 0 : 1
  }
}

/** Did the one thing we asked for get better? Fixing it but breaking something else is only "closer", so he never says "keep it" about a take with a problem. */
export function judge(metric: MetricId, before: Take, after: Take): Verdict {
  const was = badness(metric, before.metrics)
  const is = badness(metric, after.metrics)
  if (was === null || is === null) return 'unknown'
  if (!after.problems.includes(metric)) return after.problems.length ? 'closer' : 'fixed'
  return is < was ? 'closer' : 'same'
}
