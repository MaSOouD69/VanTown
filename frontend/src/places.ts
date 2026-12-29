export type Point = { type: 'Point'; coordinates: [longitude: number, latitude: number] }
type Site = {
  id: string
  name: string
  point: Point
  source: 'manual_entry' | 'qr_import'
  createdAt: string
  updatedAt: string
}

export type Entrance = Site & { notes: string }
export type Building = Site & { address: string; clients: string; entrances: Entrance[] }
export type Picked = { building: string; entrance?: string }

// The two Pages paths share an origin. Never read the stable key in the preview.
export const preview = import.meta.env.MODE === 'preview'
export const storageKey = preview ? 'loadmap.vancouver.preview.drafts.v1' : 'loadmap.vancouver.drafts.v1'
export const mapExtent = { south: 49.22, west: -123.24, north: 49.34, east: -123 }

export function point(lng: number, lat: number): Point {
  return { type: 'Point', coordinates: [lng, lat] }
}

// Both QR codes and backup files can come from outside the app.
export function importLabel(value: unknown, limit: number) {
  if (typeof value !== 'string' || value.length > limit ||
      /[\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]/u.test(value)) throw new Error('Invalid label')
  return value.trim()
}

export function importPin(id: unknown, text: unknown, lng: unknown, lat: unknown, seen: Set<string>) {
  const name = importLabel(text, 100)
  if (!name || typeof id !== 'string' || !/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(id) ||
      seen.has(id) || typeof lng !== 'number' || !Number.isFinite(lng) || lng < mapExtent.west || lng > mapExtent.east ||
      typeof lat !== 'number' || !Number.isFinite(lat) || lat < mapExtent.south || lat > mapExtent.north) {
    throw new Error('Invalid pin')
  }
  seen.add(id)
  return { id, name, point: point(lng, lat) }
}

// Only read local drafts in our own format. Never replace unreadable data with an empty list.
function validSite(value: unknown): value is Site {
  const site = value as Site | null
  const xy = site?.point?.coordinates
  return !!site && typeof site.id === 'string' && site.id.length > 0 &&
    (site.source === 'manual_entry' || site.source === 'qr_import') &&
    typeof site.name === 'string' && !!site.name.trim() &&
    typeof site.createdAt === 'string' && Number.isFinite(Date.parse(site.createdAt)) &&
    typeof site.updatedAt === 'string' && Number.isFinite(Date.parse(site.updatedAt)) &&
    site.point?.type === 'Point' && Array.isArray(xy) && xy.length === 2 &&
    xy.every(Number.isFinite) && Math.abs(xy[0]) <= 180 && Math.abs(xy[1]) <= 85.051129
}

export function readBuildings(raw: string | null): Building[] {
  if (raw === null) return []
  const data: Building[] = JSON.parse(raw)
  const seen = new Set<string>()
  function valid(item: unknown) {
    if (!validSite(item) || seen.has(item.id)) return false
    seen.add(item.id)
    return true
  }
  if (!Array.isArray(data) || !data.every(b => valid(b) &&
    typeof b.address === 'string' && typeof b.clients === 'string' &&
    Array.isArray(b.entrances) && b.entrances.every((e: Entrance) => valid(e) && typeof e.notes === 'string'))) {
    throw new Error('Unexpected local draft format')
  }
  return data
}

type BrowserStore = Pick<Storage, 'getItem' | 'setItem'>

export function checkSnapshot(store: Pick<BrowserStore, 'getItem'>, previous: Building[]) {
  const current = readBuildings(store.getItem(storageKey))
  if (JSON.stringify(current) !== JSON.stringify(previous)) {
    throw new Error('Another tab changed the map. Reload before saving.')
  }
}

export function commit(store: BrowserStore, previous: Building[], next: Building[]) {
  checkSnapshot(store, previous)
  const raw = JSON.stringify(next)
  readBuildings(raw)
  store.setItem(storageKey, raw)
  if (store.getItem(storageKey) !== raw) {
    throw new Error('Couldn’t verify the save. Keep this tab open and check browser storage.')
  }
}

export function removePlace(all: Building[], picked: Picked) {
  const building = all.find(b => b.id === picked.building)
  if (!building) throw new Error('Building no longer exists.')
  if (!picked.entrance) {
    if (building.entrances.length) throw new Error('Remove its entrances first.')
    return all.filter(b => b !== building)
  }
  return all.map(b => b !== building ? b :
    { ...b, entrances: b.entrances.filter(e => e.id !== picked.entrance) })
}

export function matches(b: Building, query: string) {
  const search = [b.name, b.address, b.clients, ...b.entrances.map(e => e.name)].join(' ').toLowerCase()
  return query.trim().toLowerCase().split(/\s+/).every(term => search.includes(term))
}
