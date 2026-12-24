import { useRef, useState } from 'react'
import { AlertCircle, UploadCloud } from 'lucide-react'
import { useLanguage } from '../../contexts/LanguageContext'

const ACCEPTED_TYPES = ['image/jpeg', 'image/png', 'image/webp']
const MAX_SIZE_BYTES = 5 * 1024 * 1024 // 5 MB

export default function ImageUploader({ onImageSelect, disabled = false }) {
  const { language } = useLanguage()
  const inputRef = useRef(null)
  const [isDragging, setIsDragging] = useState(false)
  const [error, setError] = useState('')

  const validateAndSelect = (file) => {
    setError('')
    if (!file) return

    if (!ACCEPTED_TYPES.includes(file.type)) {
      setError(
        language === 'te'
          ? 'దయచేసి .jpg, .png, లేదా .webp ఫోటోలను మాత్రమే అప్‌లోడ్ చేయండి.'
          : 'Please upload a valid .jpg, .png, or .webp image file.'
      )
      return
    }

    if (file.size > MAX_SIZE_BYTES) {
      setError(
        language === 'te'
          ? 'ఫైల్ పరిమాణం 5MB కంటే తక్కువగా ఉండాలి.'
          : 'Image size must be 5 MB or smaller.'
      )
      return
    }

    onImageSelect(file)
  }

  const handleDrop = (event) => {
    event.preventDefault()
    setIsDragging(false)
    if (disabled) return
    const file = event.dataTransfer.files?.[0]
    validateAndSelect(file)
  }

  const handleChange = (event) => {
    const file = event.target.files?.[0]
    validateAndSelect(file)
    event.target.value = ''
  }

  return (
    <div>
      <div
        role="button"
        tabIndex={0}
        onClick={() => !disabled && inputRef.current?.click()}
        onKeyDown={(e) => {
          if ((e.key === 'Enter' || e.key === ' ') && !disabled) {
            e.preventDefault()
            inputRef.current?.click()
          }
        }}
        onDragOver={(e) => {
          e.preventDefault()
          if (!disabled) setIsDragging(true)
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={handleDrop}
        className={`flex flex-col items-center justify-center rounded-2xl border-2 border-dashed p-6 sm:p-8 text-center transition-colors duration-150 cursor-pointer ${
          isDragging
            ? 'border-[#1B4332] bg-[#E9F2EC]'
            : 'border-[#2D6A4F]/50 bg-[#F8F6EE] hover:border-[#1B4332] hover:bg-[#E9F2EC]/60'
        } ${disabled ? 'opacity-60 cursor-not-allowed' : ''}`}
      >
        <span className="inline-flex h-12 w-12 items-center justify-center rounded-full bg-[#E9F2EC] text-[#143A26] mb-3">
          <UploadCloud className="h-6 w-6" />
        </span>
        <p className="text-sm font-semibold text-gray-900">
          {language === 'te'
            ? 'ఆకు ఫోటోను ఇక్కడ డ్రాగ్ చేయండి'
            : 'Drag & drop crop leaf photo here'}
        </p>
        <p className="mt-1 text-xs text-gray-500">JPG, PNG, WEBP • 5 MB</p>
        <span className="mt-4 inline-flex items-center justify-center rounded-xl bg-[#1B4332] px-4 py-2 text-xs font-semibold text-white hover:bg-[#143326] transition-colors duration-150">
          {language === 'te' ? 'ఫైల్ ఎంచుకోండి' : 'Choose File'}
        </span>
        <input
          ref={inputRef}
          type="file"
          accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
          onChange={handleChange}
          className="hidden"
          disabled={disabled}
        />
      </div>

      {error && (
        <div className="mt-2.5 flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs font-medium text-red-800">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
    </div>
  )
}
