import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ChevronDown, LogOut, Sprout, User } from 'lucide-react'
import { useAuth } from '../../contexts/AuthContext'
import { useLanguage } from '../../contexts/LanguageContext'
import LanguageSelector from './LanguageSelector'
import { useToast } from './Toast'

export default function Navbar() {
  const { user, logout } = useAuth()
  const { t, language } = useLanguage()
  const { showToast } = useToast()
  const navigate = useNavigate()
  const [menuOpen, setMenuOpen] = useState(false)
  const dropdownRef = useRef(null)

  useEffect(() => {
    const handleClickOutside = (event) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setMenuOpen(false)
      }
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  const handleLogout = async () => {
    setMenuOpen(false)
    await logout()
    showToast(language === 'te' ? 'మీరు లాగ్ అవుట్ అయ్యారు.' : 'Signed out successfully.', 'success')
    navigate('/login')
  }

  const displayName = user?.fullName || (language === 'te' ? 'రైతు' : 'Farmer')
  const initials = displayName
    .split(' ')
    .map((p) => p[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()

  return (
    <header className="sticky top-0 z-30 h-16 bg-white border-b border-[#E5E7EB]">
      <div className="h-full px-3 sm:px-6 flex items-center justify-between gap-2 sm:gap-4 overflow-x-clip">
        <Link to="/" className="flex items-center gap-2 sm:gap-2.5 shrink-0">
          <span className="inline-flex h-8 w-8 sm:h-9 sm:w-9 shrink-0 items-center justify-center rounded-lg bg-[#166534] text-white">
            <Sprout className="h-4 w-4 sm:h-5 sm:w-5" />
          </span>
          <div className="shrink-0">
            <span className="block text-sm sm:text-lg font-bold tracking-tight text-[#166534] leading-tight whitespace-nowrap">
              {t.brand}
            </span>
            <span className="hidden sm:block text-[11px] text-gray-500 leading-tight whitespace-nowrap">
              {t.tagline}
            </span>
          </div>
        </Link>

        <div className="flex items-center gap-2 sm:gap-3 shrink-0">
          <LanguageSelector />

          <div className="relative shrink-0" ref={dropdownRef}>
            <button
              type="button"
              onClick={() => setMenuOpen((prev) => !prev)}
              className="flex items-center gap-1.5 sm:gap-2 rounded-lg border border-[#E5E7EB] bg-white px-2 sm:px-2.5 py-1.5 hover:bg-[#F8FAF7] transition-colors cursor-pointer"
              aria-expanded={menuOpen}
              aria-haspopup="menu"
            >
              <span className="inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#DCFCE7] text-[#166534] text-xs font-bold">
                {initials}
              </span>
              <span className="hidden md:block text-sm font-medium text-gray-800 max-w-[130px] truncate">
                {displayName}
              </span>
              <ChevronDown className="hidden sm:block h-4 w-4 text-gray-500" />
            </button>

            {menuOpen && (
              <div
                className="absolute right-0 mt-2 w-52 rounded-xl border border-[#E5E7EB] bg-white py-1.5 shadow-sm z-40"
                role="menu"
              >
                <div className="px-3.5 py-2 border-b border-[#E5E7EB]">
                  <p className="text-sm font-semibold text-gray-900 truncate">{displayName}</p>
                  <p className="text-xs text-gray-500 truncate">{user?.identifier || ''}</p>
                </div>
                <Link
                  to="/profile"
                  onClick={() => setMenuOpen(false)}
                  className="flex items-center gap-2.5 px-3.5 py-2.5 text-sm text-gray-700 hover:bg-[#F8FAF7] transition-colors"
                  role="menuitem"
                >
                  <User className="h-4 w-4 text-[#166534]" />
                  {t.nav.profile}
                </Link>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="w-full flex items-center gap-2.5 px-3.5 py-2.5 text-sm text-red-700 hover:bg-red-50 transition-colors cursor-pointer"
                  role="menuitem"
                >
                  <LogOut className="h-4 w-4" />
                  {t.nav.logout}
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    </header>
  )
}
