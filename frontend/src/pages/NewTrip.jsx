import { useEffect, useMemo, useState } from 'react'
import { apiUrl } from '../api.js'

const TRIP_TYPES = [
  { label: 'Honeymoon', value: 'honeymoon' },
  { label: 'Couple', value: 'couple' },
  { label: 'Family', value: 'family' },
  { label: 'Group Tour', value: 'group' },
  { label: 'Solo', value: 'solo' },
]

const AUDIENCE_OPTIONS = [
  { label: 'Couple', value: 'couple' },
  { label: 'Family with kids', value: 'family' },
  { label: 'Gen Z', value: 'gen_z' },
  { label: 'Solo', value: 'solo' },
  { label: 'Luxury', value: 'luxury' },
  { label: 'Budget', value: 'budget' },
]

const fieldClass =
  'w-full rounded-xl border border-slate-200/90 bg-white px-3.5 py-2.5 text-slate-900 shadow-sm placeholder:text-slate-400 transition-[box-shadow,border-color] focus:border-akshar-600 focus:outline-none focus:ring-2 focus:ring-akshar-600/25'

const tableInputClass =
  'w-full rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-sm text-slate-900 focus:border-akshar-600 focus:outline-none focus:ring-1 focus:ring-akshar-600/25'

function normalizeParsedDay(row, index) {
  const n = row?.day_number
  return {
    day_number: typeof n === 'number' && !Number.isNaN(n) ? n : index + 1,
    location: String(row?.location ?? ''),
    hotel_name: String(row?.hotel_name ?? ''),
    hotel_address: row?.hotel_address ? String(row.hotel_address) : null,
    explore_near: row?.explore_near ? String(row.explore_near).trim() || null : null,
  }
}

function duplicateHotelMessages(days) {
  const msgs = []
  const keyOf = (d) => {
    const h = (d.hotel_name || '').trim().toLowerCase()
    if (!h) return null
    const a = (d.hotel_address || '').trim().toLowerCase()
    if (a) return `${h}||${a}`
    return `${h}||${(d.location || '').trim().toLowerCase()}`
  }
  const first = new Map()
  for (const d of days) {
    const k = keyOf(d)
    if (!k) continue
    if (first.has(k)) {
      msgs.push(
        `Day ${d.day_number} uses the same hotel anchor as Day ${first.get(k)}. Recommendations may repeat unless you add “Explore near” or change the hotel.`,
      )
    } else {
      first.set(k, d.day_number)
    }
  }
  return msgs
}

