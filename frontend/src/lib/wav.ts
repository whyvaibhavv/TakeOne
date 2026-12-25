const RATE = 16000 // what the speech model recommends

/**
 * Browsers record in different formats (WebM in Chrome, MP4 in Safari). Turning
 * them all into one WAV here means the server needs no audio converter.
 */
export async function toWav(recording: Blob): Promise<Blob> {
  const context = new AudioContext()
  const decoded = await context.decodeAudioData(await recording.arrayBuffer())
  await context.close()

  const offline = new OfflineAudioContext(1, Math.ceil(decoded.duration * RATE), RATE)
  const source = offline.createBufferSource()
  source.buffer = decoded
  source.connect(offline.destination)
  source.start()
  const samples = (await offline.startRendering()).getChannelData(0)
  return new Blob([header(samples.length * 2), toPcm(samples)], { type: 'audio/wav' })
}

function toPcm(samples: Float32Array): ArrayBuffer {
  const view = new DataView(new ArrayBuffer(samples.length * 2))
  samples.forEach((sample, i) => {
    view.setInt16(i * 2, Math.max(-1, Math.min(1, sample)) * 32767, true)
  })
  return view.buffer
}

function header(dataBytes: number): ArrayBuffer {
  const view = new DataView(new ArrayBuffer(44))
  const text = (at: number, value: string) =>
    [...value].forEach((char, i) => view.setUint8(at + i, char.charCodeAt(0)))
  text(0, 'RIFF')
  view.setUint32(4, 36 + dataBytes, true)
  text(8, 'WAVEfmt ')
  view.setUint32(16, 16, true)
  view.setUint16(20, 1, true) // PCM
  view.setUint16(22, 1, true) // mono
  view.setUint32(24, RATE, true)
  view.setUint32(28, RATE * 2, true)
  view.setUint16(32, 2, true)
  view.setUint16(34, 16, true)
  text(36, 'data')
  view.setUint32(40, dataBytes, true)
  return view.buffer
}
