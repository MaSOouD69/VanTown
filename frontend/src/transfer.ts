import { mapExtent, point, preview, type Building, type Entrance } from './places'

// The version query refreshes the original pilot. Only the fragment carries data.
const page = preview
  ? 'https://masooud69.github.io/VanTown/preview/?v=11'
  : 'https://masooud69.github.io/VanTown/?v=11'
export const transferPrefix = '#pin1='
const maxUrlLength = 1900

function pin(site: Building | Entrance) {
  const [lng, lat] = site.point.coordinates
  return [site.id, site.name, lng, lat]
}

function link(building: Building, doors: Entrance[]) {
  // Never stringify a stored object. Clients, notes and extra fields stay local.
  const data = JSON.stringify([pin(building), building.address, doors.map(pin)])
  const bytes = new TextEncoder().encode(data)
  const encoded = btoa(String.fromCharCode(...bytes)).replaceAll('+', '-').replaceAll('/', '_').replace(/=+$/, '')
  return page + transferPrefix + encoded
}

export function transferCodes(building: Building) {
  const codes: { url: string; doors: Entrance[] }[] = []
  let doors: Entrance[] = []
  // Each code stands alone. Split unusually large groups so the QR stays readable.
  for (const door of building.entrances) {
    if (doors.length && link(building, [...doors, door]).length > 590) {
      codes.push({ url: link(building, doors), doors })
      doors = []
    }
    doors.push(door)
  }
  codes.push({ url: link(building, doors), doors })
  return codes
}

function check(ok: unknown): asserts ok {
  if (!ok) throw new Error('Invalid building transfer')
}

function label(value: unknown, limit: number) {
  check(typeof value === 'string' && value.length <= limit && !/[\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]/u.test(value))
  return value.trim()
}

export function readTransfer(hash: string): Building {
  check(hash.startsWith(transferPrefix) && hash.length + page.length <= maxUrlLength)
  const encoded = hash.slice(transferPrefix.length)
  check(/^[A-Za-z0-9_-]+$/.test(encoded))
  const raw = atob(encoded.replaceAll('-', '+').replaceAll('_', '/'))
  const bytes = Uint8Array.from(raw, char => char.charCodeAt(0))
  const data: unknown = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes))
  check(Array.isArray(data) && data.length === 3 && Array.isArray(data[2]))
  const seen = new Set<string>()
  const now = new Date().toISOString()
  function site(row: unknown) {
    check(Array.isArray(row) && row.length === 4)
    const [id, text, lng, lat] = row
    check(typeof id === 'string' && /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(id))
    check(!seen.has(id))
    seen.add(id)
    const name = label(text, 100)
    check(name && Number.isFinite(lng) && lng >= mapExtent.west && lng <= mapExtent.east &&
      Number.isFinite(lat) && lat >= mapExtent.south && lat <= mapExtent.north)
    return { id, name, point: point(lng, lat), source: 'qr_import' as const, createdAt: now, updatedAt: now }
  }
  return {
    ...site(data[0]), address: label(data[1], 160), clients: '',
    entrances: data[2].map((row: unknown) => ({ ...site(row), notes: '' })),
  }
}

// Preserve all existing fields, even when the sending device edited a pin.
export function planTransfer(all: Building[], incoming: Building) {
  const existing = all.find(b => b.id === incoming.id)
  const known = new Set(existing?.entrances.map(door => door.id))
  const added = incoming.entrances.filter(door => !known.has(door.id))
  const used = new Set(all.flatMap(b => [b.id, ...b.entrances.map(e => e.id)]))
  check((existing || !used.has(incoming.id)) && added.every(door => !used.has(door.id)))
  if (!existing) return { next: [...all, incoming], existing, added }
  if (!added.length) return { next: all, existing, added }
  check(existing.name === incoming.name && existing.address === incoming.address &&
    existing.point.coordinates.every((n, i) => n === incoming.point.coordinates[i]))
  const next = all.map(b => b === existing ? { ...b, entrances: [...b.entrances, ...added] } : b)
  return { next, existing, added }
}
