import { useState } from 'react'

export default function Haggle({ market, round, chat, busy, onSay, onAccept, onWalkAway, onQuit }) {
  const [text, setText] = useState('')
  const [hint, setHint] = useState(-1)
  const open = round.status === 'open'
  const shown = market.hints[hint]

  async function say(event) {
    event.preventDefault()
    if (await onSay(text.trim())) {
      setText('')
    }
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
            <b>{line.who === 'you' ? 'You' : market.shopkeeper}</b> {line.text}
          </li>
        ))}
      </ol>

      {open ? (
        <form onSubmit={say}>
          <label htmlFor="line">Your line</label>
          <input id="line" value={text} maxLength={300} autoComplete="off" onChange={(e) => setText(e.target.value)} />
          <button disabled={busy || !text.trim()}>Say it</button>
          <button type="button" onClick={() => setHint((hint + 1) % market.hints.length)}>
            {shown ? 'Another hint' : 'Hint'}
          </button>
        </form>
      ) : (
        <p>That is the last offer. Take it or walk away.</p>
      )}

      {open && shown && (
        <p className="hint">
          <strong>{shown.say}</strong>
          <span>{shown.meaning}</span>
          <button type="button" onClick={() => setText(shown.say)}>Use this line</button>
        </p>
      )}

      <div className="actions">
        <button disabled={busy} onClick={onAccept}>Take it for ₹{round.price}</button>
        <button disabled={busy} onClick={onWalkAway}>Walk away</button>
        <button disabled={busy} onClick={onQuit}>Start over</button>
      </div>
    </section>
  )
}
