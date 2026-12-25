import { useState } from 'react'
import { performHook, type Dump, type Hook } from '../lib/api'
import { useAction } from '../hooks/useAction'
import { Screen } from '../components/Screen'

const MAX_CHARS = 200
const STYLE_NAMES = { tired: 'Tired', hype: 'Hype', skeptic: 'Skeptic' }

interface CardProps {
  hook: Hook
  onPick: (hook: Hook) => void
}

function HookCard({ hook, onPick }: CardProps) {
  const [text, setText] = useState(hook.text)
  const [audioUrl, setAudioUrl] = useState<string | null>(null)
  const { busy, error, run } = useAction()
  const name = STYLE_NAMES[hook.style]
  const empty = !text.trim()

  function edit(value: string) {
    setText(value)
    setAudioUrl(null) // the old audio no longer matches the words
  }

  return (
    <li className="card" data-style={hook.style}>
      <h2>{name}</h2>
      <textarea
        aria-label={`${name} hook`}
        value={text}
        maxLength={MAX_CHARS}
        rows={3}
        onChange={(event) => edit(event.target.value)}
      />
      {audioUrl ? (
        <audio controls autoPlay src={audioUrl} aria-label={`${name} performance`} />
      ) : (
        <button
          onClick={() => run(async () => setAudioUrl(await performHook(text.trim(), hook.style)))}
          disabled={busy || empty}
          aria-label={`Hear the ${name} hook`}
        >
          {busy ? 'Performing…' : 'Hear it'}
        </button>
      )}
      <button
        className="primary"
        disabled={empty}
        aria-label={`Use the ${name} hook`}
        onClick={() =>
          onPick({ ...hook, text: text.trim(), point: text.includes(hook.point) ? hook.point : '' })
        }
      >
        Use this one
      </button>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
    </li>
  )
}

interface Props {
  dump: Dump
  onPick: (hook: Hook) => void
}

export function HooksScreen({ dump, onPick }: Props) {
  return (
    <Screen title="Hear it three ways.">
      <p className="lead">Each one is performed by an AI voice. Change any words you like, then pick one.</p>
      <ul className="cards">
        {dump.hooks.map((hook) => (
          <HookCard key={hook.style} hook={hook} onPick={onPick} />
        ))}
      </ul>
      <details>
        <summary>What we heard you say</summary>
        <p>{dump.transcript}</p>
      </details>
    </Screen>
  )
}
