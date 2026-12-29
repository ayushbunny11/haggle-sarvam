import { useCallback, useEffect, useRef, useState } from 'react'

const TICK = 50 // ms between checks
const SETTLE = 250 // let the shopkeeper's voice fade first
const PAUSE = 900 // this much quiet ends a line
const MIN_SPEECH = 200 // shorter sounds are clicks and coughs
const MAX_LINE = 15000
const FRESH = 6000 // restart a silent recording this often, to keep it short
const QUIETEST = 0.012 // loudness that could be speech in a silent room
const NOISE_TICKS = 60 // how far back to look for the room noise, about 3 seconds
const ABOVE_NOISE = 3 // speech is this many times louder than the room

// Keeps the mic open and works out when the player starts and stops talking.
export function useMic() {
  const [ready, setReady] = useState(false)
  const [muted, setMuted] = useState(false)
  const [hearing, setHearing] = useState(false)
  const source = useRef(null) // { stream, context, analyser }
  const room = useRef([]) // recent loudness

  const close = useCallback(() => {
    source.current?.stream.getTracks().forEach((track) => track.stop())
    source.current?.context.close()
    source.current = null
    setReady(false)
  }, [])

  useEffect(() => close, [close])

  // Returns a message if there is a problem, or an empty string.
  const open = useCallback(async () => {
    if (source.current) return ''
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      return 'This browser cannot record. You can type your line instead.'
    }
    const context = new AudioContext()
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
      })
      const analyser = context.createAnalyser()
      context.createMediaStreamSource(stream).connect(analyser)
      await context.resume()
      stream.getAudioTracks()[0].onended = close // unplugged, or permission taken away
      source.current = { stream, context, analyser }
      setReady(true)
      setMuted(false)
      return ''
    } catch {
      context.close()
      return 'I need your microphone. Please allow it, or type your line instead.'
    }
  }, [close])

  // Waits for one spoken line, then calls onLine with it. Returns a way to stop.
  const listen = useCallback((onLine) => {
    const { stream, analyser } = source.current
    const samples = new Float32Array(analyser.fftSize)
    let recorder = null
    let started = 0
    let spoken = 0
    let quiet = 0

    function record() {
      const parts = []
      recorder?.stop()
      const current = new MediaRecorder(stream)
      current.ondataavailable = (event) => parts.push(event.data)
      current.onstop = () => current.wanted && onLine(new Blob(parts, { type: current.mimeType }))
      current.start()
      recorder = current
      started = Date.now()
      spoken = 0
      quiet = 0
      setHearing(false)
    }

    function finish(wanted) {
      clearTimeout(settle)
      clearInterval(timer)
      setHearing(false)
      if (recorder && recorder.state !== 'inactive') {
        recorder.wanted = wanted
        recorder.stop()
      }
    }

    function check() {
      analyser.getFloatTimeDomainData(samples)
      const loudness = Math.sqrt(samples.reduce((sum, x) => sum + x * x, 0) / samples.length)
      // The quietest recent moment is the room itself: speech has gaps, a fan does not.
      const recent = [...room.current, loudness].slice(-NOISE_TICKS)
      room.current = recent
      const loud = loudness > Math.max(QUIETEST, Math.min(...recent) * ABOVE_NOISE)
      if (loud) {
        spoken += TICK
        quiet = 0
      } else {
        quiet += TICK
      }
      const talked = spoken >= MIN_SPEECH
      setHearing(talked)
      const length = Date.now() - started
      if (talked && (quiet >= PAUSE || length >= MAX_LINE)) finish(true)
      else if (!talked && quiet >= PAUSE && (spoken > 0 || length >= FRESH)) record()
    }

    let timer
    const settle = setTimeout(() => {
      record()
      timer = setInterval(check, TICK)
    }, SETTLE)
    return () => finish(false)
  }, [])

  return { ready, muted, hearing, setMuted, open, close, listen }
}
