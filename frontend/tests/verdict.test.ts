import assert from 'node:assert/strict'
import { test } from 'node:test'
import { orderToCheck } from '../src/lib/flow.ts'
import { judge } from '../src/lib/metrics.ts'

const take = (pause: number, problems: string[]) =>
  ({
    id: 't',
    audio_url: '',
    problems,
    metrics: { longest_pause_s: pause, fillers: [], words_per_min: 150, seconds_to_point: 1, loudness_drop_at_s: null },
  }) as never

test('a take after a clean one is judged fresh, not waved through', () => {
  assert.equal(orderToCheck({ take: take(0.5, []), reply: { fix: null, audio_url: null } } as never), null)
})

test('a take after a cut is checked against that order', () => {
  const first = { take: take(2.4, ['pause']), reply: { fix: { metric: 'pause' }, audio_url: null } } as never
  assert.equal(orderToCheck(first), first)
})

test('fixing the pause with nothing else wrong is a take', () => {
  assert.equal(judge('pause', take(2.4, ['pause']), take(0.4, [])), 'fixed')
})

test('fixing the pause but fading out is only closer', () => {
  assert.equal(judge('pause', take(2.4, ['pause']), take(0.4, ['loudness'])), 'closer')
})

test('the same pause again is not better', () => {
  assert.equal(judge('pause', take(2.4, ['pause']), take(2.4, ['pause'])), 'same')
})
