import { useEffect, useRef, type ReactNode } from 'react'

interface Props {
  title: string
  error?: string | null
  children: ReactNode
}

/** Shared frame. Moves focus to the heading so screen readers announce each step. */
export function Screen({ title, error, children }: Props) {
  const heading = useRef<HTMLHeadingElement>(null)
  useEffect(() => heading.current?.focus(), [])

  return (
    <section>
      <h1 ref={heading} tabIndex={-1}>
        {title}
      </h1>
      {children}
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
    </section>
  )
}
