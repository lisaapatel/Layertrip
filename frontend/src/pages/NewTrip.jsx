import { useState } from 'react'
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

export default function NewTrip({ onComplete }) {
  const [clientName, setClientName] = useState('')
  const [destination, setDestination] = useState('')
  const [tripType, setTripType] = useState('couple')
  const [audience, setAudience] = useState(() =>
    Object.fromEntries(AUDIENCE_OPTIONS.map((o) => [o.value, false]))
  )
  const [itinerary, setItinerary] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  function toggleAudience(value) {
    setAudience((prev) => ({ ...prev, [value]: !prev[value] }))
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setError(null)

    if (!clientName.trim() || !destination.trim()) {
      setError('Client name and destination are required.')
      return
    }

    const audience_tags = AUDIENCE_OPTIONS.filter((o) => audience[o.value]).map(
      (o) => o.value
    )

    setLoading(true)
    try {
      const res = await fetch(apiUrl('/api/generate'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          client_name: clientName.trim(),
          trip_type: tripType,
          audience_tags,
          destination: destination.trim(),
          itinerary_text: itinerary.trim() || null,
        }),
      })

      const data = await res.json().catch(() => ({}))

      if (!res.ok) {
        const msg =
          typeof data.detail === 'string'
            ? data.detail
            : Array.isArray(data.detail)
              ? data.detail.map((d) => d.msg || d).join(' ')
              : res.statusText || 'Request failed'
        throw new Error(msg)
      }

      onComplete(data)
    } catch (err) {
      setError(err.message || 'Something went wrong.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-xl mx-auto px-4 sm:px-6 py-10 sm:py-12">
      <div className="mb-8">
        <h1 className="font-serif text-3xl sm:text-[2rem] font-semibold text-akshar-900 tracking-tight">
          New trip
        </h1>
        <p className="mt-2 text-sm text-slate-600 leading-relaxed max-w-md">
          Enter client details and itinerary to generate curated place recommendations.
        </p>
      </div>

      <div className="rounded-2xl border border-slate-200/80 bg-white p-6 sm:p-8 shadow-sm shadow-slate-200/50">
        <form onSubmit={handleSubmit} className="space-y-6">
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
          </div>

          {error && (
            <p
              className="text-sm text-red-700 bg-red-50 border border-red-100 rounded-xl px-3 py-2"
              role="alert"
            >
              {error}
            </p>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-full bg-akshar-700 text-white py-3 text-sm font-semibold shadow-md shadow-akshar-700/25 hover:bg-akshar-800 active:scale-[0.99] transition-all disabled:opacity-50 disabled:cursor-not-allowed disabled:active:scale-100"
          >
            {loading ? 'Getting recommendations…' : 'Parse & get recommendations'}
          </button>
        </form>
      </div>
    </div>
  )
}
