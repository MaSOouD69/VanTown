import { describe, expect, it, vi } from 'vitest'
import { backupFile, reviewFile } from './backup'
import { commit, point, storageKey, type Building } from './places'
import { directoryStatus, lastDownload, openDirectory, persistence, recordDownload } from './storage'

// Synthetic directory in memory. Each open simulates a fresh instance of the app.
const site = {
  source: 'manual_entry' as const, createdAt: '2026-01-01T00:00:00.000Z',
  updatedAt: '2026-01-01T00:00:00.000Z', point: point(-123.115, 49.282),
}
const pin: Building = {
  ...site, id: crypto.randomUUID(), name: 'Synthetic tower', address: '', clients: 'Private business',
  entrances: [{ ...site, id: crypto.randomUUID(), name: 'Example door', notes: 'Private note' }],
}

function memory() {
  const data = new Map<string, string>()
  const store = {
    getItem(key: string) { return data.get(key) ?? null },
    setItem(key: string, value: string) { data.set(key, value) },
    removeItem(key: string) { data.delete(key) },
  }
  return { data, store, open: () => store }
}

function denied(): never { throw new Error('Denied') }

describe('browser storage', () => {
  it('reopens saved buildings and doors without leaving probe data or touching another directory', () => {
    const { data, store, open } = memory()
    data.set('loadmap.vancouver.preview.drafts.v1', 'separate')
    expect(openDirectory(open)).toEqual({ status: 'ready', buildings: [] })
    commit(store, [], [pin])
    expect(openDirectory(open)).toEqual({ status: 'ready', buildings: [pin] })
    expect([...data.values()]).toEqual(['separate', JSON.stringify([pin])])
  })

  it('distinguishes inaccessible storage from malformed drafts and preserves both', () => {
    expect(openDirectory(denied).status).toBe('unavailable')
    const { data, open, store } = memory()
    expect(openDirectory(() => ({ ...store, getItem: denied })).status).toBe('unavailable')
    data.set(storageKey, '{')
    const write = vi.spyOn(store, 'setItem')
    expect(openDirectory(open).status).toBe('unreadable')
    expect(write).not.toHaveBeenCalled()
    expect(data.get(storageKey)).toBe('{')
  })

  it('allows export of readable drafts when the browser refuses writes', async () => {
    const { data, store } = memory()
    data.set(storageKey, JSON.stringify([pin]))
    const result = openDirectory(() => ({ ...store, setItem: denied }))
    expect(result.status).toBe('readonly')
    const plan = await reviewFile([], backupFile(result.buildings))
    expect(plan.next[0].entrances[0].id).toBe(pin.entrances[0].id)
    expect(plan.next[0].clients).toBe('')
    expect(data.get(storageKey)).toBe(JSON.stringify([pin]))
  })

  it('does not report success when writes are silently ignored', () => {
    const { store } = memory()
    const ignored = { ...store, setItem() {} }
    expect(openDirectory(() => ignored).status).toBe('readonly')
    expect(() => commit(ignored, [], [pin])).toThrow(/verify/)
  })

  it('detects stale, cleared or corrupt storage on resume without replacing changes', () => {
    const { data, open, store } = memory()
    commit(store, [], [pin])
    expect(directoryStatus([pin], open)).toBe('ready')
    expect(directoryStatus([], open)).toBe('changed')
    expect(directoryStatus([{ ...pin, name: 'Earlier' }], open)).toBe('changed')
    expect(data.get(storageKey)).toBe(JSON.stringify([pin]))
    data.delete(storageKey)
    expect(directoryStatus([pin], open)).toBe('changed')
    expect(data.size).toBe(0)
    data.set(storageKey, 'bad data')
    expect(directoryStatus([pin], open)).toBe('unreadable')
    expect(directoryStatus([pin], denied)).toBe('unavailable')
  })

  it('keeps only a download request time separate from pins and tolerates missing metadata', () => {
    const { data, open, store } = memory()
    expect(lastDownload(open)).toBeUndefined()
    recordDownload(store)
    expect(data.size).toBe(1)
    const [[key, value]] = data
    expect(key.startsWith(storageKey + '.')).toBe(true)
    expect(new Date(value).toISOString()).toBe(value)
    expect(lastDownload(open)).toBeTruthy()
    expect(openDirectory(open).buildings).toEqual([])
    data.set(key, 'invalid')
    expect(lastDownload(open)).toBeUndefined()
    expect(lastDownload(denied)).toBeUndefined()
    expect(() => recordDownload({ setItem: denied })).not.toThrow()
  })

  it('only requests persistence explicitly and reflects the browser decision', async () => {
    const manager = { persisted: async () => false, persist: vi.fn(async () => true) }
    expect(await persistence(false, () => manager)).toBe('standard')
    expect(manager.persist).not.toHaveBeenCalled()
    expect(await persistence(true, () => manager)).toBe('persistent')
    manager.persist.mockResolvedValue(false)
    expect(await persistence(true, () => manager)).toBe('declined')
    expect(await persistence(false, () => ({ ...manager, persisted: async () => true }))).toBe('persistent')
  })

  it('handles missing or blocked storage manager APIs', async () => {
    expect(await persistence(false, () => undefined)).toBe('unsupported')
    expect(await persistence(false, denied)).toBe('unavailable')
    expect(await persistence(true, () => ({ persisted: async () => false, persist: denied }))).toBe('unavailable')
  })
})
