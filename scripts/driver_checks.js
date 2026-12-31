/* Private review history. No change to the research pack or the app directory. */
function driverLog(storage, snapshot, stop) {
  const key = ['loadmap.lm018.v1', snapshot, stop.id, stop.lane.id, stop.post.id].join('.')
  const decisions = {
    witnessed: 'corroborated',
    independent: 'corroborated',
    unclear: 'revisit',
    conflict: 'revisit',
    different: 'aside',
  }
  function requireValid(ok) {
    if (!ok) throw new Error('Invalid check history')
  }
  function validate(log) {
    requireValid(Array.isArray(log))
    let last = null
    const ids = new Set()
    for (const entry of log) {
      requireValid(entry && typeof entry.id === 'string' && !ids.has(entry.id)
        && /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/.test(entry.id)
        && typeof entry.utc === 'string' && new Date(entry.utc).toISOString() === entry.utc)
      ids.add(entry.id)
      if (entry.type === 'check') {
        requireValid(Object.keys(entry).length === 5 && ['onsite','driver'].includes(entry.source)
          && Array.isArray(entry.answers) && entry.answers.length === 4
          && entry.answers.every(x => ['yes','no','unknown'].includes(x)))
      } else {
        requireValid(Object.keys(entry).length === 5 && entry.type === 'review' && last?.type === 'check'
          && last.id === entry.check && typeof entry.reason === 'string' && Object.hasOwn(decisions, entry.reason))
        if (decisions[entry.reason] === 'corroborated') {
          requireValid(last.answers.every(x => x === 'yes')
            && (entry.reason === 'independent' || last.source === 'onsite'))
        }
        if (entry.reason === 'different') requireValid(last.answers.includes('no'))
      }
      last = entry
    }
    return log
  }
  let original = storage.getItem(key)
  const entries = validate(original === null ? [] : JSON.parse(original))
  function save(fields) {
    const entry = {...fields, id: crypto.randomUUID(), utc: new Date().toISOString()}
    const raw = JSON.stringify(validate([...entries, entry]))
    if (storage.getItem(key) !== original) throw new Error('Stale history')
    storage.setItem(key, raw)
    if (storage.getItem(key) !== raw) throw new Error('Write not confirmed')
    entries.push(entry)
    original = raw
  }
  function state() {
    const last = entries.at(-1)
    if (!last) return 'new'
    return last.type === 'check' ? 'pending' : decisions[last.reason]
  }
  return {entries, save, state}
}

if (typeof module !== 'undefined') module.exports = driverLog
