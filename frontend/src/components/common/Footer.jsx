import { useLanguage } from '../../contexts/LanguageContext'

export default function Footer() {
  const { t } = useLanguage()

  return (
    <footer className="border-t border-[#E5E7EB] bg-white py-4 px-4 sm:px-6 text-center sm:text-left">
      <div className="max-w-6xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-gray-500">
        <p>{t.footer.note}</p>
        <p>{t.footer.advisory}</p>
      </div>
    </footer>
  )
}
