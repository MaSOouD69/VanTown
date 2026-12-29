import { useEffect, useRef, useState } from 'react'
import { backupFile, maxBackupBytes, reviewFile } from './backup'
import { Icon } from './Icon'
import { checkSnapshot, type Building } from './places'
import { lastDownload, recordDownload } from './storage'

type Props = {
  all: Building[]
  readOnly: boolean
  restore: (next: Building[]) => string | undefined
}

function totals(buildings: number, entrances: number) {
  return buildings + (buildings === 1 ? ' building' : ' buildings') + ' · ' +
    entrances + (entrances === 1 ? ' entrance' : ' entrances')
}

function BackupDialog({ all, readOnly, restore, close }: Props & { close: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null)
  const input = useRef<HTMLInputElement>(null)
  const [plan, setPlan] = useState<Awaited<ReturnType<typeof reviewFile>>>()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [previous] = useState(() => lastDownload())
  const [done, setDone] = useState(false)
  useEffect(() => { dialog.current?.showModal() }, [])

  function download() {
    setError('')
    setNotice('')
    try {
      const store = localStorage
      checkSnapshot(store, all)
      const file = backupFile(all)
      const url = URL.createObjectURL(file)
      const link = document.createElement('a')
      link.href = url
      link.download = file.name
      document.body.append(link)
      link.click()
      link.remove()
      window.setTimeout(() => URL.revokeObjectURL(url), 60_000)
      if (!readOnly) recordDownload(store)
      setNotice('Check Downloads or Files for ' + link.download + '.')
    } catch {
      setError('Couldn’t create a backup. Reload to get the latest pins and check their labels and locations.')
    }
  }

  async function choose(file: File) {
    setError('')
    setNotice('')
    setBusy(true)
    try {
      setPlan(await reviewFile(all, file))
    } catch {
      setError(file.size > maxBackupBytes ? 'Choose a LoadMap backup of 5 MB or less.' :
        'Couldn’t read this backup. It may be invalid, incompatible or conflict with a saved pin. Nothing changed.')
    } finally {
      setBusy(false)
    }
  }

  const title = done ? 'Pins restored' : plan ? 'Review restore' : 'Backup & restore'
  const additions = plan && totals(plan.changes.filter(c => c.isNew).length,
    plan.changes.reduce((n, c) => n + c.doors.length, 0))
  return <dialog ref={dialog} className="backup" aria-label={title} onCancel={close}>
    <div className="heading">
      <h1>{title}</h1>
      <button className="icon-button" aria-label="Close backup" onClick={close}><Icon name="close" /></button>
    </div>
    {done ? <>
      <p role="status">Added to this browser</p>
      <strong className="backup-totals">{additions}</strong>
      <button className="primary wide" onClick={close}>Show on map</button>
    </> : plan ? <>
      <small>Backup from {new Date(plan.savedAt).toLocaleString()}</small>
      {plan.changes.length ? <>
        <h2>New pins to add</h2>
        <strong className="backup-totals">{additions}</strong>
        <ul className="restore-list" aria-label="Places to restore">
          {plan.changes.map(({ building, isNew, doors }) => <li key={building.id}>
            <strong>{building.name}</strong>
            {!isNew && <small>Existing building</small>}
            {building.address && <small>{building.address}</small>}
            {doors.length > 0 && <small>{doors.map(d => d.name).join(' · ')}</small>}
          </li>)}
        </ul>
        <p>{plan.skipped > 0 && plan.skipped + (plan.skipped === 1 ? ' saved pin skipped. ' : ' saved pins skipped. ')}
          Your saved pins and edits will stay unchanged.</p>
        {error && <p role="alert" className="alert">{error}</p>}
        {readOnly && <p role="alert" className="alert">Saving is unavailable. Check site storage and reload.</p>}
        <button className="primary wide" disabled={readOnly} onClick={() => {
          const problem = restore(plan.next)
          if (problem) setError(problem)
          else setDone(true)
        }}>Restore pins</button>
        <button className="text-button cancel-transfer" onClick={close}>Cancel</button>
      </> : <>
        <p role="status">All pins are already saved. Nothing changed.</p>
        <button className="primary wide" onClick={close}>Done</button>
      </>}
    </> : <>
      <strong className="backup-totals">{totals(all.length, all.reduce((n, b) => n + b.entrances.length, 0))}</strong>
      <p>Save all building names, addresses, entrances and pin locations in one JSON file.</p>
      <p>Keep the file private. It’s unencrypted. Clients, driver notes and GPS stay out of the file.</p>
      <button className="primary wide" disabled={!all.length || busy} onClick={download}>
        <Icon name="download" />Download backup
      </button>
      {notice ? <small role="status">{notice}</small> :
        previous && <small>Last download requested on {previous}. Check Files or Downloads.</small>}
      <div className="detail">
        <h2>Restore from a file</h2>
        <p>{readOnly ? 'Restore is unavailable while storage is read only.' :
          'Review new pins before adding them. Your existing pins stay unchanged.'}</p>
        <input hidden ref={input} type="file" accept=".json,application/json" onChange={event => {
          const file = event.currentTarget.files?.[0]
          event.currentTarget.value = ''
          if (file) void choose(file)
        }} />
        <button className="secondary wide" disabled={readOnly || busy} onClick={() => input.current?.click()}>
          <Icon name="upload" />{busy ? 'Checking file…' : 'Choose backup file'}
        </button>
        {error && <p role="alert" className="alert">{error}</p>}
      </div>
    </>}
  </dialog>
}

export function BackupTools(props: Props) {
  const [open, setOpen] = useState(false)
  return <>
    <button className="text-button" onClick={() => setOpen(true)}>
      <Icon name="download" size={17} />Backup &amp; restore
    </button>
    {open && <BackupDialog {...props} close={() => setOpen(false)} />}
  </>
}
