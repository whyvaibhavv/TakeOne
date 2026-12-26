import { useEffect, useState } from 'react'
import { getReport, sampleUrl, type Report } from '../lib/api'
import { STYLE_NAMES } from '../lib/styles'
import { Screen } from '../components/Screen'

const LANGUAGES: Record<string, string> = { hindi: 'Hindi', hinglish: 'Hinglish', english: 'English' }

/** The app's own measurements, turned on the AI voice instead of the speaker. */
export function ReportScreen() {
  const [report, setReport] = useState<Report | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    getReport().then(setReport, (problem: Error) => setError(problem.message))
  }, [])

  return (
    <Screen title="Does the AI voice listen?" error={error}>
      <p className="lead">
        We asked Sarvam's latest TTS model for one line in three styles, then measured it the same way we
        measure you. Tired should be the slowest, and hype the fastest.
        {report && (
          <>
            {' '}
            <strong>
              It passed {report.passed} of {report.total} checks.
            </strong>
          </>
        )}
      </p>
      {report?.lines.map((line) => (
        <article key={line.language} className="report-line">
          <h2>{LANGUAGES[line.language] ?? line.language}</h2>
          <p>{line.text}</p>
          <table>
            <thead>
              <tr>
                <th scope="col">Style</th>
                <th scope="col">Words per minute</th>
                <th scope="col">Longest pause</th>
              </tr>
            </thead>
            <tbody>
              {line.clips.map((clip) => (
                <tr key={clip.name}>
                  <th scope="row">{STYLE_NAMES[clip.style]}</th>
                  <td>{Math.round(clip.words_per_min)}</td>
                  <td>{clip.longest_pause_s.toFixed(1)} s</td>
                </tr>
              ))}
            </tbody>
          </table>
          <ul className="checks">
            <li data-passed={line.checks.tired_slowest}>
              Tired was {line.checks.tired_slowest ? '' : 'not '}the slowest
            </li>
            <li data-passed={line.checks.hype_fastest}>
              Hype was {line.checks.hype_fastest ? '' : 'not '}the fastest
            </li>
          </ul>
          <div className="players">
            {line.clips.map((clip) => (
              <figure key={clip.name}>
                <figcaption>{STYLE_NAMES[clip.style]}</figcaption>
                <audio
                  controls
                  preload="none"
                  src={sampleUrl(clip.name)}
                  aria-label={`${LANGUAGES[line.language] ?? line.language}, ${STYLE_NAMES[clip.style]}`}
                />
              </figure>
            ))}
          </div>
        </article>
      ))}
      <p className="own-voice">
        This is one take per line, so treat it as a first look, not a verdict. Much of tired's extra time is the
        sigh it opens with. Skeptic has no check, because we found no measurement it should clearly change.
      </p>
    </Screen>
  )
}
