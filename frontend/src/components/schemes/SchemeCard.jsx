import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  ExternalLink,
  MessageSquareText,
  Sparkles,
} from 'lucide-react'
import { useLanguage } from '../../contexts/LanguageContext'
import { SCHEME_CATEGORIES } from '../../data/schemesData'

export default function SchemeCard({ scheme }) {
  const { language } = useLanguage()
  const navigate = useNavigate()
  const [expanded, setExpanded] = useState(false)

  const categoryObj = SCHEME_CATEGORIES.find((c) => c.id === scheme.category)
  const categoryLabel = categoryObj ? categoryObj.label[language] || categoryObj.label.en : ''
  const title = scheme.title[language] || scheme.title.en
  const shortDescription = scheme.shortDescription[language] || scheme.shortDescription.en
  const benefit = scheme.benefit[language] || scheme.benefit.en
  const eligibility = scheme.eligibility[language] || scheme.eligibility.en
  const documents = scheme.documentsRequired[language] || scheme.documentsRequired.en || []

  const handleAskChatbot = () => {
    const question =
      language === 'te'
        ? `"${title}" పథకం అర్హతలు, ప్రయోజనాలు మరియు దరఖాస్తు విధానం గురించి వివరించండి.`
        : `Please explain the eligibility, benefits, and how to apply for the "${title}" scheme.`

    navigate('/chatbot', {
      state: {
        prefillQuestion: question,
      },
    })
  }

  return (
    <article className="rounded-2xl border border-[#E6E2D3] bg-[#FAFAF5] shadow-xs hover:border-[#C5BEA5] transition-colors duration-150 flex flex-col overflow-hidden">
      <div className="p-5 flex-1 flex flex-col gap-3.5 bg-white">
        <div className="flex items-start justify-between gap-2">
          <span className="inline-flex items-center rounded-full bg-[#E9F2EC] border border-[#143A26]/10 px-3 py-0.5 text-xs font-semibold text-[#143A26]">
            {categoryLabel}
          </span>
        </div>

        <div>
          <h2 className="text-lg font-bold text-[#143A26] leading-snug">{title}</h2>
          <p className="mt-1.5 text-sm text-gray-600 leading-relaxed">{shortDescription}</p>
        </div>

        {/* Key Benefit Highlight */}
        <div className="rounded-xl border border-[#D1FADF] bg-[#ECFDF3] p-3.5 mt-auto">
          <p className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-[#143A26] mb-1">
            <Sparkles className="h-3.5 w-3.5 text-[#1B4332]" />
            {language === 'te' ? 'ప్రధాన ప్రయోజనం' : 'Key Benefit'}
          </p>
          <p className="text-sm font-medium text-[#1C241E] leading-relaxed">{benefit}</p>
        </div>
      </div>

      {/* Expandable Details */}
      {expanded && (
        <div className="px-5 py-4 border-t border-[#E6E2D3] bg-[#FAFAF5] space-y-4">
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wide text-[#143A26] mb-1.5">
              {language === 'te' ? 'అర్హత ప్రమాణాలు' : 'Eligibility Criteria'}
            </h3>
            <p className="text-sm text-gray-700 leading-relaxed">{eligibility}</p>
          </div>

          <div>
            <h3 className="text-xs font-bold uppercase tracking-wide text-[#143A26] mb-2">
              {language === 'te' ? 'అవసరమైన పత్రాలు' : 'Required Documents'}
            </h3>
            <ul className="space-y-1.5">
              {documents.map((doc, idx) => (
                <li key={idx} className="flex items-start gap-2 text-sm text-gray-700">
                  <CheckCircle2 className="h-4 w-4 text-[#1B4332] shrink-0 mt-0.5" />
                  <span>{doc}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="pt-1">
            <a
              href={scheme.officialUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex h-10 items-center justify-center gap-2 rounded-xl bg-[#1B4332] px-4 text-sm font-semibold text-white hover:bg-[#143326] transition-colors duration-150"
            >
              <span>{language === 'te' ? 'అధికారిక పోర్టల్' : 'Official Portal'}</span>
              <ExternalLink className="h-4 w-4" />
            </a>
          </div>
        </div>
      )}

      {/* Action Footer */}
      <div className="px-5 py-3 border-t border-[#E6E2D3] bg-[#FAFAF5] flex flex-wrap items-center justify-between gap-2">
        <button
          type="button"
          onClick={() => setExpanded((prev) => !prev)}
          className="inline-flex items-center gap-1.5 text-xs sm:text-sm font-semibold text-[#143A26] hover:text-[#1B4332] cursor-pointer"
        >
          <span>
            {expanded
              ? language === 'te'
                ? 'వివరాలు దాచు'
                : 'Hide Details'
              : language === 'te'
                ? 'వివరాలు & అర్హత చూడండి'
                : 'View Details & Eligibility'}
          </span>
          {expanded ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
        </button>

        <button
          type="button"
          onClick={handleAskChatbot}
          className="inline-flex items-center gap-1.5 rounded-xl border border-[#1B4332]/25 bg-white px-3 py-1.5 text-xs font-semibold text-[#143A26] hover:bg-[#E9F2EC] transition-colors duration-150 cursor-pointer"
        >
          <MessageSquareText className="h-3.5 w-3.5" />
          <span>
            {language === 'te' ? 'చాట్‌బాట్‌ను అడగండి' : 'Ask Chatbot About This Scheme'}
          </span>
        </button>
      </div>
    </article>
  )
}
