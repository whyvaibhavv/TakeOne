import { useCallback, useState } from 'react'

/** Runs one request at a time and keeps its busy and error state. */
export function useAction() {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const run = useCallback(async (work: () => Promise<void>) => {
    setBusy(true)
    setError(null)
    try {
      await work()
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : 'Something went wrong. Try again.')
    } finally {
      setBusy(false)
    }
  }, [])

  return { busy, error, run, setError }
}
