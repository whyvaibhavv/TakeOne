import { useCallback, useEffect, useRef, useState } from 'react'
import { toWav } from '../lib/wav'

const TICK_MS = 100

export type RecorderState =
  | { status: 'idle' }
  | { status: 'asking' }
  | { status: 'countdown'; count: number }
  | { status: 'recording'; seconds: number; level: number }
  | { status: 'saving' }

interface Options {
  maxSeconds: number
  countdownFrom?: number
  onRecorded: (wav: Blob) => void
  onError: (message: string) => void
}

/** Automatic gain would even out the very loudness changes we want to measure. */
const MIC: MediaTrackConstraints = {
  autoGainControl: false,
  noiseSuppression: false,
  echoCancellation: false,
}

function micError(error: unknown): string {
  const name = error instanceof DOMException ? error.name : ''
  if (name === 'NotAllowedError') return 'Mic access is blocked. Allow it in your browser, then try again.'
  if (name === 'NotFoundError') return "We couldn't find a mic. Plug one in, then try again."
  return "We couldn't record that. Try again."
}

const wait = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

/** Loudest sample right now, from 0 to 1. Lets people see the mic is working. */
function levelMeter(context: AudioContext, stream: MediaStream): () => number {
  const analyser = context.createAnalyser()
  context.createMediaStreamSource(stream).connect(analyser)
  const samples = new Float32Array(analyser.fftSize)
  return () => {
    analyser.getFloatTimeDomainData(samples)
    return samples.reduce((peak, sample) => Math.max(peak, Math.abs(sample)), 0)
  }
}

export function useRecorder({ maxSeconds, countdownFrom = 0, onRecorded, onError }: Options) {
  const [state, setState] = useState<RecorderState>({ status: 'idle' })
  const stopRef = useRef<() => void>(() => {})
  const releaseRef = useRef<() => void>(() => {})

  // Leaving the screen must switch the mic off, even in the middle of a recording.
  useEffect(() => () => releaseRef.current(), [])

  const start = useCallback(async () => {
    let live = true
    let timer = 0
    let stream: MediaStream | undefined
    let context: AudioContext | undefined
    const release = () => {
      live = false
      clearInterval(timer)
      stream?.getTracks().forEach((track) => track.stop())
      if (context?.state !== 'closed') void context?.close()
    }
    releaseRef.current = release

    try {
      setState({ status: 'asking' })
      stream = await navigator.mediaDevices.getUserMedia({ audio: MIC })
      if (!live) return release()

      for (let count = countdownFrom; count > 0; count--) {
        setState({ status: 'countdown', count })
        await wait(1000)
        if (!live) return
      }

      context = new AudioContext()
      const level = levelMeter(context, stream)
      const recorder = new MediaRecorder(stream)
      const chunks: Blob[] = []
      const stopped = new Promise((resolve) => (recorder.onstop = resolve))
      recorder.ondataavailable = (event) => chunks.push(event.data)
      stopRef.current = () => recorder.state === 'recording' && recorder.stop()

      const startedAt = performance.now()
      recorder.start()
      setState({ status: 'recording', seconds: 0, level: 0 })
      timer = setInterval(() => {
        const seconds = (performance.now() - startedAt) / 1000
        if (seconds >= maxSeconds) stopRef.current()
        else setState({ status: 'recording', seconds, level: level() })
      }, TICK_MS)

      await stopped
      if (!live) return
      release()
      setState({ status: 'saving' })
      const wav = await toWav(new Blob(chunks, { type: recorder.mimeType }))
      setState({ status: 'idle' })
      onRecorded(wav)
    } catch (error) {
      release()
      setState({ status: 'idle' })
      onError(micError(error))
    }
  }, [countdownFrom, maxSeconds, onError, onRecorded])

  return { state, start, stop: () => stopRef.current() }
}
