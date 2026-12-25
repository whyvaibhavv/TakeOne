import type { Take } from '../lib/api'
import type { Reviewed } from '../lib/flow'
import { ROWS, judge, type Verdict } from '../lib/metrics'
import { useAction } from '../hooks/useAction'
import { Screen } from '../components/Screen'

const VERDICTS: Record<Verdict, { title: string; text: string }> = {
  fixed: { title: 'You fixed it.', text: 'The one thing we asked for is sorted.' },
  closer: { title: 'Closer.', text: "It's better than last time, but not quite there." },
  same: { title: 'Not yet.', text: 'That part is still there. Give it one more go.' },
  unknown: { title: 'Two takes.', text: "We couldn't measure that part this time, so trust your ears." },
}
const NO_FIX = { title: 'Two takes.', text: 'Your first one was already fine. Keep the one you like.' }

interface Props {
  first: Reviewed
  second: Take
  onNextFix: () => Promise<void>
  onRestart: () => void
}

export function CompareScreen({ first, second, onNextFix, onRestart }: Props) {
  const { busy, error, run } = useAction()
  const metric = first.reply.fix?.metric
  const verdict = metric && judge(metric, first.take, second)
  const { title, text } = verdict ? VERDICTS[verdict] : NO_FIX

  return (
    <Screen title={title} error={error}>
      <p className="lead">{text}</p>
      <table>
        <thead>
          <tr>
            <td />
            <th scope="col">Before</th>
            <th scope="col">After</th>
          </tr>
        </thead>
        <tbody>
          {ROWS.map((row) => (
            <tr key={row.label} data-verdict={metric && row.ids.includes(metric) ? verdict : undefined}>
              <th scope="row">{row.label}</th>
              <td>{row.show(first.take.metrics)}</td>
              <td>{row.show(second.metrics)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="players">
        <figure>
          <figcaption>Before</figcaption>
          <audio controls src={first.take.audio_url} aria-label="First take" />
        </figure>
        <figure>
          <figcaption>After</figcaption>
          <audio controls src={second.audio_url} aria-label="Second take" />
        </figure>
      </div>
      <div className="actions">
        {second.problems.length > 0 && (
          <button className="primary" disabled={busy} onClick={() => run(onNextFix)}>
            {busy ? 'Listening back…' : 'Get the next fix'}
          </button>
        )}
        <button className={second.problems.length > 0 ? '' : 'primary'} onClick={onRestart}>
          Start a new idea
        </button>
      </div>
    </Screen>
  )
}
