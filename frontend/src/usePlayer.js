import { useCallback, useRef, useState } from 'react'

// A moment of silence, to unlock sound on phones
const SILENCE = 'data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAIA+AAACABAAZGF0YQAAAAA='

// Plays one voice at a time, starting while it is still downloading.
export function usePlayer(onError) {
  const [playing, setPlaying] = useState(false)
  const element = useRef(null)
  const latest = useRef(0) // so an old line can never end a newer one

  const audio = () => (element.current ??= new Audio())

  const stop = useCallback(() => {
    latest.current += 1
    element.current?.pause()
    setPlaying(false)
  }, [])

  const unlock = () => {
    audio().src = SILENCE
    audio().play().catch(() => {})
  }

  async function play(url) {
    const player = audio()
    const mine = ++latest.current
    const done = (message) => {
      if (mine !== latest.current) return
      setPlaying(false)
      if (message) onError(message)
    }
    player.pause()
    setPlaying(true)
    player.onended = () => done()
    try {
      player.src = url
      await player.play()
    } catch (error) {
      if (mine !== latest.current) return
      if (error.name === 'NotAllowedError') return done() // Replay still works
      // Some browsers, such as Safari, will not stream. Fetch it all instead.
      try {
        const response = await fetch(url)
        if (!response.ok) throw new Error('no voice')
        const whole = URL.createObjectURL(await response.blob())
        if (mine !== latest.current) return URL.revokeObjectURL(whole)
        player.src = whole
        await player.play()
      } catch {
        return done('I could not play the voice, but you can read it here.')
      }
    }
    player.onerror = () => done()
  }

  return { playing, play, stop, unlock }
}
