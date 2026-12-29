import { useEffect, useRef, useState } from 'react'
import Stage from '../Stage.jsx'
import Phrase from '../Phrase.jsx'
import { changeText, rupees } from '../format.js'

function Bubble({ who, line }) {
  return (
    <div className={`bubble ${who}`}>
      {line.tamil && <span lang="ta">{line.tamil}</span>}
      {line.say !== line.tamil && <span className={line.tamil ? 'say' : 'only'}>{line.say}</span>}
      {line.meaning && line.meaning !== line.say && <small>{line.meaning}</small>}
    </div>
  )
}

export default function Haggle({ market, round, busy, error, mic, talking, onSpeak, onType, onReplay, onPlay, onHint, onError, onQuiet, onAccept, onWalkAway }) {
  const [text, setText] = useState('')
  const [typing, setTyping] = useState(!market.voice || !mic.ready)
  const [leaving, setLeaving] = useState(false)
  const end = useRef(null)
  const open = round.status === 'open'
  const last = round.turns.at(-1)
  const mood = last && ['rude', 'lowball'].includes(last.outcome) ? 'angry' : 'happy'
  const turn = Math.min(round.turn + 1, round.max_turns)

  // Listen whenever it is the player's turn to talk.
  const listening = mic.ready && open && !busy && !talking && !typing && !leaving && !mic.muted
  const { listen } = mic
  const speak = useRef(onSpeak)
  speak.current = onSpeak
  useEffect(() => (listening ? listen((audio) => speak.current(audio)) : undefined), [listening, listen])

  useEffect(() => {
    end.current?.scrollIntoView({ block: 'end' })
  }, [round.turns.length, busy, error])

  async function tapMic() {
    if (!mic.ready) {
      const problem = await mic.open()
      onError(problem)
      if (problem) return
    } else if (talking) {
      onQuiet() // cut in
    } else if (!typing) {
      mic.setMuted(!mic.muted)
      return
    }
    setTyping(false)
    mic.setMuted(false)
  }

  function status() {
    if (busy) return `${market.shopkeeper} is thinking…`
    if (talking) return `${market.shopkeeper} is talking. Tap to cut in`
    if (typing) return market.voice ? 'Tap the mic to talk instead' : ''
    if (mic.muted) return 'Mic is off. Tap to talk'
    return mic.hearing ? 'I hear you…' : 'Listening. Just talk'
  }

  async function type(event) {
    event.preventDefault()
    if (await onType(text.trim())) setText('')
  }

  return (
    <>
      <Stage mood={mood} className="bargain">
        <div className="bar">
          <button className="chip" aria-label="Leave the stall" disabled={busy} onClick={() => setLeaving(true)}>‹</button>
          <span>{open ? `Turn ${turn} of ${round.max_turns}` : 'Last offer'}</span>
          <button className="chip" disabled={busy} onClick={onAccept}>Deal {rupees(round.price)}</button>
        </div>
        <div className="steps" aria-hidden="true">
          {Array.from({ length: round.max_turns }, (_, i) => <i key={i} className={i < turn ? 'done' : ''} />)}
        </div>
        <div className="price" aria-live="polite">
          <small>Price now</small>
          <b>{rupees(round.price)}</b>
          <small>Target {rupees(round.item.target)}</small>
        </div>
      </Stage>

      <div className="chat">
        <Bubble who="him" line={round.greeting} />
        {round.turns.map((t, i) => (
          <div key={i} className="exchange">
            <Bubble who="me" line={t.shown} />
            {t.outcome !== 'deal' && <span className="tag">{t.label} · {t.free ? 'free' : changeText(t.change)}</span>}
            <Bubble who="him" line={t.reply} />
            {open && t === last && t.teach && (
              <div className="teach">
                <small>Say it in Tamil</small>
                <Phrase phrase={t.teach} onPlay={market.voice && onPlay} />
              </div>
            )}
          </div>
        ))}
        {error}
        <div ref={end} />
      </div>

      {leaving ? (
        <div className="dock sheet">
          <b>Leave without a deal?</b>
          <div className="pair">
            <button onClick={() => setLeaving(false)}>Stay</button>
            <button className="primary" onClick={onWalkAway}>Walk away</button>
          </div>
        </div>
      ) : open ? (
        <div className="dock">
          <p className="status" role="status">
            {status()}
          </p>
          <div className="controls">
            <button disabled={busy} onClick={onHint}>Hint</button>
            {market.voice && (
              <button
                className={`mic ${listening ? 'on' : ''} ${mic.hearing ? 'hearing' : ''}`}
                disabled={busy}
                aria-label={talking ? 'Cut in' : listening ? 'Turn the mic off' : 'Turn the mic on'}
                onClick={tapMic}
              >
                <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" aria-hidden="true">
                  <rect x="9" y="3" width="6" height="11" rx="3" /><path d="M5 11a7 7 0 0 0 14 0M12 18v3" />
                  {!listening && !talking && !busy && <path d="M4 4l16 16" />}
                </svg>
              </button>
            )}
            {market.voice && <button disabled={busy} onClick={onReplay}>Replay</button>}
          </div>
          {typing ? (
            <form onSubmit={type}>
              <input aria-label="Type your line" placeholder="Type your line" value={text} maxLength={300} autoComplete="off" onChange={(e) => setText(e.target.value)} />
              <button className="primary" disabled={busy || !text.trim()}>Send</button>
            </form>
          ) : (
            <button className="link" disabled={busy} onClick={() => setTyping(true)}>Type instead</button>
          )}
        </div>
      ) : (
        <div className="dock sheet">
          <b>That is his last offer.</b>
          <div className="pair">
            <button disabled={busy} onClick={onWalkAway}>Walk away</button>
            <button className="primary" disabled={busy} onClick={onAccept}>Deal {rupees(round.price)}</button>
          </div>
        </div>
      )}
    </>
  )
}
