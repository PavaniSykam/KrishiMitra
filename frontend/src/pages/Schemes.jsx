import { useMemo, useState } from 'react'
import { AlertTriangle, Landmark, Search } from 'lucide-react'
import SchemeCard from '../components/schemes/SchemeCard'
import { useLanguage } from '../contexts/languageUtils'
import { filterSchemes, SCHEMES_CATALOGUE } from '../data/schemesCatalogue'

export default function Schemes() {
  const { t } = useLanguage()
  const [search, setSearch] = useState('')
  const [activeFilter, setActiveFilter] = useState('all')

  const filters = [
    { id: 'all', label: t.schemes.filterAll },
    { id: 'central', label: t.schemes.filterCentral },
    { id: 'andhra_pradesh', label: t.schemes.filterAP },
    { id: 'telangana', label: t.schemes.filterTG },
  ]

  const visibleSchemes = useMemo(
    () => filterSchemes(SCHEMES_CATALOGUE, { search, filter: activeFilter }),
    [search, activeFilter]
  )

  return (
    <div className="space-y-6">
      <header className="rounded-2xl border border-[#E6E2D3] bg-white p-5 sm:p-6 shadow-xs">
        <div className="flex items-start gap-3.5">
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#E9F2EC] text-[#1B4332]">
            <Landmark className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-[#1C241E]">{t.schemes.title}</h1>
            <p className="mt-1 text-sm text-gray-600 leading-relaxed">{t.schemes.subtitle}</p>
          </div>
        </div>

        <div className="mt-4 flex items-start gap-2.5 rounded-xl border border-[#D97706]/40 bg-[#FEF6E0] px-4 py-3 text-xs sm:text-sm text-amber-950">
          <AlertTriangle className="h-4 w-4 mt-0.5 shrink-0 text-[#D97706]" />
          <p className="leading-relaxed">{t.schemes.portalNotice}</p>
        </div>
      </header>

      <section className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="relative flex-1 max-w-md">
          <Search className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder={t.schemes.searchPlaceholder}
            aria-label={t.schemes.searchPlaceholder}
            className="w-full rounded-xl border border-[#E6E2D3] bg-white py-2.5 pl-10 pr-4 text-sm text-[#1C241E] placeholder:text-gray-400 focus:border-[#1B4332] focus:outline-none"
          />
        </div>

        <div className="flex flex-wrap gap-2" role="group" aria-label={t.schemes.filterGroupLabel}>
          {filters.map((f) => {
            const selected = activeFilter === f.id
            return (
              <button
                key={f.id}
                type="button"
                onClick={() => setActiveFilter(f.id)}
                className={`rounded-xl px-3.5 py-2 text-xs sm:text-sm font-semibold transition-colors cursor-pointer ${
                  selected
                    ? 'bg-[#1B4332] text-white'
                    : 'bg-white text-[#1C241E] border border-[#E6E2D3] hover:bg-[#E9F2EC]'
                }`}
              >
                {f.label}
              </button>
            )
          })}
        </div>
      </section>

      {visibleSchemes.length === 0 ? (
        <div className="rounded-2xl border border-[#E6E2D3] bg-white p-8 text-center text-sm text-gray-600">
          {t.schemes.emptyState}
        </div>
      ) : (
        <section className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {visibleSchemes.map((scheme) => (
            <SchemeCard key={scheme.scheme_id} scheme={scheme} />
          ))}
        </section>
      )}
    </div>
  )
}
