import { useEffect, useState } from 'react'
import { divIcon, latLngBounds, type Map as LeafletMap } from 'leaflet'
import { MapContainer, Marker, ScaleControl, TileLayer, Tooltip, useMapEvents } from 'react-leaflet'
import { Icon } from './Icon'
import { point, type Building, type Picked, type Point } from './places'

const downtown: [number, number] = [49.2821, -123.1158]
const tileUrl = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png'

function latLng(p: Point): [number, number] {
  return [p.coordinates[1], p.coordinates[0]]
}

export type View = { points: Point[]; zoom?: number }

function move(map: LeafletMap, { points, zoom = 18 }: View) {
  if (!points.length) map.setView(downtown, 15)
  else if (points.length === 1) map.setView(latLng(points[0]), zoom)
  else map.fitBounds(latLngBounds(points.map(latLng)), { padding: [52, 68], maxZoom: 18 })
}

function pin(kind: 'building' | 'entrance' | 'draft', active = false) {
  const glyph = kind === 'building'
    ? '<path d="M4 18h14M6 18V4h10v14M9 8h4m-4 4h4m-2 3v3"/>'
    : kind === 'entrance'
      ? '<path d="M3 18V5h16v13M3 9h16M3 13h16M2 18h18"/>'
      : '<circle cx="11" cy="11" r="5" fill="white"/>'
  return divIcon({
    className: 'marker ' + kind + (active ? ' selected' : ''),
    iconSize: [36, 44], iconAnchor: [18, 44], tooltipAnchor: [0, -42],
    html: '<div><svg viewBox="0 0 22 22" fill="none" stroke="white" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">' + glyph + '</svg></div>',
  })
}

type Props = {
  buildings: Building[]
  selected: Picked | null
  view: View
  editing: boolean
  draft?: Point
  place: (p: Point) => void
  select: (picked: Picked) => void
  quickAdd: (p: Point) => void
}

function MapEvents({ view, editing, place, quickAdd, onZoom }: Props & { onZoom: (zoom: number) => void }) {
  const map = useMapEvents({
    zoomend(event) { onZoom(event.target.getZoom()) },
    click(event) {
      const p = point(event.latlng.lng, event.latlng.lat)
      if (editing) place(p)
      else quickAdd(p)
    },
  })
  useEffect(() => { move(map, view) }, [map, view])
  useEffect(() => {
    const observer = new ResizeObserver(() => map.invalidateSize({ animate: false }))
    observer.observe(map.getContainer())
    return () => observer.disconnect()
  }, [map])
  return null
}

export function StreetMap(props: Props) {
  const { buildings, selected, draft, editing, select } = props
  const [map, setMap] = useState<LeafletMap | null>(null)
  const [zoom, setZoom] = useState(15)
  const [failed, setFailed] = useState(false)
  const [attempt, setAttempt] = useState(0)
  const [showEntrances, setShowEntrances] = useState(true)
  const [layers, setLayers] = useState(false)
  const allPoints = buildings.flatMap(b => [b.point, ...b.entrances.map(e => e.point)])
  return <section className={'map' + (editing ? ' placing' : '')} aria-label="Downtown Vancouver map">
    <MapContainer ref={setMap} center={downtown} zoom={15} minZoom={12} maxZoom={19}
      maxBounds={[[49.22, -123.24], [49.34, -123.00]]} zoomControl={false} doubleClickZoom={false}>
      <TileLayer key={attempt} url={tileUrl} maxZoom={19}
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors'
        eventHandlers={{ tileerror: () => setFailed(true) }} />
      <ScaleControl imperial={false} />
      <MapEvents {...props} onZoom={setZoom} />
      {buildings.map(b => {
        const active = selected?.building === b.id
        return <Marker key={b.id + b.name + editing} position={latLng(b.point)} icon={pin('building', active && !selected?.entrance)}
          title={b.name} interactive={!editing} keyboard={!editing}
          zIndexOffset={active && !selected?.entrance ? 300 : 0}
          eventHandlers={{ click: () => { if (!editing) select({ building: b.id }) } }}>
          <Tooltip direction="top"><span>{b.name}</span></Tooltip>
        </Marker>
      })}
      {buildings.flatMap(b => b.entrances.map(e => {
        const active = selected?.entrance === e.id
        if (!active && (!showEntrances || (zoom < 18 && selected?.building !== b.id))) return null
        return <Marker key={e.id + b.name + e.name + editing} position={latLng(e.point)} icon={pin('entrance', active)}
          title={b.name + ' · ' + e.name} interactive={!editing} keyboard={!editing}
          zIndexOffset={active ? 400 : 50}
          eventHandlers={{ click: () => { if (!editing) select({ building: b.id, entrance: e.id }) } }}>
          <Tooltip direction="top"><span>{b.name} · {e.name}</span></Tooltip>
        </Marker>
      }))}
      {editing && draft && <Marker icon={pin('draft')} position={latLng(draft)} zIndexOffset={800}
        draggable autoPan title="Move pin" eventHandlers={{ dragend: e => {
          const pos = e.target.getLatLng()
          props.place(point(pos.lng, pos.lat))
        } }} />}
    </MapContainer>
    <button className="float downtown" title="Reset view to Downtown Vancouver"
      onClick={() => map && move(map, { points: [] })}><Icon name="focus" />Downtown Vancouver</button>
    {allPoints.length > 0 && !editing && <div className="layers">
      <button className="float square" aria-label="Map layers" aria-expanded={layers} onClick={() => setLayers(!layers)}>
        <Icon name="layers" />
      </button>
      {layers && <div className="layer-options float">
        <div><i className="dot teal" />Buildings</div>
        <label><i className="dot orange" />Entrances
          <input type="checkbox" checked={showEntrances} onChange={e => setShowEntrances(e.target.checked)} />
        </label>
        <small>Select a building or zoom in to see its entrances.</small>
      </div>}
    </div>}
    <div className="zoom">
      {!!allPoints.length && !editing && <button className="square float" title="Fit saved places" aria-label="Fit saved places"
        onClick={() => map && move(map, { points: allPoints })}><Icon name="fit" /></button>}
      <div className="float">
        <button className="square" aria-label="Zoom in" onClick={() => map?.zoomIn()}><Icon name="plus" /></button>
        <button className="square" aria-label="Zoom out" onClick={() => map?.zoomOut()}><Icon name="minus" /></button>
      </div>
    </div>
    {editing && !draft && <div className="reticle" aria-hidden="true"><Icon name="focus" size={28} /></div>}
    {editing && <button className="float center-pin" onClick={() => {
      const center = map?.getCenter()
      if (center) props.place(point(center.lng, center.lat))
    }}><Icon name="pin" />Pin map centre</button>}
    {failed && <div className="float tile-alert" role="alert">Some map tiles didn’t load.
      <button className="text-button" onClick={() => { setFailed(false); setAttempt(attempt + 1) }}>Retry</button>
    </div>}
  </section>
}
