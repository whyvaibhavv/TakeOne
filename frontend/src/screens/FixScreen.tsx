import { useRef } from 'react'
import type { DirectorLines, Mode } from '../lib/api'
import type { Reviewed } from '../lib/flow'
import { HAS_MOMENT, ROWS } from '../lib/metrics'
import { Director } from '../components/Director'
import { OwnVoice } from '../components/OwnVoice'
import { Screen } from '../components/Screen'

interface Props {
  mode: Mode
  lines: DirectorLines
  voiceClip: string | null
  first: Reviewed
  onRetake: () => void
  onRestart: () => void
}

/** One order and one way forward. The evidence is there for anyone who asks. */
export function FixScreen({ mode, lines, voiceClip, first, onRetake, onRestart }: Props) {
  const player = useRef<HTMLAudioElement>(null)
  const { take, reply } = first
  const { fix } = reply

  if (!fix) {
    const checked = take.metrics.words_per_min === null ? 'your pauses and loudness' : 'your pauses, pace and energy'
    return (
      <Screen title="Okay. Print it.">
        <Director mood="pleased" line={lines.clean} />
        <div className="actions">
          <button className="primary" onClick={onRestart}>
            Start a new idea
          </button>
          <button onClick={onRetake}>Record it again</button>
        </div>
        <details>
          <summary>Hear your take</summary>
          <p>The director checked {checked}.</p>
          <audio controls src={take.audio_url} aria-label="Your take" />
        </details>
      </Screen>
    )
  }

  const row = ROWS.find(({ ids }) => ids.includes(fix.metric))!
  const hasMoment = HAS_MOMENT.includes(fix.metric)

  function playMoment(at: number) {
    if (!player.current) return
    player.current.currentTime = Math.max(0, at - 1) // a second of lead-in
    void player.current.play()
  }

  return (
    <Screen title="Cut!">
      <Director key={take.id} mood="strict" line={lines[fix.metric]} />
      <div className="actions">
        <button className="primary" onClick={onRetake}>
          Go again
        </button>
      </div>
      <details>
        <summary>Show me how</summary>
        {reply.audio_url && (
          <figure>
            <figcaption>Your line, done right (AI voice)</figcaption>
            <audio controls src={reply.audio_url} aria-label="Example performance" />
          </figure>
        )}
        {mode === 'sarvam' && <OwnVoice key={take.id} takeId={take.id} voiceClip={voiceClip} />}
      </details>
      <details>
        <summary>Where did I slip?</summary>
        <p className="fact">
          {row.label}: <strong>{row.show(take.metrics)}</strong>
          {hasMoment && <>, at {fix.at_s.toFixed(1)} s</>}
        </p>
        <figure>
          <figcaption>Your take</figcaption>
          <audio ref={player} controls src={take.audio_url} aria-label="Your take" />
          {hasMoment && <button onClick={() => playMoment(fix.at_s)}>Hear the moment</button>}
        </figure>
      </details>
    </Screen>
  )
}
