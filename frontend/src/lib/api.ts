/** The backend's data shapes and one function per route. */

export type Mode = 'sample' | 'sarvam'
export type Style = 'tired' | 'hype' | 'skeptic'
export type MetricId = 'pause' | 'fillers' | 'loudness' | 'point' | 'fast' | 'slow'

export type Cue = MetricId | 'clean' | 'fixed' | 'closer' | 'same' | 'unknown'

export interface DirectorLine {
  say: string
  english: string
  audio_url: string | null // null until the line has been voiced
}

export type DirectorLines = Record<Cue, DirectorLine>

export interface Hook {
  style: Style
  text: string
  point: string
}

export interface Dump {
  transcript: string
  hooks: Hook[]
  voice_clip: string | null // null when the voice note can't be used for a clone
}

export interface Metrics {
  duration_s: number
  words_per_min: number | null
  longest_pause_s: number
  longest_pause_at_s: number
  fillers: [word: string, second: number][]
  seconds_to_point: number | null
  loudness_drop_at_s: number | null
}

export interface Take {
  id: string
  metrics: Metrics
  problems: MetricId[]
  audio_url: string
}

export interface Fix {
  metric: MetricId
  problem: string
  at_s: number
  say_it_like: string
}

export interface FixReply {
  fix: Fix | null
  audio_url: string | null
}

export interface Report {
  passed: number
  total: number
  lines: {
    language: string
    text: string
    clips: { name: string; style: Style; words_per_min: number; longest_pause_s: number }[]
    checks: { tired_slowest: boolean; hype_fastest: boolean }
  }[]
}

/** The mode this page is showing. Sent along, so the server never mixes the two. */
let pageMode: Mode | null = null

async function request(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers)
  if (pageMode) headers.set('X-Mode', pageMode)
  const response = await fetch(path, { ...init, headers }).catch(() => {
    throw new Error("Can't reach the backend. Is it running?")
  })
  if (response.ok) return response
  const body = await response.json().catch(() => null)
  throw new Error(typeof body?.detail === 'string' ? body.detail : 'Something went wrong. Try again.')
}

function form(fields: Record<string, string | Blob>): RequestInit {
  const body = new FormData()
  for (const [name, value] of Object.entries(fields)) body.append(name, value)
  return { method: 'POST', body }
}

export async function getMode(): Promise<Mode> {
  const { mode } = await (await request('/api/health')).json()
  pageMode = mode
  return mode
}

export async function sendDump(audio: Blob): Promise<Dump> {
  return (await request('/api/dumps', form({ audio }))).json()
}

function json(body: object): RequestInit {
  return { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }
}

export async function performHook(text: string, style: Style): Promise<string> {
  return (await (await request('/api/performances', json({ text, style }))).json()).audio_url
}

/** Only call this after the speaker has agreed to it. */
export async function performInOwnVoice(takeId: string, voiceClip: string): Promise<string> {
  const init = json({ voice_clip: voiceClip, consent: true })
  return (await (await request(`/api/takes/${takeId}/own-voice`, init)).json()).audio_url
}

export async function sendTake(audio: Blob, hook: Hook): Promise<Take> {
  const { text: script, style, point } = hook
  return (await request('/api/takes', form({ audio, script, style, point }))).json()
}

export async function getFix(takeId: string): Promise<FixReply> {
  return (await request(`/api/takes/${takeId}/fix`)).json()
}

export async function getSampleTake(name: 'take_1' | 'take_2'): Promise<Blob> {
  return (await request(sampleUrl(name))).blob()
}

export function sampleUrl(name: string): string {
  return `/api/samples/${name}`
}

export async function getDirector(): Promise<DirectorLines> {
  return (await request('/api/director')).json()
}

export async function getReport(): Promise<Report> {
  return (await request('/api/report')).json()
}
