import { describe, expect, it } from 'vitest'
import { backupFile, createBackup, maxBackupBytes, planRestore, readBackup, reviewFile } from './backup'
import { checkSnapshot, commit, point, readBuildings, type Building } from './places'
import { readTransfer, transferCodes } from './transfer'

// Synthetic pins and in-memory storage only.
function example(n: number): Building {
  const stamp = '2026-01-01T00:00:00.000Z'
  const site = { source: 'manual_entry' as const, createdAt: stamp, updatedAt: stamp }
  return {
    ...site, id: crypto.randomUUID(), name: 'Synthetic Café 測試 ' + n, address: 'Example ' + n,
    clients: 'Private business', point: point(-123.1157123456789, 49.2821 + n / 10000),
    entrances: ['Example A', 'Example B'].map((name, i) => ({
      ...site, id: crypto.randomUUID(), name, notes: 'Private note', point: point(-123.114 + i / 1000, 49.2825),
    })),
  }
}

describe('local pin backups', () => {
  it('reads the downloadable file and rejects damaged UTF-8 and oversized files', async () => {
    const building = example(1)
    const file = backupFile([building])
    expect(file.name).toMatch(/^loadmap-pins-.*\.json$/)
    expect(file.type).toBe('application/json')
    const { next } = await reviewFile([], file)
    expect(next[0].name).toBe(building.name)
    expect((await reviewFile(next, file)).changes).toHaveLength(0)
    const [start, end] = (await file.text()).split(building.name)
    const damaged = new File([start, new Uint8Array([0xff]), end], 'bad.json')
    await expect(reviewFile([], damaged)).rejects.toThrow()
    const oversize = new File([new Uint8Array(maxBackupBytes + 1)], 'big.json')
    await expect(reviewFile([], oversize)).rejects.toThrow(/too large/)
  })

  it('restores an entire directory with exact coordinates, IDs, timestamps and sources', () => {
    const all = Array.from({ length: 20 }, (_, n) => example(n))
    all[0] = readTransfer(new URL(transferCodes(all[0])[0].url).hash)
    all[1].entrances = []
    const plan = planRestore([], createBackup(all))
    expect(plan.changes).toHaveLength(20)
    expect(plan.skipped).toBe(0)
    let raw: string | null = null
    commit({ getItem: () => raw, setItem: (_, data) => { raw = data } }, [], plan.next)
    expect(readBuildings(raw)).toEqual(all.map(b => ({
      ...b, clients: '', entrances: b.entrances.map(e => ({ ...e, notes: '' })),
    })))
  })

  it('allows only pin fields, even with extra nested metadata', () => {
    const b = example(1)
    const json = createBackup([{ ...b, point: Object.assign(b.point, { gps: 'extra' }),
      entrances: b.entrances.map(e => ({ ...e, evidence: 'extra' })) }])
    expect(json).not.toMatch(/Private|extra|gps|evidence|clients|notes/)
    expect(Object.keys(JSON.parse(json)).sort()).toEqual(['buildings', 'format', 'savedAt', 'version'])
  })

  it('adds missing doors and buildings without mutating a local or QR edit, even on repeat', () => {
    const building = example(0)
    const json = createBackup([building, example(1)])
    const scanned = readTransfer(new URL(transferCodes(building)[0].url).hash)
    const local = { ...scanned, name: 'Edited', clients: 'Keep', entrances: [
      { ...scanned.entrances[0], name: 'New label', point: point(-123.118, 49.281), notes: 'Keep' },
    ] }
    const before = JSON.stringify(local)
    const plan = planRestore([local], json)
    expect(JSON.stringify(local)).toBe(before)
    expect(plan.skipped).toBe(2)
    expect(plan.changes.map(c => [c.isNew, c.doors.length])).toEqual([[false, 1], [true, 2]])
    expect(plan.next[0]).toEqual({ ...local, entrances: [...local.entrances, { ...building.entrances[1], notes: '' }] })
    const again = planRestore(plan.next, json)
    expect(again.changes).toHaveLength(0)
    expect(again.next).toEqual(plan.next)
  })

  it('rejects a child assigned to another parent and collisions across pin types', () => {
    const b = example(0)
    const other = example(1)
    for (const conflict of [{ ...other, entrances: b.entrances },
      { ...other, id: b.entrances[0].id }, { ...other, entrances: [{ ...other.entrances[0], id: b.id }] }]) {
      expect(() => planRestore([b], createBackup([conflict]))).toThrow()
    }
  })

  it('rejects the entire file if any record is invalid, duplicated or contains unexpected fields', () => {
    const good = JSON.parse(createBackup([example(0), example(1)]))
    const door = good.buildings[1].entrances[0]
    for (const patch of [{ id: 'bad' }, { id: good.buildings[0].id }, { name: '\u202e' }, { name: '' },
      { coordinates: [49.28, -123.12] }, { coordinates: [-123.11, null] }, { coordinates: [-123.1, 49.2] },
      { source: 'verified' }, { notes: 'private' }, { createdAt: '2026-02-30T00:00:00.000Z' },
      { updatedAt: '2025-01-01T00:00:00.000Z' }]) {
      const file = structuredClone(good)
      file.buildings[1].entrances[0] = { ...door, ...patch }
      expect(() => planRestore([], JSON.stringify(file))).toThrow()
    }
  })

  it('refuses empty, corrupt, oversize, unknown-version or unrelated data', () => {
    const file = JSON.parse(createBackup([example(0)]))
    for (const invalid of ['{', '[]', 'null', 'x'.repeat(maxBackupBytes + 1),
      ...[{ buildings: [] }, { format: 'other' }, { version: 2 }, { savedAt: '' }, { gps: true }]
        .map(patch => JSON.stringify({ ...file, ...patch }))]) {
      expect(() => readBackup(invalid)).toThrow()
    }
    expect(() => createBackup([])).toThrow()
  })

  it('protects a newer tab and keeps existing data on a failed write', () => {
    const local = [example(0)]
    const plan = planRestore(local, createBackup([example(1)]))
    let writes = 0
    const store = { getItem: () => JSON.stringify(local), setItem: () => { writes++; throw new Error('full') } }
    expect(() => checkSnapshot(store, [])).toThrow(/Another tab/)
    expect(() => commit(store, [], plan.next)).toThrow(/Another tab/)
    expect(writes).toBe(0)
    expect(() => commit(store, local, plan.next)).toThrow('full')
    expect(writes).toBe(1)
    expect(readBuildings(store.getItem())).toEqual(local)
  })
})
