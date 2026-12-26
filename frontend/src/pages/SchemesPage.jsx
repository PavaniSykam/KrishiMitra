import { useMemo, useState } from 'react'
import { Landmark, Search } from 'lucide-react'
import { useLanguage } from '../contexts/LanguageContext'
import { SCHEMES_DATA, SCHEME_CATEGORIES } from '../data/schemesData'
import SchemeCard from '../components/schemes/SchemeCard'

export default function SchemesPage() {
  const { language } = useLanguage()
  const [searchQuery, setSearchQuery] = useState('')
  const [selectedCategory, setSelectedCategory] = useState('all')

  const filteredSchemes = useMemo(() => {
    const q = searchQuery.trim().toLowerCase()
    return SCHEMES_DATA.filter((scheme) => {
      const matchesCategory = selectedCategory === 'all' || scheme.category === selectedCategory
      if (!matchesCategory) return false
      if (!q) return true

      const searchable = [
        scheme.title.en,
        scheme.title.te,
        scheme.shortDescription.en,
        scheme.shortDescription.te,
        scheme.benefit.en,
        scheme.benefit.te,
        scheme.eligibility.en,
      ]
        .join(' ')
        .toLowerCase()

      return searchable.includes(q)
    })
  }, [searchQuery, selectedCategory])

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#143A26]">
          {language === 'te' ? 'ప్రభుత్వ పథకాలు' : 'Government Schemes'}
        </h1>
        <p className="mt-1 text-sm text-gray-600">
          {language === 'te'
            ? 'భారతీయ మరియు ఆంధ్రప్రదేశ్ రైతుల కోసం ప్రధాన వ్యవసాయ సంక్షేమ పథకాలు.'
            : 'Key central and Andhra Pradesh welfare schemes to support your farm.'}
        </p>
      </div>

      {/* Search & Category Chips */}
      <div className="rounded-2xl border border-[#E6E2D3] bg-white/90 backdrop-blur-sm shadow-xs p-4 space-y-3.5">
        <div className="relative">
          <Search className="h-4 w-4 text-gray-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder={
              language === 'te'
                ? 'పథకం పేరు లేదా కీవర్డ్ ద్వారా వెతకండి...'
                : 'Search by scheme name or keyword...'
            }
            className="w-full h-11 rounded-xl border border-[#E6E2D3] bg-[#FAFAF5] pl-10 pr-4 text-sm text-gray-900 placeholder:text-gray-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#1B4332]/25 focus:border-[#1B4332]"
          />
        </div>

        <div className="flex flex-wrap gap-2" role="group" aria-label="Scheme categories">
          {SCHEME_CATEGORIES.map((category) => {
            const active = selectedCategory === category.id
            return (
              <button
                key={category.id}
                type="button"
                onClick={() => setSelectedCategory(category.id)}
                className={`rounded-full border px-3.5 py-1.5 text-xs sm:text-sm font-medium transition-colors duration-150 cursor-pointer ${
                  active
                    ? 'bg-[#1B4332] border-[#1B4332] text-white'
                    : 'bg-[#FAFAF5] border-[#E6E2D3] text-gray-700 hover:border-[#C5BEA5]'
                }`}
              >
                {category.label[language] || category.label.en}
              </button>
            )
          })}
        </div>
      </div>

      {/* Scheme Cards Grid */}
      {filteredSchemes.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-[#C5BEA5] bg-white/90 p-12 text-center">
          <span className="inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-[#E9F2EC] text-[#143A26] mb-3">
            <Landmark className="h-6 w-6" />
          </span>
          <h2 className="text-base font-bold text-gray-900">
            {language === 'te' ? 'సరిపోయే పథకాలు లేవు' : 'No matching schemes found'}
          </h2>
          <p className="mt-1 text-sm text-gray-600">
            {language === 'te'
              ? 'సెర్చ్ పదం లేదా వర్గాన్ని మార్చి చూడండి.'
              : 'Try adjusting your search keyword or selecting another category.'}
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5 items-start">
          {filteredSchemes.map((scheme) => (
            <SchemeCard key={scheme.id} scheme={scheme} />
          ))}
        </div>
      )}
    </div>
  )
}
