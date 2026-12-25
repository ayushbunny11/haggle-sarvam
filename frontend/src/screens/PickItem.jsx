export default function PickItem({ items, busy, onPick }) {
  return (
    <section>
      <h2>What do you want to buy?</h2>
      <p>Bargain in Tamil. You have 6 turns to reach the target price.</p>
      <ul className="items">
        {items.map((item) => (
          <li key={item.id}>
            <button disabled={busy} onClick={() => onPick(item.id)}>
              <strong>{item.name}</strong>
              <span lang="ta">{item.tamil}</span>
              <span>Asking ₹{item.opening}, target ₹{item.target}</span>
            </button>
          </li>
        ))}
      </ul>
    </section>
  )
}
