import { NavLink, useNavigate } from 'react-router-dom'
import { Activity, CloudSun, FileText, Home, Landmark, Leaf, LogOut, MessageSquareText, ScanSearch, User } from 'lucide-react'
import logoImg from '../../assets/logo.png'
import { useAuth } from '../../contexts/authContextStore'
import { useLanguage } from '../../contexts/languageUtils'
import { useToast } from './toastContext'

export default function Sidebar() {
  const { logout } = useAuth()
  const { t, language } = useLanguage()
  const { showToast } = useToast()
  const navigate = useNavigate()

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
    { to: '/health-monitor', label: t.nav.healthMonitor, mobileLabel: language === 'te' ? 'ఆరోగ్యం' : 'Health', icon: Activity },
    { to: '/weather', label: t.nav.weather, mobileLabel: language === 'te' ? 'వాతావరణం' : 'Weather', icon: CloudSun },
    { to: '/schemes', label: t.nav.schemes, mobileLabel: language === 'te' ? 'పథకాలు' : 'Schemes', icon: Landmark },
    { to: '/reports', label: t.nav.reports, mobileLabel: t.nav.reports, icon: FileText },
    { to: '/profile', label: t.nav.profile, mobileLabel: t.nav.profile, icon: User },
  ]

  const handleLogout = async () => {
    await logout()
    showToast(
      language === 'te' ? 'మీరు లాగ్ అవుట్ అయ్యారు.' : 'Signed out successfully.',
      'success'
    )
    navigate('/login')
  }

  return (
    <>
      {/* Desktop Deep Forest Sidebar */}
      <aside className="relative overflow-hidden hidden lg:flex lg:flex-col lg:w-60 lg:shrink-0 bg-[#143A26] text-white min-h-[calc(100vh-4rem)]">
        <div className="relative z-10 flex items-center gap-2.5 px-5 pt-5 pb-2 border-b border-white/10">
          <img src={logoImg} alt={t.brand} className="w-8 h-8 object-contain rounded-lg shrink-0" />
          <span className="text-base font-bold tracking-tight text-white">{t.brand}</span>
        </div>

        <nav className="relative z-10 p-4 flex flex-col gap-1.5" aria-label="Main navigation">
          {navItems.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl px-3.5 py-3 text-sm font-medium transition-colors duration-150 ${
                  isActive
                    ? 'bg-[#2A5C40] text-white font-semibold'
                    : 'text-white/80 hover:bg-[#1E4D33] hover:text-white'
                }`
              }
            >
              <Icon className="h-5 w-5 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="relative z-10 mt-auto p-4 space-y-3 border-t border-white/10">
          <div className="rounded-xl bg-[#1D4B32]/90 px-3.5 py-3">
            <p className="text-xs font-semibold text-[#FDE68A]">{t.home.disclaimerTitle}</p>
            <p className="mt-1 text-xs leading-relaxed text-white/75">{t.footer.advisory}</p>
          </div>

          <button
            type="button"
            onClick={handleLogout}
            className="w-full flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium text-white/85 hover:bg-[#2A5C40] hover:text-white transition-colors duration-150 cursor-pointer"
          >
            <LogOut className="h-5 w-5 shrink-0" />
            <span>{t.nav.logout}</span>
          </button>
        </div>

        {/* Subtle decorative leaf accent */}
        <Leaf
          aria-hidden="true"
          className="pointer-events-none absolute -bottom-6 -right-6 h-32 w-32 text-white/[0.06] rotate-12"
        />
      </aside>

      {/* Mobile Bottom Navigation */}
      <nav
        className="lg:hidden fixed bottom-0 inset-x-0 z-30 border-t border-[#1D4B32] bg-[#143A26] px-1 py-1.5 grid grid-cols-5 gap-0.5"
        aria-label="Mobile navigation"
      >
        {navItems.map(({ to, label, mobileLabel, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            aria-label={label}
            className={({ isActive }) =>
              `flex flex-col items-center justify-center gap-1 rounded-xl py-2 px-1 text-[11px] font-medium transition-colors duration-150 ${
                isActive ? 'bg-[#2A5C40] text-white font-semibold' : 'text-white/75 hover:text-white'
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
