import { describe, expect, it } from 'vitest'
import { commit, point, readBuildings, type Building } from './places'
import { planTransfer, readTransfer, transferCodes, transferPrefix } from './transfer'

// Synthetic pins in the display bounds. Never use browser storage or a network.
const stamp = '2026-01-01T00:00:00.000Z'
const common = { source: 'manual_entry' as const, createdAt: stamp, updatedAt: stamp }
const building: Building = {
  ...common, id: crypto.randomUUID(), name: 'Synthetic 測試 · Café', address: 'Test & #2',
  clients: 'Client secret', point: point(-123.1158123456789, 49.2821),
  entrances: ['Back door', 'Porte côté ouest'].map((name, i) => ({
    ...common, id: crypto.randomUUID(), name, notes: 'Notes secret',
    point: point(-123.115 + i / 1000, 49.2825),
  })),
}

const scan = (b: Building) => readTransfer(new URL(transferCodes(b)[0].url).hash)

describe('building transfer', () => {
  it('carries only allowlisted fields in the fragment of the hosted HTTPS URL', () => {
    const withExtra = { ...building, evidence: 'Private file', point: { ...building.point, details: 'Hidden' } }
    const url = new URL(transferCodes(withExtra)[0].url)
    const hash = url.hash
    url.hash = ''
    expect(url.href).toBe('https://masooud69.github.io/VanTown/?v=11')
    const encoded = hash.slice(transferPrefix.length).replaceAll('-', '+').replaceAll('_', '/')
    const raw = new TextDecoder().decode(Uint8Array.from(atob(encoded), c => c.charCodeAt(0)))
    expect(JSON.parse(raw)).toEqual([
      [building.id, building.name, ...building.point.coordinates], building.address,
      building.entrances.map(e => [e.id, e.name, ...e.point.coordinates]),
    ])
  })

  it('preserves Unicode and exact geometry in an independent, reloadable draft', () => {
    const copy = scan(building)
    const { next } = planTransfer([], copy)
    let raw: string | null = null
    commit({ getItem: () => raw, setItem: (_, text) => { raw = text } }, [], next)
    const [saved] = readBuildings(raw)
    expect(saved).toMatchObject({
      name: building.name, address: building.address, id: building.id, point: building.point,
      source: 'qr_import', clients: '', entrances: building.entrances.map(e => ({
        id: e.id, point: e.point, name: e.name, source: 'qr_import', notes: '',
      })),
    })
  })

  it('accepts a building without doors and adds only missing entrances on rescan', () => {
    const original = { ...building, entrances: [] }
    expect(scan(original).entrances).toEqual([])
    const local = { ...building, entrances: [{ ...building.entrances[0], name: 'Local edit' }] }
    const plan = planTransfer([local], scan(building))
    expect(plan.added).toHaveLength(1)
    expect(plan.next[0].clients).toBe(local.clients)
    expect(plan.next[0].entrances[0]).toEqual(local.entrances[0])
    expect(plan.next[0].entrances[1].notes).toBe('')
    expect(planTransfer(plan.next, scan(building)).next).toBe(plan.next)
    expect(local.entrances).toHaveLength(1)
  })

  it('can scan multi-code groups out of order without losing entrances', () => {
    const many = Array.from({ length: 24 }, (_, i) => ({
      ...building.entrances[0], id: crypto.randomUUID(), name: 'Synthetic entrance ' + i,
    }))
    const parts = transferCodes({ ...building, entrances: many })
    expect(parts.length).toBeGreaterThan(1)
    let all: Building[] = []
    for (const part of parts.reverse()) {
      const copy = readTransfer(new URL(part.url).hash)
      all = planTransfer(all, copy).next
      all = planTransfer(all, copy).next
    }
    expect(all).toHaveLength(1)
    expect(all[0].entrances.map(e => e.id).sort()).toEqual(many.map(e => e.id).sort())
  })

  it('refuses mismatched parents, cross-building ID collisions and repeated IDs', () => {
    expect(() => planTransfer([{ ...building, address: 'Other', entrances: [] }], scan(building))).toThrow()
    expect(() => planTransfer([{ ...building, id: crypto.randomUUID() }], scan(building))).toThrow()
    expect(() => scan({ ...building, entrances: [...building.entrances, building.entrances[0]] })).toThrow()
  })

  it('rejects bad coordinates, labels, IDs, extra fields, broken and oversized links', () => {
    for (const bad of [{ point: point(49, -123) }, { point: point(0, 0) }, { id: 'bad' },
      { name: ' ' }, { name: 'ok\u0000' }, { address: 'x'.repeat(161) }]) {
      expect(() => scan({ ...building, ...bad })).toThrow()
    }
    const pin = [building.id, 'Test', ...building.point.coordinates]
    for (const invalid of ['#pin2=abc', '#pin1=%', '#pin1=' + 'a'.repeat(2500),
      transferPrefix + btoa(JSON.stringify([pin, '', [], { clients: 'Injected' }]))]) {
      expect(() => readTransfer(invalid)).toThrow()
    }
  })
})
