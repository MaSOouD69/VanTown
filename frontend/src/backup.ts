import { importLabel, importPin, preview, type Building, type Entrance } from './places'

const format = 'loadmap-vancouver-pins'
const version = 1
export const maxBackupBytes = 5 * 1024 * 1024

// Never stringify stored records. Only copy the fields allowed in a pin backup.
function pin({ id, name, point, source, createdAt, updatedAt }: Building | Entrance) {
  const [longitude, latitude] = point.coordinates
  return { id, name, coordinates: [longitude, latitude], source, createdAt, updatedAt }
}

export function createBackup(all: Building[]) {
  const savedAt = new Date().toISOString()
  const buildings = all.map(b => ({
    ...pin(b), address: b.address, entrances: b.entrances.map(pin),
  }))
  const json = JSON.stringify({ format, version, savedAt, buildings })
  // Guarantee that a file we offer can be read back by this version.
  readBackup(json)
  return json
}

function requireValid(valid: unknown): asserts valid {
  if (!valid) throw new Error('Invalid pin backup')
}

function fields(value: unknown, keys: string[]): asserts value is Record<string, unknown> {
  requireValid(value && typeof value === 'object' && !Array.isArray(value) &&
    Object.keys(value).length === keys.length && keys.every(k => Object.hasOwn(value, k)))
}

function utc(value: unknown) {
  requireValid(typeof value === 'string' && value.length === 24 && Number.isFinite(Date.parse(value)) &&
    new Date(value).toISOString() === value)
  return value
}

export function readBackup(json: string) {
  requireValid(new TextEncoder().encode(json).length <= maxBackupBytes)
  const data: unknown = JSON.parse(json)
  fields(data, ['format', 'version', 'savedAt', 'buildings'])
  requireValid(data.format === format && data.version === version &&
    Array.isArray(data.buildings) && data.buildings.length > 0)
  const seen = new Set<string>()
  const keys = ['id', 'name', 'coordinates', 'source', 'createdAt', 'updatedAt']
  function site(row: Record<string, unknown>): Omit<Entrance, 'notes'> {
    const { coordinates, source } = row
    requireValid(Array.isArray(coordinates) && coordinates.length === 2)
    requireValid(source === 'manual_entry' || source === 'qr_import')
    const createdAt = utc(row.createdAt)
    const updatedAt = utc(row.updatedAt)
    requireValid(updatedAt >= createdAt)
    return {
      ...importPin(row.id, row.name, coordinates[0], coordinates[1], seen),
      source, createdAt, updatedAt,
    }
  }
  const buildings = data.buildings.map((b: unknown): Building => {
    fields(b, [...keys, 'address', 'entrances'])
    requireValid(Array.isArray(b.entrances))
    return {
      ...site(b), address: importLabel(b.address, 160), clients: '',
      entrances: b.entrances.map((door: unknown) => {
        fields(door, keys)
        return { ...site(door), notes: '' }
      }),
    }
  })
  return { savedAt: utc(data.savedAt), buildings }
}

// Validate the entire file before offering a single, additive storage write.
export function planRestore(all: Building[], json: string) {
  const backup = readBackup(json)
  const existing = new Map(all.map(b => [b.id, b]))
  const parents = new Map<string, string>()
  for (const b of all) for (const door of b.entrances) parents.set(door.id, b.id)
  const changes: { building: Building; isNew: boolean; doors: Entrance[] }[] = []
  let skipped = 0
  for (const b of backup.buildings) {
    requireValid(!parents.has(b.id))
    const local = existing.get(b.id)
    const doors = b.entrances.filter(door => {
      const parent = parents.get(door.id)
      requireValid(!existing.has(door.id) && (parent === undefined || parent === b.id))
      return parent === undefined
    })
    skipped += Number(!!local) + b.entrances.length - doors.length
    if (!local || doors.length) {
      changes.push({ building: local ?? b, isNew: !local, doors })
      existing.set(b.id, local ? { ...local, entrances: [...local.entrances, ...doors] } : b)
    }
  }
  return { savedAt: backup.savedAt, changes, skipped, next: [...existing.values()] }
}

export function backupFile(all: Building[]) {
  const stamp = new Date().toISOString().slice(0, 19).replaceAll(':', '-')
  const name = (preview ? 'loadmap-preview-pins-' : 'loadmap-pins-') + stamp + '.json'
  return new File([createBackup(all)], name, { type: 'application/json' })
}

export async function reviewFile(all: Building[], file: File) {
  if (file.size > maxBackupBytes) throw new Error('Backup too large')
  const json = new TextDecoder('utf-8', { fatal: true }).decode(await file.arrayBuffer())
  return planRestore(all, json)
}
