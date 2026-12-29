// A phrase in all three forms, with a button to hear it.
export default function Phrase({ phrase, onPlay, children }) {
  return (
    <div className="card phrase">
      {onPlay && phrase.tamil && (
        <button className="play" aria-label={`Listen to ${phrase.say}`} onClick={() => onPlay(phrase.tamil)}>
          <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M3 2l11 6-11 6z" fill="currentColor" /></svg>
        </button>
      )}
      <div>
        <b>{phrase.say}</b>
        {phrase.tamil && phrase.tamil !== phrase.say && <span lang="ta">{phrase.tamil}</span>}
        {phrase.meaning && phrase.meaning !== phrase.say && <small>{phrase.meaning}</small>}
      </div>
      {children}
    </div>
  )
}
