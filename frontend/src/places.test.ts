import { describe, expect, it } from 'vitest'
import { commit, matches, point, readBuildings, removePlace, type Building } from './places'

// Only synthetic places in an in-memory store. No browser storage, tiles or City data.
const stamp = '2026-01-01T00:00:00.000Z'
const site = { createdAt: stamp, updatedAt: stamp, source: 'manual_entry' as const }
const building: Building = {
  ...site, id: 'synthetic-site', name: 'Synthetic tower', address: 'Test street', clients: 'Sample client',
  point: point(10, 20),
  entrances: [
    { ...site, id: 'door-one', name: 'First door', point: point(10.01, 20.01), notes: 'Test note' },
    { ...site, id: 'door-two', name: 'Second door', point: point(10.02, 20.02), notes: '' },
  ],
}

describe('manual directory', () => {
  it('persists distinct entrance points and prevents stale writes from a second tab', () => {
    let raw: string | null = null
    const store = { getItem: () => raw, setItem: (_: string, data: string) => { raw = data } }
    commit(store, [], [building])
    const saved = readBuildings(raw)
    expect(saved[0].entrances.map(e => e.point.coordinates)).toEqual([[10.01, 20.01], [10.02, 20.02]])
    expect(() => commit(store, [], [])).toThrow(/Another tab/)
    expect(readBuildings(raw)).toEqual([building])
  })

  it('finds a building by client, address or entrance label without indexing notes', () => {
    expect(matches(building, 'CLIENT  tower')).toBe(true)
    expect(matches(building, 'street')).toBe(true)
    expect(matches(building, 'second')).toBe(true)
    expect(matches(building, 'note')).toBe(false)
  })

  it('protects the parent and removes only the selected entrance', () => {
    const picked = { building: building.id }
    expect(() => removePlace([building], picked)).toThrow(/entrances/)
    const first = removePlace([building], { ...picked, entrance: 'door-one' })
    expect(first[0].entrances).toEqual([building.entrances[1]])
    const empty = removePlace(first, { ...picked, entrance: 'door-two' })
    expect(removePlace(empty, picked)).toEqual([])
  })

  it('refuses broken storage, invalid latitude and conflicting keys without replacing the data', () => {
    for (const raw of ['{', JSON.stringify([{ ...building, point: point(1, 110) }]),
      JSON.stringify([building, building])]) {
      let written = false
      const store = { getItem: () => raw, setItem: () => { written = true } }
      expect(() => commit(store, [], [])).toThrow()
      expect(written).toBe(false)
    }
  })
})
