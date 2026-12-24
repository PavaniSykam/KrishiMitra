import { Globe } from 'lucide-react'
import { useLanguage } from '../../contexts/LanguageContext'

export default function LanguageSelector({ value, onChange, compact = false, className = '' }) {
  const { language, setLanguage } = useLanguage()
  const active = value ?? language
  const handleSelect = onChange ?? setLanguage

  return (
    <div
      className={`inline-flex shrink-0 items-center rounded-lg border border-[#E6E2D3] bg-[#F8F6EE] p-0.5 ${className}`}
      role="group"
      aria-label="Language selector"
    >
      {!compact && <Globe className="hidden sm:block h-4 w-4 text-[#143A26] mx-2 shrink-0" />}
      <button
        type="button"
        onClick={() => handleSelect('en')}
        className={`px-2 py-1 sm:px-2.5 sm:py-1.5 text-xs sm:text-sm font-medium rounded-md transition-colors duration-150 cursor-pointer whitespace-nowrap ${
          active === 'en'
            ? 'bg-[#1B4332] text-white'
            : 'text-gray-700 hover:bg-white'
        }`}
        aria-pressed={active === 'en'}
      >
        English
      </button>
      <button
        type="button"
        onClick={() => handleSelect('te')}
        className={`px-2 py-1 sm:px-2.5 sm:py-1.5 text-xs sm:text-sm font-medium rounded-md transition-colors duration-150 cursor-pointer whitespace-nowrap ${
          active === 'te'
            ? 'bg-[#1B4332] text-white'
            : 'text-gray-700 hover:bg-white'
        }`}
        aria-pressed={active === 'te'}
      >
        తెలుగు
      </button>
    </div>
  )
}
