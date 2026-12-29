const paths = {
  plus: 'M5 12h14M12 5v14',
  minus: 'M5 12h14',
  close: 'm6 6 12 12M6 18 18 6',
  search: 'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0Zm-2 5 6 6',
  building: 'M3 21h18M5 21V4a1 1 0 0 1 1-1h9a1 1 0 0 1 1 1v17m0-12h3a1 1 0 0 1 1 1v11M9 7h3m-3 4h3m-3 4h3m-2 6v-3h2v3',
  door: 'M3 21h18M5 21V4h14v17M5 8h14M5 12h14m-7 4v1',
  focus: 'M20 12a8 8 0 1 1-16 0 8 8 0 1 1 16 0Zm-8-7V2m0 20v-3M2 12h3m14 0h3m-8 0a2 2 0 1 1-4 0 2 2 0 1 1 4 0Z',
  locate: 'm21 3-7 18-3-8-8-3 18-7Z',
  qr: 'M3 3h6v6H3zm12 0h6v6h-6zM3 15h6v6H3zm12 0h2v2h-2zm6 0v2m-6 4h2m4-2v2h-1',
  fit: 'M3 9V4h5m8 0h5v5m0 6v5h-5m-8 0H3v-5m12-3a3 3 0 1 1-6 0 3 3 0 1 1 6 0Z',
  back: 'm15 5-7 7 7 7',
  next: 'm9 5 7 7-7 7',
  up: 'm5 15 7-7 7 7',
  down: 'm5 9 7 7 7-7',
  help: 'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM9 9a3 3 0 1 1 5 2.2c-1 .8-2 1-2 2.8m0 3h.01',
  edit: 'm14 5 5 5M4 15 16 3a2 2 0 0 1 3 0l2 2a2 2 0 0 1 0 3L9 20l-6 1Z',
  pin: 'M20 10c0 5-8 12-8 12s-8-7-8-12a8 8 0 0 1 16 0Zm-5 0a3 3 0 1 1-6 0 3 3 0 1 1 6 0Z',
  lock: 'M6 10h12a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2Zm2 0V7a4 4 0 1 1 8 0v3m-4 5v2',
  download: 'M12 3v12m-5-5 5 5 5-5M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4',
  upload: 'M12 15V3m-5 5 5-5 5 5M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4',
  check: 'm4 12 5 5L20 6',
  trash: 'M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15m-8 4v7m4-7v7',
  layers: 'm2 8 10-5 10 5-10 5Zm0 5 10 5 10-5m-20 5 10 5 10-5',
}

export function Icon({ name, size = 20 }: { name: keyof typeof paths; size?: number }) {
  return <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24"
    fill="none" stroke="currentColor" strokeWidth="1.85" strokeLinecap="round" strokeLinejoin="round">
    <path d={paths[name]} />
  </svg>
}
