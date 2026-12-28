import { useEffect, useLayoutEffect, useRef, useState, type ReactNode } from 'react'
import { QRCodeSVG } from 'qrcode.react'
import { Icon } from './Icon'
import type { Building, Entrance } from './places'
import { planTransfer, readTransfer, transferCodes, transferPrefix } from './transfer'

function Modal({ title, close, children }: { title: string; close: () => void; children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => { ref.current?.showModal() }, [])
  return <dialog className="transfer" ref={ref} aria-label={title} onCancel={close}>
    <div className="heading">
      <h1>{title}</h1>
      <button className="icon-button" aria-label="Close transfer" onClick={close}><Icon name="close" /></button>
    </div>
    {children}
  </dialog>
}

function Summary({ building, doors }: { building: Building; doors: Entrance[] }) {
  return <div className="transfer-summary">
    <strong>{building.name}</strong>
    {building.address && <small>{building.address}</small>}
    <small>{doors.length === 1 ? '1 entrance' : doors.length + ' entrances'}</small>
    {doors.length > 0 && <ul>{doors.map(d => <li key={d.id}>{d.name}</li>)}</ul>}
  </div>
}

// Fractional module widths can break scanning even when a QR looks sharp.
function ScannableCode({ url }: { url: string }) {
  const ref = useRef<SVGSVGElement>(null)
  useLayoutEffect(() => {
    const svg = ref.current!
    const modules = svg.viewBox.baseVal.width
    const observer = new ResizeObserver(([entry]) => {
      const ratio = window.devicePixelRatio || 1
      const scale = Math.floor(entry.contentRect.width * ratio / modules)
      if (scale > 0) svg.style.width = (modules * scale / ratio) + 'px'
    })
    observer.observe(svg.parentElement!)
    return () => observer.disconnect()
  }, [url])
  return <div className="transfer-qr">
    <QRCodeSVG ref={ref} value={url} size={420} level="M" marginSize={4}
      title="Scan to open this building in LoadMap" />
  </div>
}

export function SendToPhone({ building }: { building: Building }) {
  const [codes, setCodes] = useState<ReturnType<typeof transferCodes> | null>(null)
  const [index, setIndex] = useState(0)
  function open() {
    setIndex(0)
    try {
      const parts = transferCodes(building)
      for (const part of parts) readTransfer(new URL(part.url).hash)
      setCodes(parts)
    } catch {
      setCodes([])
    }
  }
  const code = codes?.[index]
  return <>
    <button className="secondary share-button" onClick={open}><Icon name="qr" />Send to phone</button>
    {codes && <Modal title="Send to phone" close={() => setCodes(null)}>
      {code ? <>
        <p>Scan with your phone camera. Open LoadMap and confirm the pins to save them.</p>
        <ScannableCode url={code.url} />
        {codes.length > 1 && <div className="pager">
          <button className="text-button" disabled={index === 0} onClick={() => setIndex(index - 1)}>Previous</button>
          <span aria-live="polite">Scan {index + 1} of {codes.length}</span>
          <button className="text-button" disabled={index + 1 === codes.length} onClick={() => setIndex(index + 1)}>Next</button>
        </div>}
        <Summary building={building} doors={code.doors} />
        <small>Anyone with this code can read these names, address and pins. Client names and driver notes stay on this device.</small>
      </> : <p role="alert">Couldn’t create a code. Check the names, address and pin locations, then try again.</p>}
    </Modal>}
  </>
}

type ReceiveProps = {
  all: Building[]
  blocked: boolean
  editing: boolean
  accept: (next: Building[], id: string) => string | undefined
}

type Preview = { building: Building; plan: ReturnType<typeof planTransfer> } | { message: string }

export function ReceiveBuilding({ all, blocked, editing, accept }: ReceiveProps) {
  const [preview, setPreview] = useState<Preview | null>(null)
  const [error, setError] = useState('')
  const close = () => setPreview(null)

  useEffect(() => {
    function scan() {
      const hash = window.location.hash
      if (!hash.startsWith(transferPrefix)) return
      window.history.replaceState(null, '', window.location.pathname)
      setError('')
      if (blocked) return setPreview({ message: 'Browser storage is unavailable. Enable site storage and scan again.' })
      if (editing) return setPreview({ message: 'Finish editing your pin, then scan the code again.' })
      try {
        const building = readTransfer(hash)
        setPreview({ building, plan: planTransfer(all, building) })
      } catch {
        setPreview({ message: 'This code is invalid or conflicts with a saved pin. Nothing changed. Check the building and scan again.' })
      }
    }
    scan()
    window.addEventListener('hashchange', scan)
    return () => window.removeEventListener('hashchange', scan)
  }, [all, blocked, editing])

  if (!preview) return null
  if ('message' in preview) return <Modal title="Can’t add building" close={close}>
    <p role="alert">{preview.message}</p>
  </Modal>

  const { building, plan: { existing, next, added } } = preview
  const saved = existing && !added.length
  const action = saved ? 'Show saved building' : existing ? 'Add new entrances' : 'Save and show on map'
  return <Modal title={saved ? 'Already saved' : 'Review building'} close={close}>
    <Summary building={existing ?? building} doors={saved ? existing.entrances : added} />
    <p>{saved ? 'Your saved copy will stay unchanged.' : existing ?
      'Only the new entrances listed above will be added. Existing pins and notes stay unchanged.' :
      'Save these unverified pins in this browser only. Future edits won’t sync.'}</p>
    {error && <p className="alert" role="alert">{error}</p>}
    <button className="primary wide" onClick={() => {
      const problem = accept(next, building.id)
      if (problem) setError(problem)
      else close()
    }}>{action}</button>
    <button className="text-button cancel-transfer" onClick={close}>Cancel</button>
  </Modal>
}
