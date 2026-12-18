function impact(quantity, mode) {
  if (!Number.isSafeInteger(quantity) || quantity <= 0 || !['Air','Sea'].includes(mode))
    throw new Error('Enter whole pieces and choose a transport mode.')
  const cartons = Math.ceil(quantity / 20)
  const shortage = Math.max(0, quantity - 1000)
  const holds = []
  if (quantity !== 1000) {
    holds.push(['Procurement', shortage ? 'Confirm ' + shortage + ' more pieces.' : 'Recheck supplier allocation.'])
    holds.push(['Documentation', 'Review packing and invoice quantities.'])
  }
  if (mode !== 'Sea') holds.push(['Logistics', 'Replace the sea-only term and freight estimate. Check route, booking and dates.'])
  if (holds.length) holds.push(['Export manager', 'Review new costs and approve a revised quote before issue.'])
  return {cartons, shortage, holds}
}
if (typeof module !== 'undefined') module.exports = impact
