import { useEffect, useRef, useState } from 'react'
import { Icon } from './Icon'
import { preview } from './places'
import { lastDownload, persistence, storageWarnings, type StorageStatus } from './storage'

const protection = {
  checking: 'Checking site storage…',
  standard: 'Standard storage. You can ask the browser to keep this site’s data when space runs low.',
  persistent: 'The browser granted persistent storage for this site.',
  declined: 'The browser kept standard storage. Keep a separate backup.',
  unsupported: 'This browser doesn’t offer a persistence request here.',
  unavailable: 'Couldn’t check storage protection. Keep a separate backup.',
}

function StorageDialog({ status, close }: { status: StorageStatus; close: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [mode, setMode] = useState<keyof typeof protection>('checking')
  const [download] = useState(() => lastDownload())
  useEffect(() => {
    dialog.current?.showModal()
    void persistence(false).then(setMode)
  }, [])

  return <dialog ref={dialog} aria-label="Browser storage" onCancel={close}>
    <div className="heading">
      <h1>Browser storage</h1>
      <button className="icon-button" aria-label="Close storage" onClick={close}><Icon name="close" /></button>
    </div>
    <div className="storage-site">
      <strong>{preview ? 'Preview' : import.meta.env.DEV ? 'Local' : 'Live'} directory</strong>
      <small>{window.location.host}{window.location.pathname}</small>
    </div>
    {status === 'ready' ? <p>Storage is writable. Reopen this map in the same browser profile. Preview and the live map have separate lists.</p>
      : <p className="alert" role="alert">{storageWarnings[status]}</p>}
    <h2>Storage protection</h2>
    <p role="status">{protection[mode]}</p>
    {mode === 'standard' && status === 'ready' &&
      <button className="secondary wide" onClick={async () => {
        setMode('checking')
        setMode(await persistence(true))
      }}>Request persistent storage</button>}
    <small>Clearing site data or closing private tabs can still remove pins.</small>
    <h2>Pin backup</h2>
    <p>{download ? 'Last download requested on ' + download + '. Check Files or Downloads for your copy.'
      : 'No download recorded here. Use Backup & restore to save a copy.'}</p>
    <small>Backups are manual. Download a fresh copy after changes.</small>
  </dialog>
}

export function StorageInfo({ status }: { status: StorageStatus }) {
  const [open, setOpen] = useState(false)
  return <>
    <button className="storage-info" aria-haspopup="dialog" onClick={() => setOpen(true)}>
      <Icon name="storage" size={17} />
      {status === 'ready' ? 'Storage' : status === 'changed' ? 'Reload needed' :
        status === 'readonly' ? 'Read only' : 'Storage issue'}
    </button>
    {open && <StorageDialog status={status} close={() => setOpen(false)} />}
  </>
}
