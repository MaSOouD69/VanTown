import { point, type Point } from './places'

export type Fix = { point: Point; accuracy: number }
type Provider = Pick<Geolocation, 'watchPosition' | 'clearWatch'>

const unavailable = 'Position unavailable. Check device location services and try again.'

function problem(code: number) {
  if (code === 1) return 'Location blocked. Allow location for this site in your browser and device settings.'
  if (code === 3) return 'Location timed out. Move closer to a window or outdoors and try again.'
  return unavailable
}

// Only start from an explicit user gesture. Never pass the complete device
// reading (including speed, altitude or heading) to the map or directory.
export function watchLocation(
  secure: boolean,
  provider: Provider | undefined,
  onFix: (fix: Fix, first: boolean) => void,
  onError: (message: string) => void,
) {
  let id: number | undefined
  let stopped = false
  let first = true

  function stop() {
    stopped = true
    if (id !== undefined) provider?.clearWatch(id)
    id = undefined
  }

  function fail(message: string) {
    if (stopped) return
    stop()
    onError(message)
  }

  if (!secure) {
    fail('Location needs HTTPS on a phone. This HTTP preview only supports manual map use.')
  } else if (!provider) {
    fail('This browser does not support location. Try opening the map in your device’s browser.')
  } else {
    try {
      id = provider.watchPosition(({ coords }) => {
        if (stopped) return
        const { longitude, latitude, accuracy } = coords
        if (![longitude, latitude, accuracy].every(Number.isFinite) ||
            Math.abs(longitude) > 180 || Math.abs(latitude) > 85.051129 || accuracy <= 0) {
          fail(unavailable)
          return
        }
        onFix({ point: point(longitude, latitude), accuracy }, first)
        first = false
      }, error => fail(problem(error.code)), { enableHighAccuracy: true, maximumAge: 0, timeout: 15000 })
      if (stopped) stop()
    } catch {
      fail(unavailable)
    }
  }
  return stop
}
