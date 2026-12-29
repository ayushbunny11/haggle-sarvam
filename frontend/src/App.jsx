import { useEffect, useState } from 'react'
import * as api from './api.js'
import { useMic } from './useMic.js'
import { usePlayer } from './usePlayer.js'
import Welcome from './screens/Welcome.jsx'
import PickItem from './screens/PickItem.jsx'
import Haggle from './screens/Haggle.jsx'
import Hint from './screens/Hint.jsx'
import Result from './screens/Result.jsx'
import Recap from './screens/Recap.jsx'

const UNHEARD = 422 // the server found no words in the audio
const lastReply = (round) => round.turns.at(-1)?.reply ?? round.greeting

export default function App() {
  const [market, setMarket] = useState(null)
  const [round, setRound] = useState(null)
  const [screen, setScreen] = useState('welcome') // welcome, pick, haggle, hint, result or recap
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const player = usePlayer(setMessage)
  const mic = useMic()

  useEffect(() => {
    api.getMarket().then(setMarket, (e) => setMessage(e.message))
  }, [])

  const say = (text, from = round) => {
    if (market.voice && text) player.play(api.voiceUrl(from.id, text))
  }

  // Runs one request and returns true if it worked.
  async function run(request) {
    setBusy(true)
    setMessage('')
    try {
      const next = await request()
      setRound(next)
      setScreen(['deal', 'walked'].includes(next.status) ? 'result' : 'haggle')
      if (next.turns.length > (round?.id === next.id ? round.turns.length : -1)) say(lastReply(next).tamil, next)
      return true
    } catch (e) {
      if (e.status !== UNHEARD) setMessage(e.message) // noise, so just keep listening
      if (e.status === 404) setScreen('pick') // the server restarted and lost this round
      return false
    } finally {
      setBusy(false)
    }
  }

  function show(name) {
    player.stop()
    setMessage('')
    setScreen(name)
  }

  // Ask for the mic and unlock sound now, while the browser still counts this as a tap.
  async function begin(itemId) {
    setMessage('')
    setBusy(true)
    player.unlock()
    const problem = market.voice && (await mic.open())
    if (await run(() => api.startRound(itemId)) && problem) setMessage(problem)
  }

  // Let go of the mic once the bargaining is over.
  const bargaining = screen === 'haggle' || screen === 'hint' || busy
  const { close } = mic
  useEffect(() => {
    if (!bargaining) close()
  }, [bargaining, close])

  const error = message && <p className="error" role="alert">{message}</p>

  return (
    <main key={screen}>
      {screen === 'welcome' && <Welcome onPlay={() => show('pick')} />}
      {screen === 'pick' && (market
        ? <PickItem market={market} busy={busy} error={error} onStart={begin} />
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
          mic={mic}
          talking={player.playing}
          onReplay={() => say(lastReply(round).tamil)}
          onPlay={say}
          onHint={() => show('hint')}
          onError={setMessage}
          onQuiet={player.stop}
          onAccept={() => run(() => api.acceptPrice(round.id))}
          onWalkAway={() => run(() => api.walkAway(round.id))}
        />
      )}
      {screen === 'hint' && <Hint hints={round.hints} voice={market.voice} error={error} onPlay={say} onBack={() => show('haggle')} />}
      {screen === 'result' && <Result round={round} onRecap={() => show('recap')} onAgain={() => show('pick')} />}
      {screen === 'recap' && <Recap round={round} voice={market.voice} error={error} onPlay={say} onBack={() => show('result')} onAgain={() => show('pick')} />}
    </main>
  )
}
