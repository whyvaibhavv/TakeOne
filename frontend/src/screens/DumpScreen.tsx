import { useCallback } from 'react'
import { getSampleTake, sendDump, type DirectorLines, type Dump, type Mode } from '../lib/api'
import { useAction } from '../hooks/useAction'
import { useRecorder } from '../hooks/useRecorder'
import { DirectorFace } from '../components/DirectorFace'
import { Landing } from '../components/Landing'
import { RecorderControls } from '../components/RecorderControls'
import { Screen } from '../components/Screen'

const MAX_SECONDS = 60

interface Props {
  mode: Mode
  lines: DirectorLines
  onDone: (dump: Dump) => void
}

export function DumpScreen({ mode, lines, onDone }: Props) {
  const { busy, error, run, setError } = useAction()
  const send = useCallback((wav: Blob) => run(async () => onDone(await sendDump(wav))), [onDone, run])
  const recorder = useRecorder({ maxSeconds: MAX_SECONDS, onRecorded: send, onError: setError })

  const { status } = recorder.state

  const controls = (
    <>
      <RecorderControls
        state={recorder.state}
        maxSeconds={MAX_SECONDS}
        startLabel="Tell him your idea"
        busyLabel={busy ? 'Finding your hooks…' : null}
        onStart={recorder.start}
        onStop={recorder.stop}
      />
      {status === 'idle' && !busy && (
        <p className="hint">
          Up to 60 seconds, in Hindi, Hinglish or English.{' '}
          {mode === 'sample' && (
            <button className="link" onClick={() => run(async () => onDone(await sendDump(await getSampleTake('take_1'))))}>
              No mic? Use a sample idea
            </button>
          )}
        </p>
      )}
    </>
  )

  // The page stays bright until the mic is live, then the set goes dark.
  if ((status === 'idle' || status === 'asking') && !busy) {
    return (
      <Landing lines={lines}>
        {controls}
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
      </Landing>
    )
  }
  return (
    <Screen title={busy || status === 'saving' ? 'Hmm. Let me think.' : "Go on. I'm listening."}>
      <div className="director director-small">
        <DirectorFace mood="waiting" />
        <p className="lead">Talk like you're telling a friend. Messy is fine.</p>
      </div>
      {controls}
    </Screen>
  )
}
