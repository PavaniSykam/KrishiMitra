import { useMemo, useState } from 'react'
import { Info, Landmark, Loader2, MessageSquareText, Search, Send } from 'lucide-react'
import { useLanguage } from '../contexts/LanguageContext'
import { SCHEMES_DATA, SCHEME_CATEGORIES } from '../data/schemesData'
import { askSchemesChat } from '../services/schemesService'
import SchemeCard from '../components/schemes/SchemeCard'

export default function SchemesPage() {
  const { language } = useLanguage()
  const [searchQuery, setSearchQuery] = useState('')
  const [selectedCategory, setSelectedCategory] = useState('all')
  const [schemeQuestion, setSchemeQuestion] = useState('')
  const [asking, setAsking] = useState(false)
  const [schemeReply, setSchemeReply] = useState(null)
  const [schemeError, setSchemeError] = useState('')

  const handleAskSchemes = async (e) => {
    e.preventDefault()
    setSchemeError('')
    setSchemeReply(null)
    setAsking(true)
    try {
      const res = await askSchemesChat(schemeQuestion, language)
      setSchemeReply(res)
    } catch (err) {
      setSchemeError(err?.message || 'Unable to process your question right now.')
    } finally {
      setAsking(false)
    }
  }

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

      {/* Ask Schemes AI (POST /schemes/chat) */}
      <section className="rounded-2xl border border-[#E6E2D3] bg-[#FAFAF5] shadow-xs p-5 space-y-3">
        <div className="flex items-center gap-2">
          <MessageSquareText className="h-5 w-5 text-[#1B4332]" />
          <h2 className="text-base font-bold text-[#143A26]">
            {language === 'te' ? 'పథకాలపై AI ను అడగండి' : 'Ask Schemes Assistant'}
          </h2>
        </div>

        <form onSubmit={handleAskSchemes} className="flex flex-col sm:flex-row gap-2.5">
          <input
            type="text"
            value={schemeQuestion}
            onChange={(e) => setSchemeQuestion(e.target.value)}
            placeholder={
              language === 'te'
                ? 'ఉదా: PM-KISAN అర్హతలు ఏమిటి?'
                : 'e.g., Who is eligible for PM-KISAN or PMFBY?'
            }
            disabled={asking}
            className="flex-1 h-11 rounded-xl border border-[#E6E2D3] bg-white px-4 text-sm text-gray-900 placeholder:text-gray-400 focus:outline-none focus:ring-2 focus:ring-[#1B4332]/25 focus:border-[#1B4332]"
          />
          <button
            type="submit"
            disabled={asking}
            className="inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-[#1B4332] px-5 text-sm font-semibold text-white hover:bg-[#143326] transition-colors duration-150 cursor-pointer disabled:opacity-60"
          >
            {asking ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
            <span>{language === 'te' ? 'అడగండి' : 'Ask'}</span>
          </button>
        </form>

        {schemeError && (
          <p className="text-xs font-medium text-red-700 bg-red-50 border border-red-200 rounded-xl px-3.5 py-2.5">
            {schemeError}
          </p>
        )}

        {schemeReply && (
          <div
            className={`flex items-start gap-2.5 rounded-xl border px-4 py-3 text-xs sm:text-sm leading-relaxed ${
              schemeReply.isStub
                ? 'border-[#DBEAFE] bg-[#EFF6FF] text-[#1E3A8A]'
                : 'border-[#D1FADF] bg-[#ECFDF3] text-[#143A26]'
            }`}
          >
            <Info className="h-4 w-4 shrink-0 mt-0.5" />
            <p>{schemeReply.message}</p>
          </div>
        )}
      </section>
    </div>
  )
}
