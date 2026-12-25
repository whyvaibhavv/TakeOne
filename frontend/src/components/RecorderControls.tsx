import type { RecorderState } from '../hooks/useRecorder'

interface Props {
  state: RecorderState
  maxSeconds: number
  startLabel: string
  busyLabel: string | null
  onStart: () => void
  onStop: () => void
}

export function RecorderControls({ state, maxSeconds, startLabel, busyLabel, onStart, onStop }: Props) {
  if (state.status === 'recording') {
    return (
      <div className="recorder">
        <button className="primary" onClick={onStop}>
          Stop
        </button>
        <span className="timer">
          {Math.floor(state.seconds)} / {maxSeconds} s
        </span>
        <span className="level" aria-hidden="true">
          <span style={{ transform: `scaleX(${Math.min(1, state.level * 1.5)})` }} />
        </span>
      </div>
    )
  }

  const waiting =
    busyLabel ??
    { idle: null, asking: 'Waiting for your mic…', countdown: 'Get ready…', saving: 'Saving…' }[state.status]
  return (
    <div className="recorder">
      <button className="primary" onClick={onStart} disabled={waiting !== null}>
        {waiting ?? startLabel}
      </button>
    </div>
  )
}
