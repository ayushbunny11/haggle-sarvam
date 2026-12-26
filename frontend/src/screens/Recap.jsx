import Phrase from '../Phrase.jsx'
import { rupees } from '../format.js'

export default function Recap({ round, voice, error, onPlay, onBack, onAgain }) {
  const deal = round.status === 'deal'
  const lines = round.turns.filter((turn) => turn.outcome !== 'deal' || turn.change)

  return (
    <>
      <div className="stage recap">
        <button className="chip" aria-label="Back" onClick={onBack}>‹</button>
        <h1>What you learned</h1>
        <div className="sums">
          <div><small>{deal ? 'You paid' : 'His last price'}</small><b>{rupees(round.price)}</b></div>
          <p>Asked {rupees(round.item.opening)}<br />{deal ? `Saved ${rupees(round.saved)}` : 'No deal'}</p>
        </div>
      </div>
      <div className="body">
        {error}
        {lines.length === 0 && <h2>Try these next time</h2>}
        {lines.map((turn, i) => (
          <Phrase key={i} phrase={turn.shown} onPlay={voice && onPlay}>
            <span className={turn.change < 0 ? 'tag' : 'tag plain'}>
              {turn.change === 0 ? '₹0' : `${turn.change < 0 ? '−' : '+'}${rupees(Math.abs(turn.change))}`}
            </span>
          </Phrase>
        ))}
        {lines.length === 0 && round.hints.slice(0, 3).map((hint) => <Phrase key={hint.tamil} phrase={hint} onPlay={voice && onPlay} />)}
        <button className="primary last" onClick={onAgain}>Play again</button>
      </div>
    </>
  )
}
