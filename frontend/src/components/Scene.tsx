import { useEffect, useState } from 'react'
import type { DirectorLines } from '../lib/api'
import { DirectorFace, type Mood } from './DirectorFace'

/** When each part of the scene appears. The gap before "Cut!" is a real pause, on purpose. */
const BEATS_MS = { pause: 1200, cut: 2900, again: 5600, fixed: 7200 }
type Beat = 'start' | keyof typeof BEATS_MS
const ORDER: Beat[] = ['start', 'pause', 'cut', 'again', 'fixed']

const MOODS: Record<Beat, Mood> = {
  start: 'waiting',
  pause: 'waiting',
  cut: 'strict',
  again: 'waiting',
  fixed: 'pleased',
}

const wantsStill = () => matchMedia('(prefers-reduced-motion: reduce)').matches

/** The whole product as one page of a film script. It plays once, and he cuts you off mid-line. */
export function Scene({ lines, talking }: { lines: DirectorLines; talking: boolean }) {
  const [beat, setBeat] = useState<Beat>(() => (wantsStill() ? 'fixed' : 'start'))
  const [run, setRun] = useState(0)

  useEffect(() => {
    if (wantsStill()) return
    const timers = Object.entries(BEATS_MS).map(([name, ms]) => setTimeout(() => setBeat(name as Beat), ms))
    return () => timers.forEach(clearTimeout)
  }, [run])

  function replay() {
    setBeat('start')
    setRun(run + 1)
  }

  const seen = (name: Beat) => ORDER.indexOf(beat) >= ORDER.indexOf(name)

  return (
    <div className="scene" data-beat={beat}>
      <div className="scene-director">
        <DirectorFace mood={MOODS[beat]} talking={talking} watching={beat !== 'cut'} />
      </div>
      <h2>TAKE ONE</h2>
      <p className="who">YOU</p>
      <p className="spoken" lang="hi">
        मेरा पहला take हमेशा… <mark data-seen={seen('pause')}>(long pause)</mark>
      </p>
      <p className="meaning">My first take is always…</p>
      <div data-seen={seen('cut')}>
        <p className="who">DIRECTOR</p>
        <p className="spoken cut" lang="hi">
          Cut! {lines.pause.say.split('?')[0]}?
        </p>
        <p className="meaning">Was that a pause or an intermission?</p>
      </div>
      <div data-seen={seen('again')}>
        <h2>TAKE TWO</h2>
        <p className="who">YOU</p>
        <p className="spoken" lang="hi">
          मेरा पहला take हमेशा बेकार होता है।
        </p>
      </div>
      <div data-seen={seen('fixed')}>
        <p className="who">DIRECTOR</p>
        <p className="spoken good" lang="hi">
          हाँ। ये हुई ना बात।
        </p>
        <p className="meaning">Yes. That's the one.</p>
      </div>
      {beat === 'fixed' && !wantsStill() && (
        <button className="link replay" onClick={replay}>
          Play the scene again
        </button>
      )}
    </div>
  )
}
