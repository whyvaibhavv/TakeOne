import type { DirectorLines, Take } from '../lib/api'
import type { Reviewed } from '../lib/flow'
import { ROWS, judge, type Verdict } from '../lib/metrics'
import { useAction } from '../hooks/useAction'
import { Director } from '../components/Director'
import { Screen } from '../components/Screen'

const TITLES: Record<Verdict, string> = {
  fixed: "That's a take.",
  closer: 'Closer.',
  same: 'Again.',
  unknown: 'Two takes.',
}

interface Props {
  lines: DirectorLines
  first: Reviewed
  second: Take
  onNextFix: () => Promise<void>
  onRestart: () => void
}

/** The verdict, and only the number the director asked about. The rest is behind a click. */
export function CompareScreen({ lines, first, second, onNextFix, onRestart }: Props) {
  const { busy, error, run } = useAction()
  const metric = first.reply.fix?.metric
  const verdict = metric && judge(metric, first.take, second)
  const asked = metric && ROWS.find(({ ids }) => ids.includes(metric))
  const happy = !verdict || verdict === 'fixed'
  const more = second.problems.length > 0

  return (
    <Screen title={verdict ? TITLES[verdict] : 'Two takes.'} error={error}>
      <Director mood={happy ? 'pleased' : 'strict'} line={lines[verdict ?? 'clean']} />
      {asked && verdict !== 'unknown' && (
        <p className="change" data-verdict={verdict}>
          <span>{asked.label}</span>
          <strong>
            {asked.show(first.take.metrics)} <span aria-label="to">→</span> {asked.show(second.metrics)}
          </strong>
        </p>
      )}
      <details>
        <summary>See every check</summary>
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
      </details>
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
        {more && (
          <button className="primary" disabled={busy} onClick={() => run(onNextFix)}>
            {busy ? 'Director is watching…' : happy ? 'Any more notes?' : 'What now, director?'}
          </button>
        )}
        <button className={more ? '' : 'primary'} onClick={onRestart}>
          Start a new idea
        </button>
      </div>
    </Screen>
  )
}
