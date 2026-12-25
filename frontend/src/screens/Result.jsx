export default function Result({ round, last, onAgain }) {
  const { won, saved, phrases } = round.result
  const deal = round.status === 'deal'
  const savedText = saved > 0 ? `You saved ₹${saved}.` : 'You saved nothing this time.'

  return (
    <section>
      <h2>{won ? 'You won!' : deal ? 'Deal, but not a great one' : 'You walked away'}</h2>
      <p>
        {deal
          ? `Final price ₹${round.price}, target ₹${round.item.target}. ${savedText}`
          : `The last price was ₹${round.price}. No deal, so no score.`}
      </p>
      {deal && last?.who === 'shopkeeper' && <p className="hint"><strong>{last.say}</strong><span>{last.meaning}</span></p>}
      <h3>Try these next time</h3>
      <ul className="phrases">
        {phrases.map((phrase) => (
          <li key={phrase.say}>
            <strong>{phrase.say}</strong>
            <span lang="ta">{phrase.tamil}</span>
            <span>{phrase.meaning}</span>
          </li>
        ))}
      </ul>
      <button onClick={onAgain}>Play again</button>
    </section>
  )
}
