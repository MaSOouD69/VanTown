import { useEffect, useRef, useState, type FormEvent } from 'react'
import { createRoot } from 'react-dom/client'
import { StreetMap, type View } from './StreetMap'
import { Icon } from './Icon'
import { ReceiveBuilding, SendToPhone } from './PhoneTransfer'
import { BackupTools } from './BackupTools'
import { StorageInfo } from './StorageInfo'
import { directoryStatus, openDirectory, storageWarnings } from './storage'
import {
  commit, matches, preview, removePlace, storageKey,
  type Building, type Entrance, type Picked, type Point,
} from './places'
import 'leaflet/dist/leaflet.css'
import './style.css'

type Form = {
  kind: 'building' | 'entrance'
  id?: string
  point?: Point
  name: string
  address: string
  clients: string
  notes: string
}

const blank = { name: '', address: '', clients: '', notes: '' }

function App({ initial }: { initial: ReturnType<typeof openDirectory> }) {
  const [all, setAll] = useState(initial.buildings)
  const [status, setStatus] = useState(initial.status)
  const warning = status === 'ready' ? '' : storageWarnings[status]
  const blocked = status !== 'ready'
  const [query, setQuery] = useState('')
  const [picked, setPicked] = useState<Picked | null>(null)
  const [form, setForm] = useState<Form | null>(null)
  const [view, setView] = useState<View>({ points: [] })
  const [collapsed, setCollapsed] = useState(false)
  const [error, setError] = useState('')
  const [busyDelete, setBusyDelete] = useState(false)
  const help = useRef<HTMLDialogElement>(null)
  const panel = useRef<HTMLDivElement>(null)
  const b = all.find(item => item.id === picked?.building)
  const entrance = b?.entrances.find(e => e.id === picked?.entrance)
  const filtered = all.filter(item => matches(item, query))
  const listing = !b && !form
  const noun = form?.kind === 'entrance' ? 'entrance' : 'building'

  useEffect(() => {
    function recheck() {
      if (!document.hidden) setStatus(directoryStatus(all))
    }
    function changed(event: StorageEvent) {
      if (event.key === storageKey || event.key === null) recheck()
    }
    window.addEventListener('storage', changed)
    window.addEventListener('pageshow', recheck)
    document.addEventListener('visibilitychange', recheck)
    return () => {
      window.removeEventListener('storage', changed)
      window.removeEventListener('pageshow', recheck)
      document.removeEventListener('visibilitychange', recheck)
    }
  }, [all])

  function openPanel() {
    setError('')
    setBusyDelete(false)
    setCollapsed(false)
    panel.current?.scrollTo(0, 0)
  }

  function goTo(next: Picked | null, data = all) {
    setPicked(next)
    setForm(null)
    openPanel()
    const building = data.find(item => item.id === next?.building)
    const door = building?.entrances.find(e => e.id === next?.entrance)
    if (door) setView({ points: [door.point], zoom: 19 })
    else if (building) setView({ points: [building.point, ...building.entrances.map(e => e.point)] })
    else setView({ points: data.map(item => item.point), zoom: 17 })
  }

  function begin(p?: Point) {
    if (blocked) return
    openPanel()
    setForm({ ...blank, kind: b ? 'entrance' : 'building', point: p })
    if (b && !p) setView({ points: [b.point], zoom: 19 })
  }

  function edit(site: Building | Entrance) {
    openPanel()
    setForm({ ...blank, kind: 'entrances' in site ? 'building' : 'entrance', ...site })
    setView({ points: [site.point], zoom: 19 })
  }

  function save(data: Building[], next: Picked | null) {
    if (warning) return warning
    try {
      commit(localStorage, all, data)
    } catch (ex) {
      const current = directoryStatus(all)
      setStatus(current)
      const message = current !== 'ready' ? storageWarnings[current] :
        ex instanceof Error && ex.message.startsWith('Couldn’t verify') ? ex.message :
          'Couldn’t save in this browser. Check site storage and available space.'
      setError(message)
      return message
    }
    setAll(data)
    setQuery('')
    goTo(next, data)
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    if (!form) return
    const name = form.name.trim()
    if (!name || !form.point) {
      setError(!name ? 'Enter a name.' : 'Tap the map to place a pin first.')
      return
    }
    const now = new Date().toISOString()
    const existing = form.kind === 'building' ? b : entrance
    const site = {
      id: form.id ?? crypto.randomUUID(), name, point: form.point,
      source: form.id && existing ? existing.source : 'manual_entry' as const,
      createdAt: form.id && existing ? existing.createdAt : now, updatedAt: now,
    }
    if (form.kind === 'building') {
      const building = { ...site, address: form.address.trim(), clients: form.clients.trim(), entrances: b?.entrances ?? [] }
      save(form.id ? all.map(item => item.id === form.id ? building : item) : [...all, building],
        { building: site.id })
    } else if (b) {
      const door = { ...site, notes: form.notes.trim() }
      const entrances = form.id ? b.entrances.map(e => e.id === form.id ? door : e) : [...b.entrances, door]
      save(all.map(item => item === b ? { ...b, entrances } : item), { building: b.id, entrance: door.id })
    }
  }

  function cancel() {
    if (form) {
      setForm(null)
      openPanel()
      if (picked) goTo(picked)
    } else goTo(entrance && b ? { building: b.id } : null)
  }

  const location = form?.point
  const saveLabel = form?.id ? 'Save changes' : 'Save ' + noun
  useEffect(() => {
    if (error || warning) panel.current?.querySelector('[role="alert"]')?.scrollIntoView({ block: 'nearest' })
  }, [error, warning])
  return <main>
    <StreetMap buildings={listing ? filtered : all} selected={picked} view={view}
      select={goTo} editing={!!form} draft={location} quickAdd={begin}
      place={point => { if (form) { setForm({ ...form, point }); setError(''); setCollapsed(false) } }} />
    <aside className={collapsed ? 'collapsed' : ''} aria-label="Building directory">
      <header>
        <div className="brand"><img src="./mark.svg" alt="" width="42" height="42" />LoadMap
          {preview && <span className="preview-label">Preview</span>}
        </div>
        <button className="icon-button help" aria-label="How to use LoadMap" onClick={() => help.current?.showModal()}>
          <Icon name="help" size={22} />
        </button>
        <button className="icon-button sheet-toggle" aria-label={collapsed ? 'Show panel' : 'Expand map'}
          aria-expanded={!collapsed} onClick={() => setCollapsed(!collapsed)}>
          <Icon name={collapsed ? 'up' : 'down'} />
        </button>
      </header>
      <div ref={panel} className="content" onKeyDown={event => {
        if (event.key === 'Escape' && !listing) cancel()
      }}>
        {warning && <div className="alert storage-warning" role="alert">{warning}
          {listing && <button onClick={() => window.location.reload()}>Reload map</button>}
        </div>}
        {listing && <section className="directory">
          <div className="heading">
            <h1>Buildings {!warning && <span className="count">{all.length}</span>}</h1>
            <button className="primary" onClick={() => begin()} disabled={blocked}>
              <Icon name="plus" size={18} /> Add building
            </button>
          </div>
          <div className="search">
            <Icon name="search" size={19} />
            <input aria-label="Search buildings, addresses or clients" placeholder="Search buildings, addresses, clients"
              value={query} onChange={e => setQuery(e.target.value)} />
            {query && <button className="icon-button" aria-label="Clear search" onClick={() => setQuery('')}><Icon name="close" size={17}/></button>}
          </div>
          {!all.length && blocked ? null : !all.length ? <div className="empty">
              <img src="./block.svg" alt="" />
              <h2>{preview ? 'No buildings in Preview' : 'No buildings here'}</h2>
              <p>Tap the map to add a building. Missing pins? Check Storage below.</p>
            </div> : !filtered.length ? <div className="empty"><h2>No matching buildings</h2>
              <button className="text-button" onClick={() => setQuery('')}>Clear search</button></div>
            : <div className="list">{filtered.map(item =>
              <button key={item.id} className="row" onClick={() => goTo({ building: item.id })}>
                <span className="badge"><Icon name="building" /></span>
                <span className="row-text"><strong>{item.name}</strong>
                  {item.address && <small>{item.address}</small>}
                  {item.clients && <small>{item.clients}</small>}
                  <small>{item.entrances.length} {item.entrances.length === 1 ? 'entrance' : 'entrances'}</small>
                </span>
                <Icon name="next" size={17} />
              </button>)}</div>}
        </section>}
        {!listing && <button className="text-button back" onClick={cancel}>
          <Icon name="back" size={17} />{form ? 'Cancel' : entrance ? 'Building' : 'All buildings'}
        </button>}
        {form ? <form id="place-editor" onSubmit={submit} autoComplete="off">
          <h1>{form.id ? 'Edit' : 'Add'} {noun}</h1>
          {form.kind === 'entrance' && <p className="context">{b?.name}</p>}
          <div className={'instruction' + (location ? ' ready' : '')}>
            <Icon name={location ? 'check' : 'pin'} />
            <div>{location ? 'Pin placed' : 'Tap the map to place a pin'}
              <small>{location ? 'Drag the pin or tap again to move it.' :
                form.kind === 'building' ? 'Mark the building itself first.' : 'Mark the exact entrance drivers use.'}</small>
            </div>
          </div>
          <label>{form.kind === 'building' ? 'Building name' : 'Entrance name'}
            <input required maxLength={100} value={form.name}
              placeholder={form.kind === 'building' ? 'Name or short label' : 'e.g. North loading door'}
              onChange={e => setForm({ ...form, name: e.target.value })} />
          </label>
          {form.kind === 'building' ? <>
            <label>Street address <span>Optional</span>
              <input maxLength={160} value={form.address} onChange={e => setForm({ ...form, address: e.target.value })} />
            </label>
            <label>Clients <span>Optional</span>
              <input maxLength={250} value={form.clients} placeholder="Business names"
                onChange={e => setForm({ ...form, clients: e.target.value })} />
            </label>
          </> : <label>Driver notes <span>Optional</span>
            <textarea rows={3} maxLength={600} placeholder="Approach and landmarks. No codes or personal details."
              value={form.notes} onChange={e => setForm({ ...form, notes: e.target.value })} />
          </label>}
          {error && !warning && <p role="alert" className="alert">{error}</p>}
          <button className="primary wide" type="submit" disabled={blocked}>{saveLabel}</button>
          {form.id && <div className="danger">
            {form.kind === 'building' && !!b?.entrances.length ?
              <small>Remove the entrances before deleting this building.</small> :
              busyDelete ? <>
                <p>Delete this {noun} from this browser?</p>
                <button type="button" className="text-button" onClick={() => setBusyDelete(false)}>Keep</button>
                <button type="button" className="text-button red" disabled={blocked} onClick={() => {
                  if (picked) save(removePlace(all, picked), entrance ? { building: picked.building } : null)
                }}>Delete {noun}</button>
              </> : <button type="button" className="text-button red" disabled={blocked} onClick={() => setBusyDelete(true)}>
                <Icon name="trash" size={16} />Delete {noun}</button>}
          </div>}
        </form> : b && <section className="details">
          <div className="heading">
            <h1>{entrance?.name ?? b.name}</h1>
            <button className="text-button" disabled={blocked} onClick={() => edit(entrance ?? b)}><Icon name="edit" size={16} />Edit</button>
          </div>
          {entrance && <p className="context">{b.name}</p>}
          {b.address && <p className="context">{b.address}</p>}
          <SendToPhone building={b} />
          {b.clients && <div className="detail"><h2>Clients</h2><p>{b.clients}</p></div>}
          {entrance ? <>
            <div className="detail"><h2>Driver notes</h2><p>{entrance.notes || 'No notes added.'}</p></div>
            <button className="secondary wide" onClick={() => setView({ points: [entrance.point], zoom: 19 })}>
              <Icon name="focus" />Show entrance on map</button>
            <p className="muted">{entrance.source === 'qr_import' ? 'Scanned from QR' : 'Manually added'} · Access unverified</p>
          </> : <>
            <div className="detail">
              <h2>Entrances <span className="count">{b.entrances.length}</span></h2>
              {!b.entrances.length && <p>Tap the map or use Add entrance to mark a delivery door.</p>}
              {b.entrances.map(e => <button className="row" key={e.id}
                onClick={() => goTo({ building: b.id, entrance: e.id })}>
                <span className="badge door"><Icon name="door" /></span>
                <span className="row-text"><strong>{e.name}</strong>{e.notes && <small>{e.notes}</small>}</span>
                <Icon name="next" size={17} />
              </button>)}
            </div>
            <button className="primary wide" disabled={blocked} onClick={() => begin()}><Icon name="plus" />Add entrance</button>
          </>}
        </section>}
      </div>
      {form && <div className="mobile-save">
        <button className="primary wide" type="submit" form="place-editor" disabled={blocked}>{saveLabel}</button>
      </div>}
      <footer className={listing ? 'directory-tools' : ''}>
        <StorageInfo status={status} />
        {listing && (!blocked || status === 'readonly') &&
          <BackupTools all={all} readOnly={blocked} restore={next => save(next, null)} />}
      </footer>
    </aside>
    <ReceiveBuilding all={all} warning={warning} editing={!!form} accept={(data, id) => {
      if (data !== all) return save(data, { building: id })
      goTo({ building: id })
    }} />
    <dialog ref={help} aria-labelledby="help-heading">
      <div className="heading">
        <h1 id="help-heading">Using LoadMap</h1>
        <button className="icon-button" aria-label="Close help" onClick={() => help.current?.close()}><Icon name="close" /></button>
      </div>
      <h2>Mark a building</h2>
      <p>Zoom in, tap a building on the map and give it a name. You can also choose Add building and pin the map centre.</p>
      <h2>Mark the doors separately</h2>
      <p>Open the building and tap the map for each entrance. Drag the pin to adjust it. Select a saved pin to view or edit its details.</p>
      <h2>Send to phone</h2>
      <p>Open a building, choose Send to phone and scan with your camera. Review and save each code. Scanning again can add new entrances. Keep codes private.</p>
      <h2>Backup &amp; restore</h2>
      <p>From All buildings, choose Backup &amp; restore. Download all pins or choose a LoadMap JSON file and review the new pins. Backups exclude clients, driver notes and GPS. Keep the file private.</p>
      <h2>See your position</h2>
      <p>Tap the blue arrow and allow location. The dot shows your device’s position. The circle shows its approximate accuracy. Tap the arrow again to re-centre.</p>
      <p>Tap Stop or leave this tab to end updates. LoadMap never saves your position. On a phone, location requires HTTPS.</p>
      <h2>Keep your entries local</h2>
      <p>Choose Storage to check the current directory, storage protection and last backup request. Use the same browser profile and map each time.</p>
      <p>Anyone using this browser profile can see these drafts. They don’t sync to drivers or other devices. Clearing site data removes them. Leave out access codes and personal information.</p>
      <p>Map tiles come from <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>. Tile requests reveal the viewed area. QR codes exclude clients and driver notes.</p>
    </dialog>
  </main>
}

createRoot(document.getElementById('root')!).render(<App initial={openDirectory()} />)
