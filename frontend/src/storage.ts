import { readBuildings, storageKey, type Building } from './places'

type Store = Pick<Storage, 'getItem' | 'setItem' | 'removeItem'>
const browserStore = () => window.localStorage
const downloadKey = storageKey + '.downloadRequestedAt'

export const storageWarnings = {
  unavailable: 'Can’t read browser storage. Check site permissions and reload.',
  unreadable: 'Can’t open the saved list. It has been left untouched. Don’t clear site data.',
  readonly: 'Saving is unavailable. Check site storage and free space, then reload. You can still download saved pins.',
  changed: 'This list is out of date. Reload to see the latest saved pins.',
}

export type StorageStatus = 'ready' | keyof typeof storageWarnings
type Directory = { buildings: Building[]; status: StorageStatus }

export function openDirectory(getStore: () => Store = browserStore): Directory {
  let store: Store
  let raw: string | null
  try {
    store = getStore()
    raw = store.getItem(storageKey)
  } catch {
    return { buildings: [], status: 'unavailable' }
  }
  let buildings: Building[]
  try {
    buildings = readBuildings(raw)
  } catch {
    return { buildings: [], status: 'unreadable' }
  }
  // A browser can allow reads while blocking writes. Never probe on the drafts key.
  const probe = storageKey + '.probe.' + Math.random().toString(36).slice(2)
  try {
    if (store.getItem(probe) !== null) return { buildings, status: 'readonly' }
    store.setItem(probe, '1')
    try {
      if (store.getItem(probe) !== '1') return { buildings, status: 'readonly' }
    } finally {
      store.removeItem(probe)
    }
    return { buildings, status: 'ready' }
  } catch {
    return { buildings, status: 'readonly' }
  }
}

// Recheck a resumed tab without replacing edits or an open restore review.
export function directoryStatus(all: Building[], getStore: () => Store = browserStore): StorageStatus {
  const { buildings, status } = openDirectory(getStore)
  if (status === 'unreadable' || status === 'unavailable') return status
  return JSON.stringify(all) === JSON.stringify(buildings) ? status : 'changed'
}

// The browser reports a download request, never whether the user kept the file.
export function recordDownload(store: Pick<Store, 'setItem'>) {
  try {
    store.setItem(downloadKey, new Date().toISOString())
  } catch {
    // A full or read-only store must not prevent downloading existing pins.
  }
}

export function lastDownload(getStore: () => Store = browserStore) {
  try {
    const value = getStore().getItem(downloadKey)
    if (value && new Date(value).toISOString() === value) return new Date(value).toLocaleString()
  } catch {
    // Missing or invalid metadata is independent of the drafts.
  }
}

type Persistence = Partial<Pick<StorageManager, 'persisted' | 'persist'>>
export async function persistence(request: boolean, getManager: () => Persistence | undefined = () => navigator.storage) {
  try {
    const manager = getManager()
    if (!manager?.persisted || !manager.persist) return 'unsupported'
    if (request) return await manager.persist() ? 'persistent' : 'declined'
    return await manager.persisted() ? 'persistent' : 'standard'
  } catch {
    return 'unavailable'
  }
}
