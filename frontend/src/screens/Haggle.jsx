import { useState } from 'react'
import { useRecorder } from '../useRecorder.js'

export default function Haggle({ market, round, chat, busy, onSpeak, onType, onPlay, onError, onAccept, onWalkAway, onQuit }) {
  const [text, setText] = useState('')
  const [hint, setHint] = useState(-1)
  const { recording, start, stop } = useRecorder(onSpeak, onError)
  const open = round.status === 'open'
  const shown = market.hints[hint]

  function talk() {
    if (recording) return stop()
    onError('')
    onPlay(null) // so the mic does not hear the shopkeeper
    start()
  }

  async function type(event) {
    event.preventDefault()
    if (await onType(text.trim())) setText('')
  }

  return (
    <section>
      <h2>{round.item.name}</h2>
      <dl className="prices">
        <div><dt>Price now</dt><dd>₹{round.price}</dd></div>
        <div><dt>Target</dt><dd>₹{round.item.target}</dd></div>
        <div><dt>Turns left</dt><dd>{round.turns_left}</dd></div>
      </dl>

      <ol className="chat" aria-live="polite">
        {chat.map((line, i) => (
          <li key={i} className={line.who}>
            <b>{line.who === 'you' ? 'You' : market.shopkeeper}</b>
            {line.say ?? line.tamil}
            {line.meaning && <small>{line.meaning}</small>}
            {line.audio && <button type="button" disabled={recording} onClick={() => onPlay(line.audio)}>Listen again</button>}
          </li>
        ))}
        {busy && <li className="shopkeeper">{market.shopkeeper} is thinking…</li>}
      </ol>

      {open ? (
        <>
          <div className="actions">
            {market.voice && (
              <button className={recording ? 'mic recording' : 'mic'} disabled={busy} onClick={talk}>
                {recording ? 'Stop and send' : 'Tap to speak'}
              </button>
            )}
            <button type="button" onClick={() => setHint((hint + 1) % market.hints.length)}>
              {shown ? 'Another hint' : 'Hint'}
            </button>
          </div>
          {shown && (
            <p className="hint">
              {market.voice ? 'Read this aloud:' : 'Type this:'}
              <strong>{shown.say}</strong>
              <span>{shown.meaning}</span>
            </p>
          )}
          <form onSubmit={type}>
            <label htmlFor="line">{market.voice ? 'Or type your line' : 'Type your line'}</label>
            <input id="line" value={text} maxLength={300} autoComplete="off" onChange={(e) => setText(e.target.value)} />
            <button disabled={busy || recording || !text.trim()}>Send</button>
          </form>
        </>
      ) : (
        <p>That is the last offer. Take it or walk away.</p>
      )}

      <div className="actions">
        <button disabled={busy || recording} onClick={onAccept}>Take it for ₹{round.price}</button>
        <button disabled={busy || recording} onClick={onWalkAway}>Walk away</button>
        <button disabled={busy || recording} onClick={onQuit}>Start over</button>
      </div>
    </section>
  )
}
