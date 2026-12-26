import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ChevronDown, LogOut, User } from 'lucide-react'
import logoImg from '../../assets/logo.png'
import farmerAvatarImg from '../../assets/farmer-avatar.png'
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
    <header className="sticky top-0 z-30 h-16 bg-white border-b border-[#E6E2D3]">
      <div className="h-full px-3 sm:px-6 flex items-center justify-between gap-2 sm:gap-4 overflow-x-clip">
        <Link to="/dashboard" className="flex items-center gap-2 sm:gap-2.5 shrink-0">
          <img
            src={logoImg}
            alt={t.brand}
            className="w-8 h-8 object-contain rounded-lg shrink-0"
          />
          <div className="shrink-0">
            <span className="block text-sm sm:text-lg font-bold tracking-tight text-[#143A26] leading-tight whitespace-nowrap">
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
              className="flex items-center gap-1.5 sm:gap-2 rounded-lg border border-[#E6E2D3] bg-[#F8F6EE] px-1.5 sm:px-2 py-1 hover:bg-[#EFECE0] transition-colors duration-150 cursor-pointer"
              aria-expanded={menuOpen}
              aria-haspopup="menu"
            >
              <img
                src={farmerAvatarImg}
                alt={displayName}
                className="w-8 h-8 rounded-full object-cover shrink-0 border border-[#E6E2D3]"
              />
              <span className="hidden md:block text-sm font-medium text-gray-800 max-w-[130px] truncate">
                {displayName}
              </span>
              <ChevronDown className="hidden sm:block h-4 w-4 text-gray-500" />
            </button>

            {menuOpen && (
              <div
                className="absolute right-0 mt-2 w-52 rounded-xl border border-[#E6E2D3] bg-white py-1.5 shadow-sm z-40"
                role="menu"
              >
                <div className="px-3.5 py-2 border-b border-[#E6E2D3]">
                  <p className="text-sm font-semibold text-gray-900 truncate">{displayName}</p>
                  <p className="text-xs text-gray-500 truncate">{user?.identifier || ''}</p>
                </div>
                <Link
                  to="/profile"
                  onClick={() => setMenuOpen(false)}
                  className="flex items-center gap-2.5 px-3.5 py-2.5 text-sm text-gray-700 hover:bg-[#F8F6EE] transition-colors duration-150"
                  role="menuitem"
                >
                  <User className="h-4 w-4 text-[#143A26]" />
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
