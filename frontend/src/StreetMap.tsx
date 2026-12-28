import { useCallback, useEffect, useRef, useState } from 'react'
import { divIcon, latLng as leafletLatLng, latLngBounds, point as pixels, type Map as LeafletMap } from 'leaflet'
import { Circle, CircleMarker, MapContainer, Marker, ScaleControl, TileLayer, Tooltip, useMapEvents } from 'react-leaflet'
import { Icon } from './Icon'
import { watchLocation, type Fix } from './location'
import { mapExtent, point, type Building, type Picked, type Point } from './places'

const downtown: [number, number] = [49.2821, -123.1158]
const mapBounds = latLngBounds([mapExtent.south, mapExtent.west], [mapExtent.north, mapExtent.east])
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

function centreDevice(map: LeafletMap, fix: Fix) {
  const centre = leafletLatLng(latLng(fix.point))
  // A driver can be approaching from outside the usual Vancouver viewport.
  // Temporarily relax the camera limit without extending the pin area.
  map.setMaxBounds(latLngBounds([]))
  const zoom = map.getBoundsZoom(centre.toBounds(2 * fix.accuracy), false, pixels(72, 120))
  map.setView(centre, Math.min(zoom, 18), { animate: false })
}

function useDeviceLocation(map: LeafletMap | null) {
  const cancel = useRef<(() => void) | null>(null)
  const [fix, setFix] = useState<Fix | null>(null)
  const [waiting, setWaiting] = useState(false)
  const [error, setError] = useState('')

  const stop = useCallback(() => {
    cancel.current?.()
    cancel.current = null
    setFix(null)
    setWaiting(false)
    setError('')
    if (map && !map.options.maxBounds) {
      if (!mapBounds.contains(map.getCenter())) map.setView(downtown, 15, { animate: false })
      map.setMaxBounds(mapBounds)
    }
  }, [map])

  useEffect(() => {
    const onVisibility = () => { if (document.hidden) stop() }
    document.addEventListener('visibilitychange', onVisibility)
    window.addEventListener('pagehide', stop)
    return () => {
      document.removeEventListener('visibilitychange', onVisibility)
      window.removeEventListener('pagehide', stop)
      cancel.current?.()
    }
  }, [stop])

  function locate() {
    if (!map || waiting) return
    if (fix) return centreDevice(map, fix)
    setWaiting(true)
    setError('')
    cancel.current = watchLocation(window.isSecureContext, navigator.geolocation, (next, first) => {
      setFix(next)
      setWaiting(false)
      if (first) centreDevice(map, next)
    }, message => {
      stop()
      setError(message)
    })
  }
  return { fix, waiting, error, locate, stop }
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

type EventProps = {
  view: View
  placePin: (p: Point) => void
  onZoom: (zoom: number) => void
  onMove: () => void
}

function MapEvents({ view, placePin, onZoom, onMove }: EventProps) {
  const map = useMapEvents({
    zoomend(event) { onZoom(event.target.getZoom()) },
    moveend: onMove,
    click(event) { placePin(point(event.latlng.lng, event.latlng.lat)) },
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
  const { fix, waiting, error, locate, stop } = useDeviceLocation(map)
  const [outside, setOutside] = useState(false)
  const locateLabel = fix ? 'Centre on me' : 'Locate me'
  const [zoom, setZoom] = useState(15)
  const [failed, setFailed] = useState(false)
  const [attempt, setAttempt] = useState(0)
  const [showEntrances, setShowEntrances] = useState(true)
  const [layers, setLayers] = useState(false)
  const allPoints = buildings.flatMap(b => [b.point, ...b.entrances.map(e => e.point)])
  function placePin(p: Point) {
    const allowed = mapBounds.contains(latLng(p))
    setOutside(!allowed)
    if (allowed) {
      if (editing) props.place(p)
      else props.quickAdd(p)
    }
    return allowed
  }
  return <section className={'map' + (editing ? ' placing' : '')} aria-label="Downtown Vancouver map">
    <MapContainer ref={setMap} center={downtown} zoom={15} minZoom={12} maxZoom={19}
      maxBounds={mapBounds} zoomControl={false} doubleClickZoom={false}>
      <TileLayer key={attempt} url={tileUrl} maxZoom={19}
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors'
        eventHandlers={{ tileerror: () => setFailed(true) }} />
      <ScaleControl imperial={false} />
      <MapEvents view={props.view} placePin={placePin} onZoom={setZoom} onMove={() => setOutside(false)} />
      {fix && <>
        <Circle center={latLng(fix.point)} radius={fix.accuracy} interactive={false}
          pathOptions={{ color: '#1971dc', fillOpacity: 0.12, weight: 1.5 }} />
        <CircleMarker center={latLng(fix.point)} radius={8} interactive={false}
          pathOptions={{ color: 'white', fillColor: '#176de0', fillOpacity: 1, weight: 3, className: 'device-dot' }} />
      </>}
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
          if (!placePin(point(pos.lng, pos.lat))) e.target.setLatLng(latLng(draft))
        } }} />}
    </MapContainer>
    <button className="float downtown" title="Reset view to Downtown Vancouver"
      onClick={() => map && move(map, { points: [] })}><Icon name="focus" />Downtown Vancouver</button>
    <div className="map-actions">
      <button className={'float locate' + (fix ? ' active' : '')} disabled={waiting || !map}
        title={locateLabel} aria-label={locateLabel} onClick={() => { setLayers(false); locate() }}>
        <Icon name="locate" size={22} /><span>{locateLabel}</span>
      </button>
      {allPoints.length > 0 && !editing && <>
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
      </>}
    </div>
    <div className="notices">
      {(waiting || fix) && <div className="float location-status">
        <span role="status"><i className="dot blue" />{fix ? 'Live · ±' + Math.ceil(fix.accuracy) + ' m' : 'Locating…'}</span>
        <button className="text-button" onClick={stop}>{waiting ? 'Cancel' : 'Stop'}</button>
      </div>}
      {error && <div className="float location-error">
        <span role="alert">{error}</span>
        {window.isSecureContext && navigator.geolocation && <button className="text-button" onClick={locate}>Retry</button>}
        <button className="icon-button" aria-label="Dismiss location message" onClick={stop}><Icon name="close" /></button>
      </div>}
      {outside && <div className="float location-error">
        <span role="alert">Place pins within the Vancouver map. Tap Downtown Vancouver to return.</span>
        <button className="icon-button" aria-label="Dismiss pin message" onClick={() => setOutside(false)}><Icon name="close" /></button>
      </div>}
      {failed && <div className="float tile-alert" role="alert">Some map tiles didn’t load.
        <button className="text-button" onClick={() => { setFailed(false); setAttempt(attempt + 1) }}>Retry</button>
      </div>}
    </div>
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
      if (center) placePin(point(center.lng, center.lat))
    }}><Icon name="pin" />Pin map centre</button>}
  </section>
}
