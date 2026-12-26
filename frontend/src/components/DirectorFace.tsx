export type Mood = 'waiting' | 'strict' | 'pleased'

const BROWS: Record<Mood, [left: string, right: string]> = {
  waiting: ['M52 92 L92 92', 'M128 92 L168 92'],
  strict: ['M50 84 L94 100', 'M170 84 L126 100'],
  pleased: ['M52 92 Q72 78 92 92', 'M128 92 Q148 78 168 92'],
}

const MOUTHS: Record<Mood, string> = {
  waiting: 'M88 158 L132 158',
  strict: 'M84 164 Q110 146 136 164',
  pleased: 'M80 150 Q110 180 140 150',
}

/** The director is a clapperboard: the stick is his cap, and it snaps shut on "Cut!". */
export function DirectorFace({ mood, talking = false }: { mood: Mood; talking?: boolean }) {
  const [left, right] = BROWS[mood]
  return (
    <svg className="face" data-mood={mood} data-talking={talking} viewBox="0 0 220 200" aria-hidden="true">
      <g className="face-stick">
        <rect x="14" y="30" width="192" height="26" rx="5" />
        <path d="M40 30 h22 l-14 26 h-22z M88 30 h22 l-14 26 h-22z M136 30 h22 l-14 26 h-22z M182 30 h18 l-14 26 h-18z" />
      </g>
      <rect className="face-board" x="14" y="60" width="192" height="130" rx="12" />
      <g className="face-eyes">
        <circle cx="74" cy="116" r="15" />
        <circle cx="146" cy="116" r="15" />
      </g>
      <g className="face-pupils">
        <circle cx="76" cy="118" r="6" />
        <circle cx="144" cy="118" r="6" />
      </g>
      <path className="face-line" d={left} />
      <path className="face-line" d={right} />
      {talking ? <ellipse className="face-mouth" cx="110" cy="158" rx="22" ry="13" /> : <path className="face-line" d={MOUTHS[mood]} />}
    </svg>
  )
}
