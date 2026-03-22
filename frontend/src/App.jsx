import { useCallback, useState } from 'react'
import Inventory from './pages/Inventory.jsx'
import NewTrip from './pages/NewTrip.jsx'
import ReviewRecs from './pages/ReviewRecs.jsx'

const HEADER_LOGO_PNG = '/akshar-logo.png'
const HEADER_LOGO_SVG = '/akshar-logo.svg'

const NAV = [
  { id: 'new-trip', label: 'New trip' },
  { id: 'review', label: 'Review' },
  { id: 'inventory', label: 'Inventory' },
]

export default function App() {
  const [page, setPage] = useState('new-trip')
  const [tripResult, setTripResult] = useState(null)
  const [tripEditPrefill, setTripEditPrefill] = useState(null)
  const [tripPrefillKey, setTripPrefillKey] = useState(0)
  const [headerLogoSrc, setHeaderLogoSrc] = useState(HEADER_LOGO_PNG)
  const logoBlend =
    headerLogoSrc === HEADER_LOGO_PNG
      ? 'mix-blend-screen opacity-[0.97]'
      : ''

  function handleTripComplete(data) {
    setTripResult(data)
    setPage('review')
  }

  function handleEditTripFromReview() {
    if (tripResult) {
      setTripEditPrefill(tripResult)
      setTripPrefillKey((k) => k + 1)
    }
    setPage('new-trip')
  }

  function handleNewTripStartOver() {
    setTripEditPrefill(null)
    setPage('new-trip')
  }

  const clearTripPrefill = useCallback(() => setTripEditPrefill(null), [])

  return (
    <div className="min-h-screen flex flex-col bg-surface text-slate-800">
      <header className="bg-akshar-700 text-white shadow-md shadow-akshar-900/20">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 py-3.5 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-4">
            <div className="rounded-xl bg-akshar-700 px-3 py-2 ring-1 ring-white/15 shadow-inner shadow-black/10">
              <img
                src={headerLogoSrc}
                alt="Akshar Travels"
                className={`h-9 w-auto object-contain object-left max-w-[140px] sm:max-w-[160px] ${logoBlend}`}
                onError={() => setHeaderLogoSrc(HEADER_LOGO_SVG)}
              />
            </div>
            <div className="hidden sm:block h-10 w-px bg-white/25 shrink-0" aria-hidden />
            <div className="hidden sm:block">
              <p className="font-serif text-lg font-semibold tracking-tight text-white/95">
                Trip recommendations
              </p>
              <p className="text-xs text-white/70 font-medium tracking-wide">
                Internal tool
              </p>
            </div>
          </div>
          <nav className="flex gap-1 p-1 rounded-xl bg-akshar-800/60 backdrop-blur-sm border border-white/10 self-start sm:self-auto">
            {NAV.map(({ id, label }) => (
              <button
                key={id}
                type="button"
                onClick={() => {
                  if (id === 'new-trip') {
                    setTripEditPrefill(null)
                  }
                  setPage(id)
                }}
                className={
                  page === id
                    ? 'rounded-lg bg-white text-akshar-800 px-4 py-2 text-sm font-semibold shadow-sm'
                    : 'rounded-lg px-4 py-2 text-sm font-medium text-white/85 hover:text-white hover:bg-white/10 transition-colors'
                }
              >
                {label}
              </button>
            ))}
          </nav>
        </div>
      </header>

      <main className="flex-1">
        {page === 'new-trip' && (
          <NewTrip
            onComplete={handleTripComplete}
            editPrefill={tripEditPrefill}
            prefillKey={tripPrefillKey}
            onPrefillConsumed={clearTripPrefill}
          />
        )}
        {page === 'review' && (
          <ReviewRecs
            trip={tripResult}
            onBack={handleNewTripStartOver}
            onEditTrip={handleEditTripFromReview}
          />
        )}
        {page === 'inventory' && <Inventory />}
      </main>

      <footer className="border-t border-slate-200/80 bg-white/80 backdrop-blur-sm mt-auto">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 py-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 text-xs text-slate-500">
          <span>Akshar Travels · akshartours.us</span>
          <span className="text-slate-400">Curated recommendations for your clients</span>
        </div>
      </footer>
    </div>
  )
}
