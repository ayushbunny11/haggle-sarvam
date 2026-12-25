// Calls to the backend.
async function call(path, body) {
  const response = await fetch(`/api${path}`, body === undefined ? undefined : {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  const data = await response.json().catch(() => null)
  if (!response.ok || !data) {
    const detail = data?.detail
    throw new Error(typeof detail === 'string' ? detail : 'Something went wrong. Please try again.')
  }
  return data
}

export const getMarket = () => call('/market')
export const startRound = (itemId) => call('/rounds', { item_id: itemId })
export const sendLine = (id, text) => call(`/rounds/${id}/turns`, { text })
export const acceptPrice = (id) => call(`/rounds/${id}/accept`, {})
export const walkAway = (id) => call(`/rounds/${id}/walk-away`, {})
