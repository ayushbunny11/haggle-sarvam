import { useEffect, useRef, useState } from 'react'
import * as api from './api.js'
import PickItem from './screens/PickItem.jsx'
import Haggle from './screens/Haggle.jsx'
import Result from './screens/Result.jsx'

export default function App() {
  const [market, setMarket] = useState(null)
  const [round, setRound] = useState(null)
  const [chat, setChat] = useState([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const player = useRef(null) // one player, so a new line replaces the old

  function play(audio) {
    player.current ??= new Audio()
    player.current.pause()
    if (!audio) return
    player.current.src = `data:audio/mpeg;base64,${audio}`
    player.current.play().catch(() => {}) // blocked autoplay: the Listen button still works
  }

  useEffect(() => {
    api.getMarket().then(setMarket, (e) => setError(e.message))
  }, [])

  // Runs one request and returns true if it worked. A round starts a new chat.
  async function run(request, isStart = false) {
    setBusy(true)
    setError('')
    try {
      const next = await request()
      setRound(next)
      setChat((old) => [
        ...(isStart ? [] : old),
        ...(next.heard ? [{ who: 'you', say: next.heard }] : []),
        ...(next.reply ? [{ who: 'shopkeeper', ...next.reply }] : []),
      ])
      if (next.reply) play(next.reply.audio)
      return true
    } catch (e) {
      setError(e.message)
      return false
    } finally {
      setBusy(false)
    }
  }

  let screen = null
  if (market && !round) {
    screen = <PickItem items={market.items} busy={busy} onPick={(id) => run(() => api.startRound(id), true)} />
  } else if (round?.result) {
    screen = <Result round={round} last={chat.at(-1)} onAgain={() => { play(null); setRound(null) }} />
  } else if (round) {
    screen = (
      <Haggle
        market={market}
        round={round}
        chat={chat}
        busy={busy}
        onType={(text) => run(() => api.sendLine(round.id, text))}
        onSpeak={(audio) => run(() => api.sendSpeech(round.id, audio))}
        onPlay={play}
        onError={setError}
        onAccept={() => run(() => api.acceptPrice(round.id))}
        onWalkAway={() => run(() => api.walkAway(round.id))}
        onQuit={() => { play(null); setRound(null); setError('') }}
      />
    )
  }

  return (
    <main>
      <h1>Haggle</h1>
      {error && <p className="error" role="alert">{error}</p>}
      {screen}
    </main>
  )
}
