import { CROP_OPTIONS } from '../../services/diagnosisService'
import { useLanguage } from '../../contexts/LanguageContext'

export default function CropSelector({ value, onChange, disabled = false }) {
  const { language, t } = useLanguage()

  return (
    <div>
      <label htmlFor="crop-selector" className="block text-sm font-semibold text-gray-900 mb-2">
        {t.diagnosis.cropLabel}
      </label>
      <select
        id="crop-selector"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        disabled={disabled}
        className="w-full h-11 rounded-xl border border-[#E5E7EB] bg-white px-3.5 text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-[#166534]/30 focus:border-[#166534] disabled:bg-gray-50"
      >
        {CROP_OPTIONS.map((crop) => (
          <option key={crop.value} value={crop.value}>
            {crop.label[language] || crop.label.en}
          </option>
        ))}
      </select>
    </div>
  )
}
