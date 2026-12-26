import { useState } from 'react'
import { performInOwnVoice } from '../lib/api'
import { useAction } from '../hooks/useAction'

interface Props {
  takeId: string
  voiceClip: string | null
}

/** The line in the speaker's own voice. Nothing is cloned until they tick the box and ask. */
export function OwnVoice({ takeId, voiceClip }: Props) {
  const [agreed, setAgreed] = useState(false)
  const [audioUrl, setAudioUrl] = useState<string | null>(null)
  const { busy, error, run } = useAction()

  if (audioUrl) {
    return (
      <figure>
        <figcaption>Your line, in an AI copy of your voice</figcaption>
        <audio controls autoPlay src={audioUrl} aria-label="Example in your own voice" />
      </figure>
    )
  }
  if (!voiceClip) {
    return (
      <p className="own-voice">
        To hear this in your own voice, talk for at least 12 seconds without long gaps in your next voice note.
      </p>
    )
  }
  return (
    <div className="own-voice">
      <label>
        <input type="checkbox" checked={agreed} onChange={(event) => setAgreed(event.target.checked)} />
        <span>
          This is my voice, and I agree to an AI copy of it for this example. It sends 12 seconds of my voice
          note to Sarvam.
        </span>
      </label>
      <button
        disabled={!agreed || busy}
        onClick={() => run(async () => setAudioUrl(await performInOwnVoice(takeId, voiceClip)))}
      >
        {busy ? 'Making it…' : 'Hear it in your voice'}
      </button>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
    </div>
  )
}
