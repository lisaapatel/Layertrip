import { useEffect, useMemo, useState } from 'react'
import { apiUrl } from '../api.js'

function formatTripType(t) {
  const labels = {
    honeymoon: 'Honeymoon',
    couple: 'Couple',
    family: 'Family',
    group: 'Group tour',
    solo: 'Solo',
  }
  return labels[t] || t
}

function buildToggleKey(dayIndex, recIndex) {
  return `${dayIndex}-${recIndex}`
}

export default function ReviewRecs({ trip, onBack, onEditTrip }) {
  const [enabled, setEnabled] = useState({})
  const [pdfLoading, setPdfLoading] = useState(false)
  const [pdfError, setPdfError] = useState(null)

  useEffect(() => {
    if (!trip?.days) {
      setEnabled({})
      return
    }
    const init = {}
    trip.days.forEach((day, di) => {
      ;(day.recommendations || []).forEach((_, ri) => {
        init[buildToggleKey(di, ri)] = true
      })
    })
    setEnabled(init)
  }, [trip])

  const toggleRec = (dayIndex, recIndex) => {
    const k = buildToggleKey(dayIndex, recIndex)
    setEnabled((prev) => ({ ...prev, [k]: !prev[k] }))
  }

  const filteredTrip = useMemo(() => {
    if (!trip) return null
    return {
      ...trip,
      days: (trip.days || []).map((day, di) => ({
        ...day,
        recommendations: (day.recommendations || []).filter(
          (_, ri) => enabled[buildToggleKey(di, ri)]
        ),
      })),
    }
  }, [trip, enabled])

  async function handleGeneratePdf() {
    if (!filteredTrip) return
    setPdfError(null)
    setPdfLoading(true)
    try {
      const res = await fetch(apiUrl('/api/generate-pdf'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(filteredTrip),
      })

      if (!res.ok) {
        const data = await res.json().catch(() => ({}))
        const msg =
          typeof data.detail === 'string'
            ? data.detail
            : res.statusText || 'PDF request failed'
        throw new Error(msg)
      }

      const cd = res.headers.get('Content-Disposition') || ''
      let filename = null
      const star = cd.match(/filename\*=UTF-8''([^;]+)/i)
      if (star) {
        try {
          filename = decodeURIComponent(star[1].trim())
        } catch {
          filename = star[1].trim()
        }
      }
      if (!filename) {
        const quoted = cd.match(/filename="([^"]+)"/i)
        if (quoted) filename = quoted[1]
      }
      if (!filename) {
        const bare = cd.match(/filename=([^;]+)/i)
        if (bare) filename = bare[1].replace(/["']/g, '').trim()
      }
      if (!filename && trip?.client_name) {
        const safe = String(trip.client_name)
          .replace(/[^\w\s-]/g, '')
          .trim()
          .replace(/[-\s]+/g, '_')
        filename = (safe || 'trip') + '_itinerary.pdf'
      }
      if (!filename) filename = 'trip-itinerary.pdf'

      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = filename
      document.body.appendChild(a)
      a.click()
      a.remove()
      URL.revokeObjectURL(url)
    } catch (e) {
      setPdfError(e.message || 'Could not generate PDF.')
    } finally {
      setPdfLoading(false)
    }
  }

  if (!trip) {
    return (
      <div className="max-w-3xl mx-auto px-4 sm:px-6 py-12">
        <div className="rounded-2xl border border-slate-200/80 bg-white p-8 text-center shadow-sm">
          <p className="text-slate-600">No trip loaded. Start from New trip.</p>
          <button
            type="button"
            onClick={onBack}
            className="mt-6 inline-flex items-center justify-center rounded-full border-2 border-akshar-700 px-5 py-2 text-sm font-semibold text-akshar-700 hover:bg-akshar-50 transition-colors"
          >
            Back to new trip
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-6 py-10 sm:py-12">
      <div className="mb-8">
        <h1 className="font-serif text-3xl sm:text-[2rem] font-semibold text-akshar-900 tracking-tight">
          Review
        </h1>
        <div className="mt-4 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm pb-5 border-b border-slate-200/90">
          <span className="font-semibold text-akshar-900">{trip.client_name}</span>
          <span className="text-slate-300 hidden sm:inline" aria-hidden>
            ·
          </span>
          <span className="text-slate-600">{trip.destination}</span>
          <span className="text-slate-300 hidden sm:inline" aria-hidden>
            ·
          </span>
          <span className="rounded-full bg-akshar-50 text-akshar-800 px-3 py-0.5 text-xs font-semibold border border-akshar-100">
            {formatTripType(trip.trip_type)}
          </span>
        </div>
      </div>

      <div className="space-y-6">
        {(trip.days || []).map((day, di) => (
          <section
            key={`day-${day.day_number}-${di}`}
            className="rounded-2xl border border-slate-200/80 bg-white p-5 sm:p-6 shadow-sm shadow-slate-200/40 overflow-hidden"
          >
            <div className="flex flex-col gap-1 border-b border-slate-100 pb-4 mb-4">
              <h2 className="font-serif text-xl font-semibold text-akshar-900">
                Day {day.day_number}
                <span className="text-akshar-600 font-normal"> · </span>
                <span className="uppercase tracking-wide text-[0.95rem]">
                  {day.location}
                </span>
              </h2>
              <p className="text-sm text-slate-600">
                {day.hotel_name}
                {day.hotel_address ? ` · ${day.hotel_address}` : ''}
              </p>
              <p className="text-xs text-akshar-700 mt-1.5 font-semibold">
                Recommendations centered near:{' '}
                {day.explore_near_label ?? 'your hotel'}.
              </p>
            </div>
            {day.error && (
              <p className="text-sm text-red-700 bg-red-50 border border-red-100 rounded-xl px-3 py-2 mb-4" role="alert">
                {day.error}
              </p>
            )}
            <ul className="space-y-0">
              {(day.recommendations || []).map((p, ri) => {
                const k = buildToggleKey(di, ri)
                const on = enabled[k] !== false
                return (
                  <li
                    key={k}
                    className={`text-sm border-t border-slate-100 pt-4 pb-1 first:border-t-0 first:pt-0 transition-opacity ${!on ? 'opacity-45' : ''}`}
                  >
                    <label className="flex gap-3 items-start cursor-pointer group">
                      <input
                        type="checkbox"
                        checked={on}
                        onChange={() => toggleRec(di, ri)}
                        className="mt-1 size-4 rounded-md border-slate-300 text-akshar-700 focus:ring-akshar-600/30 shrink-0"
                        aria-label={`Include ${p.place_name}`}
                      />
                      <div className="flex-1 min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-semibold text-akshar-900 group-hover:text-akshar-800">
                            {p.place_name}
                          </span>
                          {p.source === 'inventory' && (
                            <span className="text-[11px] font-bold uppercase tracking-wide px-2.5 py-0.5 rounded-full bg-akshar-700 text-white shadow-sm">
                              ★ Akshar Pick
                            </span>
                          )}
                          {p.source === 'google' && (
                            <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-600 border border-slate-200/80">
                              Google
                            </span>
                          )}
                        </div>
                        <div className="text-slate-600 mt-1 leading-snug">
                          {p.address}
                          {p.city ? ` · ${p.city}` : ''}
                        </div>
                        <div className="text-slate-500 text-xs mt-1.5">
                          {p.category}
                          {p.distance_meters != null ? ` · ${p.distance_meters} m` : ''}
                          {p.walk_time ? ` · ${p.walk_time}` : ''}
                        </div>
                        {p.specialty && (
                          <div className="text-slate-600 text-xs mt-2 italic border-l-2 border-akshar-200 pl-2.5">
                            {p.specialty}
                          </div>
                        )}
                      </div>
                    </label>
                  </li>
                )
              })}
            </ul>
          </section>
        ))}
      </div>

      {pdfError && (
        <p className="mt-6 text-sm text-red-700 bg-red-50 border border-red-100 rounded-xl px-3 py-2" role="alert">
          {pdfError}
        </p>
      )}

      <div className="mt-10 flex flex-col sm:flex-row sm:flex-wrap gap-3 sm:items-center">
        <button
          type="button"
          onClick={handleGeneratePdf}
          disabled={pdfLoading}
          className="inline-flex justify-center items-center rounded-full bg-akshar-700 text-white px-6 py-2.5 text-sm font-semibold shadow-md shadow-akshar-700/25 hover:bg-akshar-800 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          {pdfLoading ? 'Generating PDF…' : 'Generate PDF'}
        </button>
        {onEditTrip && (
          <button
            type="button"
            onClick={onEditTrip}
            className="inline-flex justify-center items-center rounded-full border-2 border-akshar-700 bg-white px-5 py-2.5 text-sm font-semibold text-akshar-700 hover:bg-akshar-50 transition-colors"
          >
            Edit trip details
          </button>
        )}
        <button
          type="button"
          onClick={onBack}
          className="inline-flex justify-center items-center rounded-full border-2 border-transparent px-5 py-2 text-sm font-semibold text-slate-600 hover:text-akshar-800 hover:bg-slate-50 transition-colors"
        >
          Start over
        </button>
      </div>
    </div>
  )
}
