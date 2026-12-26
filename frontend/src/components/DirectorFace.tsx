import { useEffect, useRef } from 'react'

export type Mood = 'waiting' | 'strict' | 'pleased'

// One raised eyebrow is his resting face. He is waiting to be impressed.
const BROWS: Record<Mood, [left: string, right: string]> = {
  waiting: ['M54 93 L94 95', 'M126 86 Q146 76 167 84'],
  strict: ['M52 88 L95 97', 'M168 88 L125 97'],
  pleased: ['M53 88 Q73 80 94 88', 'M126 82 Q146 72 167 80'],
}

const MOUTHS: Record<Mood, string> = {
  waiting: 'M90 160 L130 160',
  strict: 'M86 164 Q110 156 134 164',
  pleased: 'M86 157 Q112 172 138 152', // a smile, but only on one side
}

const MAX_LOOK = 5 // how far the pupils move, so they stay inside the eyes. Never up: his eyelids are in the way

/** Makes the pupils follow the pointer. Skipped for people who ask for less motion. */
function useWatchPointer(watching: boolean) {
  const face = useRef<SVGSVGElement>(null)
  useEffect(() => {
    if (!watching || matchMedia('(prefers-reduced-motion: reduce)').matches) return
    function look(event: PointerEvent) {
      if (!face.current) return
      const box = face.current.getBoundingClientRect()
      const x = event.clientX - (box.left + box.width / 2)
      const y = event.clientY - (box.top + box.height * 0.58)
      const reach = MAX_LOOK / Math.max(Math.hypot(x, y), 60)
      face.current.style.setProperty('--look', `translate(${x * reach}px, ${Math.max(0, y * reach)}px)`)
    }
    window.addEventListener('pointermove', look)
    return () => window.removeEventListener('pointermove', look)
  }, [watching])
  return face
}

interface Props {
  mood: Mood
  talking?: boolean
  watching?: boolean
}

/** An upper eyelid, closed to just above the pupil. */
function Eyelid({ cx }: { cx: number }) {
  return <path d={`M${cx - 17} 114 A17 17 0 0 1 ${cx + 17} 114 Z`} />
}

/** The director is a clapperboard. The striped stick snaps shut when he calls "Cut!". */
export function DirectorFace({ mood, talking = false, watching = false }: Props) {
  const [left, right] = BROWS[mood]
  const face = useWatchPointer(watching)
  return (
    <svg ref={face} className="face" data-mood={mood} data-talking={talking} viewBox="0 0 220 200" aria-hidden="true">
      <g className="face-stick">
        <rect x="14" y="30" width="192" height="26" rx="5" />
        <path d="M40 30 h22 l-14 26 h-22z M88 30 h22 l-14 26 h-22z M136 30 h22 l-14 26 h-22z M182 30 h18 l-14 26 h-18z" />
      </g>
      <rect x="14" y="60" width="192" height="130" rx="12" />
      <g className="face-eyes">
        <circle cx="74" cy="116" r="15" />
        <circle cx="146" cy="116" r="15" />
      </g>
      <g className="face-pupils">
        <circle cx="75" cy="120" r="6.5" />
        <circle cx="145" cy="120" r="6.5" />
      </g>
      <g className="face-lids">
        <Eyelid cx={74} />
        <Eyelid cx={146} />
      </g>
      <path className="face-line" d={left} />
      <path className="face-line" d={right} />
      {talking ? <ellipse className="face-mouth" cx="110" cy="160" rx="18" ry="9" /> : <path className="face-line" d={MOUTHS[mood]} />}
    </svg>
  )
}
