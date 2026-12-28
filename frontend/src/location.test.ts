import { describe, expect, it, vi } from 'vitest'
import { watchLocation } from './location'

// Simulated readings only. No browser permissions, hardware or network.
function device() {
  let success: PositionCallback
  let fail: PositionErrorCallback
  const watchPosition = vi.fn((next: PositionCallback, error?: PositionErrorCallback | null) => {
    success = next
    fail = error!
    return 0
  })
  const clearWatch = vi.fn()
  const provider = { watchPosition, clearWatch }
  const fix = vi.fn()
  const error = vi.fn()
  return {
    provider, fix, error,
    start: () => watchLocation(true, provider, fix, error),
    send: (latitude: number, longitude: number, accuracy: number) =>
      success({ coords: { latitude, longitude, accuracy, speed: 12 } } as GeolocationPosition),
    reject: (code: number) => fail({ code, message: 'Sensitive provider detail' } as GeolocationPositionError),
  }
}

describe('foreground location', () => {
  it('skips permission requests on HTTP and explains unavailable browsers', () => {
    const d = device()
    watchLocation(false, d.provider, d.fix, d.error)
    expect(d.provider.watchPosition).not.toHaveBeenCalled()
    expect(d.error).toHaveBeenCalledWith(expect.stringContaining('HTTPS'))
    watchLocation(true, undefined, d.fix, d.error)
    expect(d.error).toHaveBeenLastCalledWith(expect.stringContaining('does not support'))
  })

  it('keeps only the point and radius, centres once, and ignores updates after Stop', () => {
    const d = device()
    const stop = d.start()
    d.send(40, -120, 8.5)
    d.send(40.001, -120, 12)
    stop()
    stop()
    d.send(41, -121, 29)
    d.reject(3)
    expect(d.fix.mock.calls).toEqual([
      [{ point: { type: 'Point', coordinates: [-120, 40] }, accuracy: 8.5 }, true],
      [{ point: { type: 'Point', coordinates: [-120, 40.001] }, accuracy: 12 }, false],
    ])
    expect(d.provider.clearWatch).toHaveBeenCalledExactlyOnceWith(0)
    expect(d.error).not.toHaveBeenCalled()
  })

  it('cancels even while a permission prompt is pending', () => {
    const d = device()
    const stop = d.start()
    stop()
    d.send(40, -120, 10)
    expect(d.fix).not.toHaveBeenCalled()
    expect(d.provider.clearWatch).toHaveBeenCalledOnce()
  })

  it('clears a running watch if permission is revoked and ignores late readings', () => {
    const d = device()
    d.start()
    d.send(40, -120, 10)
    d.reject(1)
    d.send(41, -121, 5)
    expect(d.fix).toHaveBeenCalledOnce()
    expect(d.error).toHaveBeenCalledOnce()
    expect(d.provider.clearWatch).toHaveBeenCalledOnce()
  })

  it('handles an exception when requesting location without revealing its details', () => {
    const d = device()
    d.provider.watchPosition.mockImplementationOnce(() => { throw new Error('Private details') })
    d.start()
    expect(d.error).toHaveBeenCalledWith(expect.stringContaining('unavailable'))
    expect(d.error.mock.calls[0][0]).not.toContain('Private details')
    expect(d.fix).not.toHaveBeenCalled()
  })

  it.each([[1, 'blocked'], [2, 'unavailable'], [3, 'timed out']] as const)(
    'ends the watch on error %i, with recovery guidance and no raw provider message', (code, word) => {
      const d = device()
      d.start()
      d.reject(code)
      d.send(40, -120, 6)
      expect(d.error).toHaveBeenCalledWith(expect.stringContaining(word))
      expect(d.error.mock.calls[0][0]).not.toContain('Sensitive')
      expect(d.provider.clearWatch).toHaveBeenCalledOnce()
      expect(d.fix).not.toHaveBeenCalled()
      const stop = d.start()
      d.send(40, -120, 6)
      expect(d.fix).toHaveBeenCalledOnce()
      stop()
    })

  it.each([[0, 181, 2], [87, 1, 5], [0, 0, 0], [0, NaN, 30], [10, 10, Infinity]])(
    'rejects unplottable positions or invalid accuracy (%s, %s, %s)', (lat, lng, radius) => {
      const d = device()
      d.start()
      d.send(lat, lng, radius)
      expect(d.fix).not.toHaveBeenCalled()
      expect(d.error).toHaveBeenCalledOnce()
      expect(d.provider.clearWatch).toHaveBeenCalledOnce()
    })
})
