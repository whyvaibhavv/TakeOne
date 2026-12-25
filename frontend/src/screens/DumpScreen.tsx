import { useCallback } from 'react'
import { getSampleTake, sendDump, type Dump, type Mode } from '../lib/api'
import { useAction } from '../hooks/useAction'
import { useRecorder } from '../hooks/useRecorder'
import { RecorderControls } from '../components/RecorderControls'
import { Screen } from '../components/Screen'

const MAX_SECONDS = 60

interface Props {
  mode: Mode
  onDone: (dump: Dump) => void
}

export function DumpScreen({ mode, onDone }: Props) {
  const { busy, error, run, setError } = useAction()
  const send = useCallback((wav: Blob) => run(async () => onDone(await sendDump(wav))), [onDone, run])
  const recorder = useRecorder({ maxSeconds: MAX_SECONDS, onRecorded: send, onError: setError })

  return (
    <Screen title="Say it messy." error={error}>
      <p className="lead">
        What's your reel about? Talk for up to 60 seconds in Hindi, Hinglish or English. We'll turn it
        into three opening lines.
      </p>
      <RecorderControls
        state={recorder.state}
        maxSeconds={MAX_SECONDS}
        startLabel="Start talking"
        busyLabel={busy ? 'Writing your hooks…' : null}
        onStart={recorder.start}
        onStop={recorder.stop}
      />
      {mode === 'sample' && recorder.state.status === 'idle' && !busy && (
        <button className="link" onClick={() => run(async () => onDone(await sendDump(await getSampleTake('take_1'))))}>
          No mic? Use a sample idea
        </button>
      )}
    </Screen>
  )
}
