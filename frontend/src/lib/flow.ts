import type { Dump, FixReply, Hook, Take } from './api'

/** A take together with its feedback. */
export interface Reviewed {
  take: Take
  reply: FixReply
}

/**
 * Where the user is, with exactly the data that screen needs. A screen can't be
 * shown without its data, so there are no "what if it's missing" checks.
 */
export type Flow =
  | { step: 'dump' }
  | { step: 'hooks'; dump: Dump }
  | { step: 'record'; dump: Dump; hook: Hook; previous: Reviewed | null }
  | { step: 'fix'; dump: Dump; hook: Hook; first: Reviewed }
  | { step: 'compare'; dump: Dump; hook: Hook; first: Reviewed; second: Take }

export const STEPS = [
  { id: 'dump', label: 'Dump' },
  { id: 'hooks', label: 'Hooks' },
  { id: 'record', label: 'Record' },
  { id: 'fix', label: 'One fix' },
  { id: 'compare', label: 'Retake' },
] as const

export function currentStep(flow: Flow): Flow['step'] {
  return flow.step === 'record' && flow.previous ? 'compare' : flow.step
}
