export default function Result({ goTo }) {
  return (
    <section>
      <h2>Result</h2>
      <button onClick={() => goTo('pick')}>Play again</button>
    </section>
  )
}
