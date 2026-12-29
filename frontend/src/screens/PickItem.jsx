import { useState } from 'react'
import Stage from '../Stage.jsx'
import { rupees } from '../format.js'

export default function PickItem({ market, busy, error, onStart }) {
  const [picked, setPicked] = useState(market.items[0].id)

  return (
    <>
      <Stage className="pick">
        <div className="bar">
          <span className="brand"><img src="/logo.svg" alt="" width="36" height="36" />haggle</span>
          <span className="chip">{market.language}</span>
        </div>
        <h1>Talk the price<br /><b>down.</b></h1>
      </Stage>
      <div className="body">
        {error}
        <div className="items" role="group" aria-label="Pick an item">
          {market.items.map((item) => (
            <button key={item.id} className="card item" aria-pressed={item.id === picked} disabled={busy} onClick={() => setPicked(item.id)}>
              <span className="letter" aria-hidden="true">{item.name[0]}</span>
              <span className="name"><b>{item.name}</b><small>Target {rupees(item.target)}</small></span>
              <span className="cost">{rupees(item.opening)}</span>
            </button>
          ))}
        </div>
        <button className="primary last" disabled={busy} onClick={() => onStart(picked)}>
          {busy ? `Calling ${market.shopkeeper}…` : 'Start haggling'}
        </button>
      </div>
    </>
  )
}
