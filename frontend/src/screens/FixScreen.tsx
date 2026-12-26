import { useRef } from 'react'
import type { Mode } from '../lib/api'
import type { Reviewed } from '../lib/flow'
import { HAS_MOMENT, ROWS } from '../lib/metrics'
import { OwnVoice } from '../components/OwnVoice'
import { Screen } from '../components/Screen'

interface Props {
  mode: Mode
  voiceClip: string | null
  first: Reviewed
  onRetake: () => void
  onRestart: () => void
}

export function FixScreen({ mode, voiceClip, first, onRetake, onRestart }: Props) {
  const player = useRef<HTMLAudioElement>(null)
  const { take, reply } = first
  const { fix } = reply

  if (!fix) {
    const checked = take.metrics.words_per_min === null ? 'pauses and loudness' : 'pauses, pace and energy'
    return (
      <Screen title="Nothing big to fix.">
        <p className="lead">We checked your {checked}, and nothing stood out.</p>
        <audio controls src={take.audio_url} aria-label="Your take" />
        <div className="actions">
          <button className="primary" onClick={onRestart}>
            Start a new idea
          </button>
          <button onClick={onRetake}>Record it again</button>
        </div>
      </Screen>
    )
  }

  const row = ROWS.find(({ ids }) => ids.includes(fix.metric))!

  function playMoment(at: number) {
    if (!player.current) return
    player.current.currentTime = Math.max(0, at - 1) // a second of lead-in
    void player.current.play()
  }

  return (
    <Screen title="Fix one thing.">
      <p className="advice">{fix.problem}</p>
      <p className="fact">
        {row.label}: <strong>{row.show(take.metrics)}</strong>
        {HAS_MOMENT.includes(fix.metric) && <>, at {fix.at_s.toFixed(1)} s</>}
      </p>
      <div className="players">
        <figure>
          <figcaption>Your take</figcaption>
          <audio ref={player} controls src={take.audio_url} aria-label="Your take" />
          {HAS_MOMENT.includes(fix.metric) && <button onClick={() => playMoment(fix.at_s)}>Hear the moment</button>}
        </figure>
        {reply.audio_url && (
          <figure>
            <figcaption>Try it like this (AI voice)</figcaption>
            <audio controls src={reply.audio_url} aria-label="Example performance" />
          </figure>
        )}
      </div>
      {mode === 'sarvam' && <OwnVoice key={take.id} takeId={take.id} voiceClip={voiceClip} />}
      <div className="actions">
        <button className="primary" onClick={onRetake}>
          Retake it
        </button>
      </div>
    </Screen>
  )
}
