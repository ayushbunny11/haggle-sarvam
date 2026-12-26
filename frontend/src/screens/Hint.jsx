import { useState } from 'react'
import Stage from '../Stage.jsx'
import Phrase from '../Phrase.jsx'

const SHOWN = 3

export default function Hint({ hints, voice, onPlay, onBack, error }) {
  const [from, setFrom] = useState(0)
  const shown = hints.slice(from, from + SHOWN)

  return (
    <>
      <Stage className="short" />
      <div className="body">
        <h2>Try saying this</h2>
        {error}
        {shown.map((hint) => <Phrase key={hint.tamil} phrase={hint} onPlay={voice && onPlay} />)}
        {hints.length > SHOWN && (
          <button className="link" onClick={() => setFrom(from + SHOWN < hints.length ? from + SHOWN : 0)}>Show me others</button>
        )}
        <button className="primary last" onClick={onBack}>Back to the stall</button>
      </div>
    </>
  )
}
