import { useEffect, useState } from 'react'
import { apiUrl } from '../api.js'

export default function Inventory() {
  const [rows, setRows] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      setLoading(true)
      setError(null)
      try {
        const res = await fetch(apiUrl('/api/inventory'))
        const data = await res.json().catch(() => ({}))
        if (!res.ok) {
          throw new Error(
            typeof data.detail === 'string' ? data.detail : res.statusText
          )
        }
        if (!cancelled) setRows(data)
      } catch (e) {
        if (!cancelled) setError(e.message)
      } finally {
        if (!cancelled) setLoading(false)
      }
    })()
    return () => {
      cancelled = true
    }
  }, [])

  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-6 py-10 sm:py-12">
      <div className="mb-8">
        <h1 className="font-serif text-3xl sm:text-[2rem] font-semibold text-akshar-900 tracking-tight">
          Inventory
        </h1>
        <p className="mt-2 text-sm text-slate-600">
          Places synced from your Google Sheet.
        </p>
      </div>

      {loading && (
        <div className="rounded-2xl border border-slate-200/80 bg-white p-10 text-center text-slate-500 shadow-sm">
          Loading…
        </div>
      )}
      {error && (
        <p className="text-sm text-red-700 bg-red-50 border border-red-100 rounded-xl px-3 py-2" role="alert">
          {error}
        </p>
      )}
      {!loading && !error && rows && (
        <ul className="space-y-3">
          {rows.length === 0 && (
            <li className="rounded-2xl border border-dashed border-slate-200 bg-white/60 p-10 text-center text-slate-500">
              No places in the sheet.
            </li>
          )}
          {rows.map((r) => (
            <li
              key={r.id || r.place_name}
              className="rounded-2xl border border-slate-200/80 bg-white p-4 sm:p-5 text-sm shadow-sm shadow-slate-200/30 hover:border-akshar-200/60 hover:shadow-md transition-all"
            >
              <div className="font-semibold text-akshar-900">{r.place_name}</div>
              <div className="text-slate-600 mt-1">
                {r.city}, {r.country}
              </div>
              <div className="mt-2 inline-block text-[11px] font-semibold uppercase tracking-wider text-akshar-700 bg-akshar-50 px-2.5 py-0.5 rounded-full border border-akshar-100">
                {r.category}
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
