import { useCallback } from 'react'
import { getSampleTake, sendTake, type Hook, type Mode, type Take } from '../lib/api'
import type { Reviewed } from '../lib/flow'
import { useAction } from '../hooks/useAction'
import { useRecorder } from '../hooks/useRecorder'
import { DirectorFace } from '../components/DirectorFace'
import { RecorderControls } from '../components/RecorderControls'
import { Screen } from '../components/Screen'

const MAX_SECONDS = 30

interface Props {
  mode: Mode
  hook: Hook
  previous: Reviewed | null
  onDone: (take: Take) => Promise<void> | void
  onBack: () => void
}

export function RecordScreen({ mode, hook, previous, onDone, onBack }: Props) {
  const { busy, error, run, setError } = useAction()
  const send = useCallback(
    (wav: Blob) => run(async () => onDone(await sendTake(wav, hook))),
    [hook, onDone, run],
  )
  const recorder = useRecorder({ maxSeconds: MAX_SECONDS, countdownFrom: 3, onRecorded: send, onError: setError })
  const { state } = recorder
  const resting = state.status === 'idle' && !busy

  return (
    <Screen title={previous ? 'Again. From the top.' : 'Quiet on set.'} error={error}>
      <div className="director director-small">
        <DirectorFace mood="waiting" />
        <p className="lead">{previous?.reply.fix?.problem ?? 'Say your line the way you would post it. The director is watching.'}</p>
      </div>
      <div className="prompter" data-live={state.status === 'recording'}>
        {state.status === 'countdown' ? (
          <p className="count" role="status">
            {state.count}
          </p>
        ) : (
          <p>{hook.text}</p>
        )}
      </div>
      <RecorderControls
        state={state}
        maxSeconds={MAX_SECONDS}
        startLabel={previous ? 'Roll the retake' : 'Roll camera'}
        busyLabel={busy ? 'Director is watching…' : null}
        onStart={recorder.start}
        onStop={recorder.stop}
      />
      {resting && (
        <div className="links">
          {mode === 'sample' && hook.style === 'hype' && (
            <button className="link" onClick={() => run(async () => send(await getSampleTake(previous ? 'take_2' : 'take_1')))}>
              No mic? Use a sample take
            </button>
          )}
          {mode === 'sample' && hook.style !== 'hype' && <span>No mic? The sample takes use the Hype hook.</span>}
          <button className="link" onClick={onBack}>
            Pick another hook
          </button>
        </div>
      )}
    </Screen>
  )
}
