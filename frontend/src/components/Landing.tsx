import { useRef, useState, type ReactNode } from 'react'
import { sampleUrl, type DirectorLines, type Style } from '../lib/api'
import { STYLE_NAMES } from '../lib/styles'
import { Scene } from './Scene'

const STYLES = Object.keys(STYLE_NAMES) as Style[]

/** The first thing anyone sees. `children` is the one action: start talking. */
export function Landing({ lines, children }: { lines: DirectorLines; children: ReactNode }) {
  const player = useRef<HTMLAudioElement>(null)
  const [playing, setPlaying] = useState<Style | null>(null)

  /** Plays a saved clip, so listening here never costs a Sarvam call. */
  function perform(style: Style) {
    if (!player.current) return
    player.current.src = sampleUrl(`hinglish_${style}`)
    player.current.play().then(
      () => setPlaying(style),
      () => setPlaying(null),
    )
  }

  return (
    <section className="landing">
      <div className="pitch">
        <h1>
          You act.
          <br />
          He calls cut.
        </h1>
        <p className="lead">
          Say your reel idea. The director finds three opening lines in it, watches you say one, and makes you
          fix one thing.
        </p>
        {children}
        <div className="moods" role="group" aria-labelledby="moods-label">
          <p id="moods-label">Hear one line in three moods</p>
          {STYLES.map((style) => (
            <button key={style} data-playing={playing === style} onClick={() => perform(style)}>
              {STYLE_NAMES[style]}
            </button>
          ))}
        </div>
        <audio ref={player} onEnded={() => setPlaying(null)} onError={() => setPlaying(null)} />
      </div>
      <Scene lines={lines} talking={playing !== null} />
    </section>
  )
}
