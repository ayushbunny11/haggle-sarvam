import { useState } from 'react'
import Stage from '../Stage.jsx'
import { rupees } from '../format.js'

export default function Result({ round, onRecap, onAgain }) {
  const [shared, setShared] = useState('')
  const { won, price, saved, item } = round
  const deal = round.status === 'deal'
  const over = price - item.target

  async function share() {
    const text = `I bargained ${item.name.toLowerCase()} from ${rupees(item.opening)} to ${rupees(price)} in Tamil on Haggle!`
    const url = window.location.origin
    try {
      if (navigator.share) return await navigator.share({ title: 'Haggle', text, url })
      await navigator.clipboard.writeText(`${text} ${url}`)
      setShared('Copied, ready to paste')
    } catch (error) {
      if (error.name !== 'AbortError') setShared('Sharing did not work here')
    }
  }

  return (
    <>
      <Stage mood={deal ? 'happy' : 'angry'} className="result">
        <h1>{won ? 'You won!' : deal ? 'Deal, but he won' : 'You walked away'}</h1>
        <div className="big">{rupees(price)}</div>
        <p>
          {won && `You saved ${rupees(saved)} · target ${rupees(item.target)}`}
          {deal && !won && `${rupees(over)} above your ${rupees(item.target)} target`}
          {!deal && `His last price · target ${rupees(item.target)}`}
        </p>
      </Stage>
      <div className="body">
        <div className="card list">
          <h2>Use these next time</h2>
          {round.hints.slice(0, 3).map((hint) => (
            <div key={hint.tamil}><b>{hint.say}</b><span>{hint.meaning}</span></div>
          ))}
          <button className="link" onClick={onRecap}>See full recap ›</button>
        </div>
        {won && <button className="primary last" onClick={share}>{shared || 'Share my deal'}</button>}
        <button className={won ? 'secondary' : 'primary last'} onClick={onAgain}>Haggle again</button>
      </div>
    </>
  )
}
