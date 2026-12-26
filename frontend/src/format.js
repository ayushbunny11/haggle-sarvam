export const rupees = (amount) => `₹${amount.toLocaleString('en-IN')}`

// "₹20 off", "₹10 more" or "no discount"
export function changeText(change) {
  if (change === 0) return 'no discount'
  return change < 0 ? `${rupees(-change)} off` : `${rupees(change)} more`
}
