import { useEffect, useRef, useState } from 'react'
import type { DirectorLine } from '../lib/api'
import { clap } from '../lib/clap'
import { DirectorFace, type Mood } from './DirectorFace'

const CLAP_MS = 350 // let the snap land before he speaks

interface Props {
  mood: Mood
  line: DirectorLine
}

/** Says one line as soon as the screen opens. If the browser blocks sound, the button still works. */
export function Director({ mood, line }: Props) {
  const player = useRef<HTMLAudioElement>(null)
  const [talking, setTalking] = useState(false)

  useEffect(() => {
    if (mood === 'strict') clap()
    const start = setTimeout(() => player.current?.play().catch(() => {}), mood === 'strict' ? CLAP_MS : 0)
    return () => clearTimeout(start)
  }, [mood])

  function sayAgain() {
    if (!player.current) return
    player.current.currentTime = 0
    void player.current.play()
  }

  return (
    <div className="director">
      <DirectorFace mood={mood} talking={talking} />
      <div>
        <p className="order" lang="hi">
          {line.say}
        </p>
        <p className="lead">{line.english}</p>
        {line.audio_url && (
          <>
            <audio
              ref={player}
              src={line.audio_url}
              onPlay={() => setTalking(true)}
              onPause={() => setTalking(false)}
              onEnded={() => setTalking(false)}
            />
            <button className="link" onClick={sayAgain}>
              Say that again
            </button>
          </>
        )}
      </div>
    </div>
  )
}
