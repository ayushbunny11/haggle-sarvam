export default function PickItem({ goTo }) {
  return (
    <section>
      <h2>Pick an item</h2>
      <button onClick={() => goTo('haggle')}>Start</button>
    </section>
  )
}
