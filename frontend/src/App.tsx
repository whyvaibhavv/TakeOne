import { useCallback, useEffect, useState } from 'react'
import { getDirector, getFix, getMode, type DirectorLines, type Dump, type Hook, type Mode, type Take } from './lib/api'
import { STEPS, currentStep, orderToCheck, type Flow } from './lib/flow'
import { CompareScreen } from './screens/CompareScreen'
import { DumpScreen } from './screens/DumpScreen'
import { FixScreen } from './screens/FixScreen'
import { HooksScreen } from './screens/HooksScreen'
import { RecordScreen } from './screens/RecordScreen'
import { ReportScreen } from './screens/ReportScreen'

function StepList({ current }: { current: Flow['step'] }) {
  return (
    <ol className="steps" aria-label="Steps">
      {STEPS.map((step) => (
        <li key={step.id} aria-current={step.id === current ? 'step' : undefined}>
          {step.label}
        </li>
      ))}
    </ol>
  )
}

interface FlowProps {
  mode: Mode
  lines: DirectorLines
  flow: Flow
  setFlow: (flow: Flow) => void
}

/** Shows the current screen and decides what comes after it. */
function FlowScreens({ mode, lines, flow, setFlow }: FlowProps) {
  const restart = () => setFlow({ step: 'dump' })
  const showHooks = useCallback((dump: Dump) => setFlow({ step: 'hooks', dump }), [setFlow])

  const finishTake = useCallback(
    async (take: Take) => {
      if (flow.step !== 'record') return
      const { dump, hook, previous } = flow
      if (previous) setFlow({ step: 'compare', dump, hook, first: previous, second: take })
      else setFlow({ step: 'fix', dump, hook, first: { take, reply: await getFix(take.id) } })
    },
    [flow, setFlow],
  )

  switch (flow.step) {
    case 'dump':
      return <DumpScreen mode={mode} lines={lines} onDone={showHooks} />
    case 'hooks':
      return (
        <HooksScreen
          dump={flow.dump}
          onPick={(hook: Hook) => setFlow({ step: 'record', dump: flow.dump, hook, previous: null })}
        />
      )
    case 'record':
      return (
        <RecordScreen
          mode={mode}
          hook={flow.hook}
          previous={flow.previous}
          onDone={finishTake}
          onBack={() => showHooks(flow.dump)}
        />
      )
    case 'fix':
      return (
        <FixScreen
          mode={mode}
          lines={lines}
          voiceClip={flow.dump.voice_clip}
          first={flow.first}
          onRetake={() => setFlow({ step: 'record', dump: flow.dump, hook: flow.hook, previous: orderToCheck(flow.first) })}
          onRestart={restart}
        />
      )
    case 'compare': {
      const { dump, hook, second } = flow
      return (
        <CompareScreen
          lines={lines}
          first={flow.first}
          second={second}
          onNextFix={async () =>
            setFlow({ step: 'fix', dump, hook, first: { take: second, reply: await getFix(second.id) } })
          }
          onRestart={restart}
        />
      )
    }
  }
}

/** The report has its own address, so it can be linked to. */
function useIsReport(): boolean {
  const [isReport, setIsReport] = useState(location.hash === '#report')
  useEffect(() => {
    const update = () => setIsReport(location.hash === '#report')
    window.addEventListener('hashchange', update)
    return () => window.removeEventListener('hashchange', update)
  }, [])
  return isReport
}

export default function App() {
  const isReport = useIsReport()
  const [mode, setMode] = useState<Mode | 'loading' | 'down'>('loading')
  const [lines, setLines] = useState<DirectorLines | null>(null)
  const [flow, setFlow] = useState<Flow>({ step: 'dump' })

  useEffect(() => {
    Promise.all([getMode(), getDirector()]).then(
      ([currentMode, directorLines]) => {
        setLines(directorLines)
        setMode(currentMode)
      },
      () => setMode('down'),
    )
  }, [])

  return (
    <div className="page">
      <header>
        <span className="wordmark">Take One</span>
        {mode === 'sample' && <span className="badge">Sample mode</span>}
      </header>
      <main>
        {!isReport && flow.step !== 'dump' && <StepList current={currentStep(flow)} />}
        {mode === 'down' && (
          <p className="error" role="alert">
            The backend isn't running. Start it, then reload this page.
          </p>
        )}
        {(mode === 'sample' || mode === 'sarvam') &&
          lines &&
          (isReport ? <ReportScreen /> : <FlowScreens mode={mode} lines={lines} flow={flow} setFlow={setFlow} />)}
      </main>
      <footer>
        {mode === 'sample' && (
          <p>
            Sample mode: the ideas, hooks and voices are saved examples. If you record, your pauses and
            loudness are measured for real, but your words aren't transcribed.
          </p>
        )}
        <a href={isReport ? '#' : '#report'}>{isReport ? 'Back to your take' : 'How well does the AI voice follow a style?'}</a>
      </footer>
    </div>
  )
}
