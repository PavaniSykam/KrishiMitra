import { ImageIcon, Trash2 } from 'lucide-react'
import { useLanguage } from '../../contexts/LanguageContext'

function formatFileSize(bytes = 0) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export default function ImagePreview({ file, previewUrl, onRemove, disabled = false }) {
  const { language } = useLanguage()

  if (!file || !previewUrl) return null

  return (
    <div className="rounded-xl border border-[#E5E7EB] bg-white overflow-hidden">
      <div className="relative bg-[#F8FAF7]">
        <img
          src={previewUrl}
          alt={file.name}
          className="w-full h-56 sm:h-64 object-contain"
        />
      </div>
      <div className="flex items-center justify-between gap-3 px-4 py-3 border-t border-[#E5E7EB]">
        <div className="flex items-center gap-2.5 min-w-0">
          <ImageIcon className="h-4 w-4 text-[#166534] shrink-0" />
          <div className="min-w-0">
            <p className="text-sm font-medium text-gray-900 truncate">{file.name}</p>
            <p className="text-xs text-gray-500">{formatFileSize(file.size)}</p>
          </div>
        </div>
        <button
          type="button"
          onClick={onRemove}
          disabled={disabled}
          className="inline-flex items-center gap-1.5 rounded-lg border border-[#E5E7EB] px-3 py-1.5 text-xs font-medium text-red-700 hover:bg-red-50 transition-colors cursor-pointer disabled:opacity-50"
        >
          <Trash2 className="h-3.5 w-3.5" />
          {language === 'te' ? 'తొలగించు' : 'Remove'}
        </button>
      </div>
    </div>
  )
}