export default function NewTrip({
  onComplete,
  editPrefill = null,
  prefillKey = 0,
  onPrefillConsumed,
}) {
  const [clientName, setClientName] = useState('')
  const [destination, setDestination] = useState('')
  const [tripType, setTripType] = useState('couple')
  const [audience, setAudience] = useState(() =>
    Object.fromEntries(AUDIENCE_OPTIONS.map((o) => [o.value, false])),
  )
  const [itinerary, setItinerary] = useState('')
  const [reviewDays, setReviewDays] = useState(null)
  const [parseLoading, setParseLoading] = useState(false)
  const [generateLoading, setGenerateLoading] = useState(false)
  const [error, setError] = useState(null)
  const [emphasizeVegetarian, setEmphasizeVegetarian] = useState(false)
  const [foodOnly, setFoodOnly] = useState(false)
  const [vegetarianOnly, setVegetarianOnly] = useState(false)

  useEffect(() => {
    if (!editPrefill) return
    setClientName(String(editPrefill.client_name ?? ''))
    setDestination(String(editPrefill.destination ?? ''))
    setTripType(String(editPrefill.trip_type ?? 'couple'))
    const tagSet = new Set(editPrefill.audience_tags ?? [])
    setAudience(
      Object.fromEntries(
        AUDIENCE_OPTIONS.map((o) => [o.value, tagSet.has(o.value)]),
      ),
    )
    setItinerary('')
    setEmphasizeVegetarian(Boolean(editPrefill.emphasize_vegetarian))
    setFoodOnly(Boolean(editPrefill.food_only))
    setVegetarianOnly(Boolean(editPrefill.vegetarian_only))
    const rows = (editPrefill.days ?? []).map((d) => ({
      day_number: d.day_number,
      location: String(d.location ?? ''),
      hotel_name: String(d.hotel_name ?? ''),
      hotel_address: d.hotel_address ? String(d.hotel_address) : null,
      explore_near: d.explore_near ? String(d.explore_near) : null,
    }))
    setReviewDays(rows.length > 0 ? rows : null)
    setError(null)
    onPrefillConsumed?.()
  }, [editPrefill, prefillKey, onPrefillConsumed])

  const dupHints = useMemo(
    () => (reviewDays?.length ? duplicateHotelMessages(reviewDays) : []),
    [reviewDays],
  )

  function toggleAudience(value) {
    setAudience((prev) => ({ ...prev, [value]: !prev[value] }))
  }

  function updateReviewDay(index, patch) {
    setReviewDays((prev) => {
      if (!prev) return prev
      const next = [...prev]
      next[index] = { ...next[index], ...patch }
      return next
    })
  }

  async function handleParseItinerary() {
    setError(null)
    const text = itinerary.trim()
    if (!text) {
      setError('Paste an itinerary first, then parse.')
      return
    }
    if (!clientName.trim() || !destination.trim()) {
      setError('Client name and destination are required before parsing.')
      return
    }

    setParseLoading(true)
    try {
      const res = await fetch(apiUrl('/api/parse-itinerary'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ itinerary_text: text }),
      })
      const data = await res.json().catch(() => ({}))
      if (!res.ok) {
        const msg =
          typeof data.detail === 'string'
            ? data.detail
            : res.statusText || 'Parse failed'
        throw new Error(msg)
      }
      if (!Array.isArray(data)) {
        throw new Error('Unexpected parse response.')
      }
      setReviewDays(data.map((row, i) => normalizeParsedDay(row, i)))
    } catch (err) {
      setError(err.message || 'Could not parse itinerary.')
    } finally {
      setParseLoading(false)
    }
  }

  async function handleGenerateFromReview(e) {
    e.preventDefault()
    setError(null)
    if (!clientName.trim() || !destination.trim()) {
      setError('Client name and destination are required.')
      return
    }
    if (!reviewDays?.length) {
      setError('Parse the itinerary first and review the days.')
      return
    }

    const audience_tags = AUDIENCE_OPTIONS.filter((o) => audience[o.value]).map(
      (o) => o.value,
    )

    const daysPayload = reviewDays.map((d) => ({
      day_number: d.day_number,
      location: d.location.trim(),
      hotel_name: d.hotel_name.trim(),
      hotel_address: d.hotel_address?.trim() || null,
      explore_near: d.explore_near?.trim() || null,
    }))

    setGenerateLoading(true)
    try {
      const res = await fetch(apiUrl('/api/generate'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          client_name: clientName.trim(),
          trip_type: tripType,
          audience_tags,
          destination: destination.trim(),
          itinerary_text: null,
          days: daysPayload,
          emphasize_vegetarian: emphasizeVegetarian,
          food_only: foodOnly,
          vegetarian_only: vegetarianOnly,
        }),
      })

      const data = await res.json().catch(() => ({}))

      if (!res.ok) {
        const msg =
          typeof data.detail === 'string'
            ? data.detail
            : Array.isArray(data.detail)
              ? data.detail.map((x) => x.msg || x).join(' ')
              : res.statusText || 'Request failed'
        throw new Error(msg)
      }

      onComplete(data)
    } catch (err) {
      setError(err.message || 'Something went wrong.')
    } finally {
      setGenerateLoading(false)
    }
  }

  async function handleSkipReviewGenerate(e) {
    e.preventDefault()
    setError(null)
    if (!clientName.trim() || !destination.trim()) {
      setError('Client name and destination are required.')
      return
    }
    if (!itinerary.trim()) {
      setError('Paste an itinerary, or use Parse & review days.')
      return
    }

    const audience_tags = AUDIENCE_OPTIONS.filter((o) => audience[o.value]).map(
      (o) => o.value,
    )

    setGenerateLoading(true)
    try {
      const res = await fetch(apiUrl('/api/generate'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          client_name: clientName.trim(),
          trip_type: tripType,
          audience_tags,
          destination: destination.trim(),
          itinerary_text: itinerary.trim(),
          emphasize_vegetarian: emphasizeVegetarian,
          food_only: foodOnly,
          vegetarian_only: vegetarianOnly,
        }),
      })

      const data = await res.json().catch(() => ({}))

      if (!res.ok) {
        const msg =
          typeof data.detail === 'string'
            ? data.detail
            : Array.isArray(data.detail)
              ? data.detail.map((x) => x.msg || x).join(' ')
              : res.statusText || 'Request failed'
        throw new Error(msg)
      }

      onComplete(data)
    } catch (err) {
      setError(err.message || 'Something went wrong.')
    } finally {
      setGenerateLoading(false)
    }
  }

  const busy = parseLoading || generateLoading

  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-6 py-10 sm:py-12">
      <div className="mb-8">
        <h1 className="font-serif text-3xl sm:text-[2rem] font-semibold text-akshar-900 tracking-tight">
          New trip
        </h1>
        <p className="mt-2 text-sm text-slate-600 leading-relaxed max-w-xl">
          Enter client details and itinerary. Parse to review and edit each day’s
          hotel and optional “Explore near” before generating recommendations.
        </p>
        <p className="mt-3 text-sm text-slate-600 leading-relaxed max-w-2xl">
          Trips on the horizon deserve the same energy you bring, and we feel it
          too. Build recs by hotel and by destination so you can offer a curated
          map your travelers can follow when they’re ready to wander on their own.
        </p>
      </div>

      <div className="rounded-2xl border border-slate-200/80 bg-white p-6 sm:p-8 shadow-sm shadow-slate-200/50 space-y-6">
        <form className="space-y-6" onSubmit={(e) => e.preventDefault()}>
          <div>
            <label
              htmlFor="client"
              className="block text-sm font-semibold text-akshar-900 mb-1.5"
            >
              Client name <span className="text-red-600 font-normal">*</span>
            </label>
            <input
              id="client"
              type="text"
              required
              value={clientName}
              onChange={(e) => setClientName(e.target.value)}
              className={fieldClass}
            />
          </div>

          <div>
            <label
              htmlFor="destination"
              className="block text-sm font-semibold text-akshar-900 mb-1.5"
            >
              Destination <span className="text-red-600 font-normal">*</span>
            </label>
            <input
              id="destination"
              type="text"
              required
              placeholder="e.g. Vietnam"
              value={destination}
              onChange={(e) => setDestination(e.target.value)}
              className={fieldClass}
            />
          </div>

          <div>
            <label
              htmlFor="tripType"
              className="block text-sm font-semibold text-akshar-900 mb-1.5"
            >
              Trip type
            </label>
            <select
              id="tripType"
              value={tripType}
              onChange={(e) => setTripType(e.target.value)}
              className={`${fieldClass} cursor-pointer`}
            >
              {TRIP_TYPES.map((t) => (
                <option key={t.value} value={t.value}>
                  {t.label}
                </option>
              ))}
            </select>
          </div>

          <div className="rounded-xl border border-slate-100 bg-surface/80 px-4 py-3 space-y-3.5">
            <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
              Recommendations &amp; PDF
            </p>
            <label className="flex items-start gap-3 text-sm text-slate-700 cursor-pointer group">
              <input
                type="checkbox"
                checked={foodOnly}
                onChange={() => setFoodOnly((v) => !v)}
                className="mt-0.5 size-4 rounded-md border-slate-300 text-akshar-700 focus:ring-akshar-600/30"
              />
              <span>
                <span className="font-semibold text-akshar-900 group-hover:text-akshar-800 transition-colors">
                  Food &amp; drink only
                </span>
                <span className="block text-slate-600 mt-0.5 leading-relaxed">
                  Cafés and dining only: no “things to do” or sightseeing-style picks from your
                  inventory or Google fallback.
                </span>
              </span>
            </label>
            <label className="flex items-start gap-3 text-sm text-slate-700 cursor-pointer group">
              <input
                type="checkbox"
                checked={vegetarianOnly}
                onChange={() => setVegetarianOnly((v) => !v)}
                className="mt-0.5 size-4 rounded-md border-slate-300 text-akshar-700 focus:ring-akshar-600/30"
              />
              <span>
                <span className="font-semibold text-akshar-900 group-hover:text-akshar-800 transition-colors">
                  Vegetarian-friendly places only
                </span>
                <span className="block text-slate-600 mt-0.5 leading-relaxed">
                  Uses your sheet column and keywords in specialty / personal notes. Google
                  suggestions are omitted (they have no veg signal).
                </span>
              </span>
            </label>
            <label className="flex items-start gap-3 text-sm text-slate-700 cursor-pointer group">
              <input
                type="checkbox"
                checked={emphasizeVegetarian}
                onChange={() => setEmphasizeVegetarian((v) => !v)}
                className="mt-0.5 size-4 rounded-md border-slate-300 text-akshar-700 focus:ring-akshar-600/30"
              />
              <span>
                <span className="font-semibold text-akshar-900 group-hover:text-akshar-800 transition-colors">
                  Vegetarian-forward PDF
                </span>
                <span className="block text-slate-600 mt-0.5 leading-relaxed">
                  Adds a note on the cover that this guide highlights vegetarian-friendly
                  options (inventory flags and keywords still control per-place badges).
                </span>
              </span>
            </label>
          </div>

          <fieldset className="rounded-xl border border-slate-100 bg-surface/80 p-4">
            <legend className="px-1 text-sm font-semibold text-akshar-900">
              Audience tags
            </legend>
            <div className="mt-3 space-y-2.5">
              {AUDIENCE_OPTIONS.map((o) => (
                <label
                  key={o.value}
                  className="flex items-center gap-3 text-sm text-slate-700 cursor-pointer group"
                >
                  <input
                    type="checkbox"
                    checked={audience[o.value]}
                    onChange={() => toggleAudience(o.value)}
                    className="size-4 rounded-md border-slate-300 text-akshar-700 focus:ring-akshar-600/30"
                  />
                  <span className="group-hover:text-akshar-800 transition-colors">
                    {o.label}
                  </span>
                </label>
              ))}
            </div>
          </fieldset>

          <div>
            <label
              htmlFor="itinerary"
              className="block text-sm font-semibold text-akshar-900 mb-1.5"
            >
              Itinerary
            </label>
            <textarea
              id="itinerary"
              rows={10}
              placeholder="Paste your itinerary here..."
              value={itinerary}
              onChange={(e) => setItinerary(e.target.value)}
              className={`${fieldClass} font-mono text-[13px] leading-relaxed resize-y min-h-[200px]`}
            />
            <div className="mt-3 flex flex-col sm:flex-row gap-2 sm:gap-3">
              <button
                type="button"
                onClick={handleParseItinerary}
                disabled={busy}
                className="rounded-full border-2 border-akshar-700 bg-white px-5 py-2.5 text-sm font-semibold text-akshar-700 hover:bg-akshar-50 disabled:opacity-50"
              >
                {parseLoading ? 'Parsing…' : 'Parse & review days'}
              </button>
              <button
                type="button"
                onClick={handleSkipReviewGenerate}
                disabled={busy}
                className="rounded-full px-5 py-2.5 text-sm font-semibold text-slate-600 hover:text-akshar-800 hover:bg-slate-50 disabled:opacity-50"
              >
                {generateLoading ? 'Working…' : 'Skip review, generate directly'}
              </button>
            </div>
          </div>

          {error && (
            <p
              className="text-sm text-red-700 bg-red-50 border border-red-100 rounded-xl px-3 py-2"
              role="alert"
            >
              {error}
            </p>
          )}
        </form>

        {reviewDays && reviewDays.length > 0 && (
          <div className="border-t border-slate-200 pt-6 space-y-4">
            <h2 className="font-serif text-lg font-semibold text-akshar-900">
              Review days
            </h2>
            <p className="text-sm text-slate-600">
              Edit hotels or add <strong>Explore near</strong> (neighborhood or
              landmark) to center recommendations away from the hotel while keeping
              the hotel on the itinerary.
            </p>

            {dupHints.length > 0 && (
              <ul className="text-sm text-amber-900 bg-amber-50 border border-amber-100 rounded-xl px-3 py-2 space-y-1 list-disc list-inside">
                {dupHints.map((msg, i) => (
                  <li key={i}>{msg}</li>
                ))}
              </ul>
            )}

            <div className="overflow-x-auto rounded-xl border border-slate-200">
              <table className="min-w-full text-sm">
                <thead>
                  <tr className="bg-slate-50 text-left text-xs font-bold uppercase tracking-wide text-slate-600">
                    <th className="px-3 py-2 w-10">Day</th>
                    <th className="px-3 py-2 min-w-[100px]">Location</th>
                    <th className="px-3 py-2 min-w-[120px]">Hotel</th>
                    <th className="px-3 py-2 min-w-[140px]">Hotel address</th>
                    <th className="px-3 py-2 min-w-[130px]">Explore near</th>
                  </tr>
                </thead>
                <tbody>
                  {reviewDays.map((d, i) => (
                    <tr key={`${d.day_number}-${i}`} className="border-t border-slate-100">
                      <td className="px-3 py-2 align-top font-semibold text-akshar-900">
                        {d.day_number}
                      </td>
                      <td className="px-3 py-2 align-top">
                        <input
                          className={tableInputClass}
                          value={d.location}
                          onChange={(e) =>
                            updateReviewDay(i, { location: e.target.value })
                          }
                          aria-label={`Day ${d.day_number} location`}
                        />
                      </td>
                      <td className="px-3 py-2 align-top">
                        <input
                          className={tableInputClass}
                          value={d.hotel_name}
                          onChange={(e) =>
                            updateReviewDay(i, { hotel_name: e.target.value })
                          }
                          aria-label={`Day ${d.day_number} hotel`}
                        />
                      </td>
                      <td className="px-3 py-2 align-top">
                        <input
                          className={tableInputClass}
                          value={d.hotel_address ?? ''}
                          placeholder="Optional"
                          onChange={(e) =>
                            updateReviewDay(i, {
                              hotel_address: e.target.value.trim() || null,
                            })
                          }
                          aria-label={`Day ${d.day_number} hotel address`}
                        />
                      </td>
                      <td className="px-3 py-2 align-top">
                        <input
                          className={tableInputClass}
                          value={d.explore_near ?? ''}
                          placeholder="Optional"
                          onChange={(e) =>
                            updateReviewDay(i, {
                              explore_near: e.target.value.trim() || null,
                            })
                          }
                          aria-label={`Day ${d.day_number} explore near`}
                        />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <button
              type="button"
              onClick={handleGenerateFromReview}
              disabled={busy}
              className="w-full rounded-full bg-akshar-700 text-white py-3 text-sm font-semibold shadow-md shadow-akshar-700/25 hover:bg-akshar-800 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {generateLoading ? 'Getting recommendations…' : 'Get recommendations'}
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
