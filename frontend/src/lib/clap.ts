const LENGTH_S = 0.12

/** A clapperboard snap: a burst of noise that dies fast. Made here, so there is no file to load. */
export function clap(): void {
  try {
    const audio = new AudioContext()
    if (audio.state !== 'running') return void audio.close() // nobody has clicked yet, so stay quiet
    const buffer = audio.createBuffer(1, LENGTH_S * audio.sampleRate, audio.sampleRate)
    const samples = buffer.getChannelData(0)
    for (let i = 0; i < samples.length; i++) {
      samples[i] = (Math.random() * 2 - 1) * Math.exp((-40 * i) / samples.length) * 0.5
    }
    const source = new AudioBufferSourceNode(audio, { buffer })
    source.onended = () => void audio.close()
    source.connect(audio.destination)
    source.start()
  } catch {
    // The clap is a flourish. The screen works without it.
  }
}
