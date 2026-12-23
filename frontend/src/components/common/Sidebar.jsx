import { NavLink } from 'react-router-dom'
import { FileText, Home, MessageSquareText, ScanSearch, User } from 'lucide-react'
import { useLanguage } from '../../contexts/LanguageContext'

export default function Sidebar() {
  const { t, language } = useLanguage()

  const navItems = [
    { to: '/', label: t.nav.home, mobileLabel: t.nav.home, icon: Home, end: true },
    {
      to: '/diagnosis',
      label: t.nav.diagnosis,
      mobileLabel: language === 'te' ? 'నిర్ధారణ' : 'Diagnose',
      icon: ScanSearch,
    },
    {
      to: '/chatbot',
      label: t.nav.chatbot,
      mobileLabel: language === 'te' ? 'చాట్' : 'Chatbot',
      icon: MessageSquareText,
    },
    { to: '/reports', label: t.nav.reports, mobileLabel: t.nav.reports, icon: FileText },
    { to: '/profile', label: t.nav.profile, mobileLabel: t.nav.profile, icon: User },
  ]

  return (
    <>
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:flex-col lg:w-60 lg:shrink-0 border-r border-[#E5E7EB] bg-white min-h-[calc(100vh-4rem)]">
        <nav className="p-4 flex flex-col gap-1.5" aria-label="Main navigation">
          {navItems.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl px-3.5 py-3 text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-[#DCFCE7] text-[#166534]'
                    : 'text-gray-700 hover:bg-[#F8FAF7] hover:text-gray-900'
                }`
              }
            >
              <Icon className="h-5 w-5 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="mt-auto p-4">
          <div className="rounded-xl border border-[#E5E7EB] bg-[#F8FAF7] p-3.5">
            <p className="text-xs font-semibold text-[#166534]">{t.home.disclaimerTitle}</p>
            <p className="mt-1 text-xs leading-relaxed text-gray-600">{t.footer.advisory}</p>
          </div>
        </div>
      </aside>

      {/* Mobile Bottom Navigation */}
      <nav
        className="lg:hidden fixed bottom-0 inset-x-0 z-30 border-t border-[#E5E7EB] bg-white px-1 py-1.5 grid grid-cols-5 gap-0.5"
        aria-label="Mobile navigation"
      >
        {navItems.map(({ to, label, mobileLabel, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            aria-label={label}
            className={({ isActive }) =>
              `flex flex-col items-center justify-center gap-1 rounded-lg py-2 px-1 text-[11px] font-medium transition-colors ${
                isActive ? 'text-[#166534] bg-[#F0FDF4]' : 'text-gray-600 hover:text-gray-900'
              }`
            }
          >
            <Icon className="h-5 w-5 shrink-0" />
            <span className="sm:hidden truncate max-w-full">{mobileLabel}</span>
            <span className="hidden sm:inline truncate max-w-full">{label}</span>
          </NavLink>
        ))}
      </nav>
    </>
  )
}
