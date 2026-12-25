import { useEffect, useState } from 'react'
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

  useEffect(() => {
    api.getMarket().then(setMarket, (e) => setError(e.message))
  }, [])

  // Runs one request at a time. Returns true if it worked.
  async function run(request, said) {
    setBusy(true)
    setError('')
    try {
      const next = await request()
      setRound(next)
      setChat((old) => [
        ...(said === undefined ? [] : old),
        ...(said ? [{ who: 'you', text: said }] : []),
        ...(next.reply ? [{ who: 'shopkeeper', text: next.reply }] : []),
      ])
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
    screen = <PickItem items={market.items} busy={busy} onPick={(id) => run(() => api.startRound(id))} />
  } else if (round?.result) {
    screen = <Result round={round} onAgain={() => setRound(null)} />
  } else if (round) {
    screen = (
      <Haggle
        market={market}
        round={round}
        chat={chat}
        busy={busy}
        onSay={(text) => run(() => api.sendLine(round.id, text), text)}
        onAccept={() => run(() => api.acceptPrice(round.id), '')}
        onWalkAway={() => run(() => api.walkAway(round.id), '')}
        onQuit={() => { setRound(null); setError('') }}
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
