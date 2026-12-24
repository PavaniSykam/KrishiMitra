import { useLanguage } from '../../contexts/LanguageContext'

export default function Footer() {
  const { t } = useLanguage()

  return (
    <footer className="border-t border-[#E6E2D3] bg-[#F8F6EE] py-4 px-4 sm:px-6 text-center sm:text-left">
      <div className="max-w-6xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-gray-500">
        <p>{t.footer.note}</p>
        <p>{t.footer.advisory}</p>
      </div>
    </footer>
  )
}
