import { useEffect, useRef, useState } from 'react'

const MAX_SECONDS = 20 // Sarvam takes up to 30

// Records the player from the mic. Calls onDone with the audio.
export function useRecorder(onDone, onError) {
  const [recording, setRecording] = useState(false)
  const active = useRef(null)
  const starting = useRef(false)
  const mounted = useRef(true)

  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
      active.current?.cancel()
    }
  }, [])

  async function start() {
    if (starting.current || active.current) return
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      onError('This browser cannot record. You can type your line instead.')
      return
    }
    starting.current = true
    let stream
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true })
    } catch {
      onError('I need your microphone. Please allow it, or type your line instead.')
      return
    } finally {
      starting.current = false
    }
    const release = () => stream.getTracks().forEach((track) => track.stop())
    if (!mounted.current) return release()

    const recorder = new MediaRecorder(stream)
    const parts = []
    let cancelled = false
    const timer = setTimeout(() => recorder.stop(), MAX_SECONDS * 1000)
    recorder.ondataavailable = (event) => parts.push(event.data)
    recorder.onstop = () => {
      clearTimeout(timer)
      release()
      active.current = null
      if (cancelled) return
      setRecording(false)
      onDone(new Blob(parts, { type: recorder.mimeType }))
    }
    active.current = {
      stop: () => recorder.state !== 'inactive' && recorder.stop(),
      cancel: () => { cancelled = true; if (recorder.state !== 'inactive') recorder.stop() },
    }
    recorder.start()
    setRecording(true)
  }

  return { recording, start, stop: () => active.current?.stop() }
}
