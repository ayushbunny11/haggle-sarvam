import { useEffect, useRef, useState } from 'react'
import * as api from './api.js'
import Welcome from './screens/Welcome.jsx'
import PickItem from './screens/PickItem.jsx'
import Haggle from './screens/Haggle.jsx'
import Hint from './screens/Hint.jsx'
import Result from './screens/Result.jsx'
import Recap from './screens/Recap.jsx'

export default function App() {
  const [market, setMarket] = useState(null)
  const [round, setRound] = useState(null)
  const [screen, setScreen] = useState('welcome') // welcome, pick, haggle, hint, result or recap
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const player = useRef(null) // one player, so a new line replaces the old
  const asked = useRef(0) // counts plays, so a slow one never talks over a newer one

  useEffect(() => {
    api.getMarket().then(setMarket, (e) => setMessage(e.message))
  }, [])

  function quiet() {
    asked.current += 1
    player.current?.pause()
  }

  function play(audio) {
    quiet()
    if (!audio) return
    player.current ??= new Audio()
    player.current.src = `data:audio/mpeg;base64,${audio}`
    player.current.play().catch(() => {}) // blocked autoplay: Replay still works
  }

  async function playText(text) {
    quiet()
    setMessage('')
    const mine = asked.current
    try {
      const { audio } = await api.getVoice(round.id, text)
      if (mine === asked.current) play(audio)
    } catch (e) {
      setMessage(e.message)
    }
  }

  // Runs one request and returns true if it worked.
  async function run(request) {
    setBusy(true)
    setMessage('')
    try {
      const next = await request()
      setRound(next)
      setScreen(['deal', 'walked'].includes(next.status) ? 'result' : 'haggle')
      play(next.audio)
      return true
    } catch (e) {
      setMessage(e.message)
      if (e.status === 404) setScreen('pick') // the server restarted and lost this round
      return false
    } finally {
      setBusy(false)
    }
  }

  function show(name) {
    quiet()
    setMessage('')
    setScreen(name)
  }

  const error = message && <p className="error" role="alert">{message}</p>
  const reply = round && (round.turns.at(-1)?.reply ?? round.greeting)

  return (
    <main key={screen}>
      {screen === 'welcome' && <Welcome onPlay={() => show('pick')} />}
      {screen === 'pick' && (market
        ? <PickItem market={market} busy={busy} error={error} onStart={(id) => run(() => api.startRound(id))} />
        : <div className="body">{error || <p className="note">Opening the stall…</p>}<button className="primary last" onClick={() => window.location.reload()}>Try again</button></div>
      )}
      {screen === 'haggle' && (
        <Haggle
          market={market}
          round={round}
          busy={busy}
          error={error}
          onSpeak={(audio) => run(() => api.sendSpeech(round.id, audio))}
          onType={(text) => run(() => api.sendLine(round.id, text))}
          onReplay={() => playText(reply.tamil)}
          onPlay={playText}
          onHint={() => show('hint')}
          onError={setMessage}
          onQuiet={quiet}
          onAccept={() => run(() => api.acceptPrice(round.id))}
          onWalkAway={() => run(() => api.walkAway(round.id))}
        />
      )}
      {screen === 'hint' && <Hint hints={round.hints} voice={market.voice} error={error} onPlay={playText} onBack={() => show('haggle')} />}
      {screen === 'result' && <Result round={round} onRecap={() => show('recap')} onAgain={() => show('pick')} />}
      {screen === 'recap' && <Recap round={round} voice={market.voice} error={error} onPlay={playText} onBack={() => show('result')} onAgain={() => show('pick')} />}
    </main>
  )
}
