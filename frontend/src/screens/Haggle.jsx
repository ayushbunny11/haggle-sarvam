export default function Haggle({ goTo }) {
  return (
    <section>
      <h2>Bargain</h2>
      <button onClick={() => goTo('result')}>Finish</button>
    </section>
  )
}
