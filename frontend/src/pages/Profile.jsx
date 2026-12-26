import { useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { AlertTriangle, Eye, EyeOff, Loader2, LogOut, Pencil, Trash2 } from 'lucide-react'
import farmerAvatarImg from '../assets/farmer-avatar.png'
import { useAuth } from '../contexts/AuthContext'
import { useLanguage } from '../contexts/LanguageContext'
import { CROP_OPTIONS } from '../services/diagnosisService'
import LanguageSelector from '../components/common/LanguageSelector'
import { useToast } from '../components/common/Toast'

function getStrength(password) {
  if (!password) return { width: 0, text: '', color: 'bg-gray-200' }
  let score = 0
  if (password.length >= 8) score += 1
  if (/[A-Z]/.test(password) && /[a-z]/.test(password)) score += 1
  if (/\d/.test(password)) score += 1
  if (/[^A-Za-z0-9]/.test(password)) score += 1
  if (score <= 1) return { width: 25, text: 'Weak — use at least 8 characters', color: 'bg-red-500' }
  if (score === 2) return { width: 55, text: 'Fair — add numbers or symbols', color: 'bg-[#D97706]' }
  return { width: 100, text: 'Strong password', color: 'bg-[#1B4332]' }
}

function PasswordField({ id, label, value, onChange, error }) {
  const [show, setShow] = useState(false)
  return (
    <div>
      <label htmlFor={id} className="block text-sm font-medium text-gray-800 mb-1.5">
        {label}
      </label>
      <div className="relative">
        <input
          id={id}
          type={show ? 'text' : 'password'}
          value={value}
          onChange={onChange}
          className={`w-full h-11 rounded-xl border bg-white pl-3.5 pr-11 text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-[#1B4332]/25 focus:border-[#1B4332] ${
            error ? 'border-red-400' : 'border-[#E6E2D3]'
          }`}
        />
        <button
          type="button"
          onClick={() => setShow((prev) => !prev)}
          className="absolute right-2.5 top-1/2 -translate-y-1/2 p-1.5 text-gray-500 hover:text-gray-800 cursor-pointer"
          aria-label={show ? 'Hide password' : 'Show password'}
        >
          {show ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
        </button>
      </div>
      {error && <p className="mt-1 text-xs text-red-600">{error}</p>}
    </div>
  )
}

export default function Profile() {
  const { user, updateProfile, changePassword, logout, deleteAccount } = useAuth()
  const { language, setLanguage, t } = useLanguage()
  const { showToast } = useToast()
  const navigate = useNavigate()
  const nameInputRef = useRef(null)

  const [fullName, setFullName] = useState(user?.fullName || '')
  const [identifier, setIdentifier] = useState(user?.identifier || '')
  const [location, setLocation] = useState(user?.location || '')
  const [primaryCrops, setPrimaryCrops] = useState(user?.primaryCrops || ['Rice'])
  const [preferredLanguage, setPreferredLanguage] = useState(user?.preferredLanguage || language)
  const [savingProfile, setSavingProfile] = useState(false)

  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [pwErrors, setPwErrors] = useState({})
  const [savingPw, setSavingPw] = useState(false)

  const [showDeleteModal, setShowDeleteModal] = useState(false)
  const [deleting, setDeleting] = useState(false)

  const toggleCrop = (cropValue) => {
    setPrimaryCrops((prev) =>
      prev.includes(cropValue) ? prev.filter((c) => c !== cropValue) : [...prev, cropValue]
    )
  }

  const handleSaveProfile = async (e) => {
    e.preventDefault()
    if (!fullName.trim()) {
      showToast('Full name cannot be empty.', 'error')
      return
    }
    setSavingProfile(true)
    try {
      await updateProfile({
        fullName: fullName.trim(),
        identifier: identifier.trim(),
        location: location.trim(),
        primaryCrops,
        preferredLanguage,
      })
      setLanguage(preferredLanguage)
      showToast(
        language === 'te' ? 'ప్రొఫైల్ మార్పులు సేవ్ చేయబడ్డాయి.' : 'Profile updated successfully.',
        'success'
      )
    } catch (err) {
      showToast(err.message || 'Could not save profile.', 'error')
    } finally {
      setSavingProfile(false)
    }
  }

  const handleUpdatePassword = async (e) => {
    e.preventDefault()
    const errs = {}
    if (!currentPassword.trim()) errs.current = 'Current password is required.'
    if (newPassword.length < 8) errs.newPw = 'New password must be at least 8 characters.'
    if (newPassword !== confirmPassword) errs.confirm = 'Passwords do not match.'
    setPwErrors(errs)
    if (Object.keys(errs).length) return

    setSavingPw(true)
    try {
      await changePassword({ currentPassword, newPassword })
      setCurrentPassword('')
      setNewPassword('')
      setConfirmPassword('')
      setPwErrors({})
      showToast(
        language === 'te' ? 'పాస్‌వర్డ్ విజయవంతంగా మార్చబడింది.' : 'Password updated successfully.',
        'success'
      )
    } catch (err) {
      showToast(err.message || 'Failed to update password.', 'error')
    } finally {
      setSavingPw(false)
    }
  }

  const handleLogout = async () => {
    await logout()
    showToast(language === 'te' ? 'లాగ్ అవుట్ అయ్యారు.' : 'Signed out successfully.', 'success')
    navigate('/login')
  }

  const handleDelete = async () => {
    setDeleting(true)
    try {
      await deleteAccount()
      setShowDeleteModal(false)
      showToast(language === 'te' ? 'ఖాతా తొలగించబడింది.' : 'Account deleted.', 'info')
      navigate('/login')
    } finally {
      setDeleting(false)
    }
  }

  const strength = getStrength(newPassword)
  const displayName = user?.fullName || (language === 'te' ? 'రైతు' : 'Farmer')
  const initials = displayName
    .split(' ')
    .map((p) => p[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#143A26]">{t.profile.title}</h1>
        <p className="mt-1 text-sm text-gray-600">{t.profile.subtitle}</p>
      </div>

      {/* Three-column Card Layout */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-5 items-start">
        {/* Left Card: Avatar Summary */}
        <section className="rounded-2xl border border-[#E6E2D3] bg-white/90 backdrop-blur-sm shadow-xs p-6 text-center flex flex-col items-center">
          <img
            src={farmerAvatarImg}
            alt={displayName}
            className="w-24 h-24 rounded-full object-cover mx-auto border-4 border-[#E9F2EC] mb-4"
          />

          <h2 className="text-lg font-bold text-gray-900">{displayName}</h2>
          <p className="text-sm text-gray-500 mt-0.5 break-all">{user?.identifier || ''}</p>
          <p className="text-xs text-gray-500 mt-2">
            {t.profile.memberSince}: <strong className="text-gray-800">{user?.memberSince || '—'}</strong>
          </p>

          <button
            type="button"
            onClick={() => nameInputRef.current?.focus()}
            className="mt-5 w-full inline-flex h-10 items-center justify-center gap-2 rounded-xl border border-[#E6E2D3] bg-[#F8F6EE] px-4 text-sm font-semibold text-[#143A26] hover:bg-[#E9F2EC] transition-colors duration-150 cursor-pointer"
          >
            <Pencil className="h-4 w-4" />
            <span>{language === 'te' ? 'ప్రొఫైల్ సవరించండి' : 'Edit Profile'}</span>
          </button>

          <div className="mt-5 pt-5 border-t border-[#E6E2D3] w-full space-y-2.5">
            <button
              type="button"
              onClick={handleLogout}
              className="w-full inline-flex h-10 items-center justify-center gap-2 rounded-xl border border-[#E6E2D3] bg-white px-4 text-sm font-semibold text-gray-800 hover:bg-[#F8F6EE] transition-colors duration-150 cursor-pointer"
            >
              <LogOut className="h-4 w-4" />
              <span>{t.nav.logout}</span>
            </button>
            <button
              type="button"
              onClick={() => setShowDeleteModal(true)}
              className="w-full inline-flex h-10 items-center justify-center gap-2 rounded-xl border border-red-200 bg-red-50 px-4 text-sm font-semibold text-red-700 hover:bg-red-100 transition-colors duration-150 cursor-pointer"
            >
              <Trash2 className="h-4 w-4" />
              <span>{t.profile.deleteBtn}</span>
            </button>
          </div>
        </section>

        {/* Middle Card: Personal Information */}
        <form
          onSubmit={handleSaveProfile}
          className="rounded-2xl border border-[#E6E2D3] bg-white/90 backdrop-blur-sm shadow-xs p-5 sm:p-6 space-y-4"
        >
          <h2 className="text-base font-bold text-[#143A26] border-b border-[#E6E2D3] pb-3.5">
            {t.profile.personalDetails}
          </h2>

          <div>
            <label htmlFor="prof-name" className="block text-sm font-medium text-gray-800 mb-1.5">
              {t.profile.fullName}
            </label>
            <input
              ref={nameInputRef}
              id="prof-name"
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full h-11 rounded-xl border border-[#E6E2D3] bg-white px-3.5 text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-[#1B4332]/25 focus:border-[#1B4332]"
            />
          </div>

          <div>
            <label htmlFor="prof-id" className="block text-sm font-medium text-gray-800 mb-1.5">
              {t.profile.identifier}
            </label>
            <input
              id="prof-id"
              type="text"
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              className="w-full h-11 rounded-xl border border-[#E6E2D3] bg-white px-3.5 text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-[#1B4332]/25 focus:border-[#1B4332]"
            />
          </div>

          <div>
            <label htmlFor="prof-location" className="block text-sm font-medium text-gray-800 mb-1.5">
              {t.profile.location}
            </label>
            <input
              id="prof-location"
              type="text"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              className="w-full h-11 rounded-xl border border-[#E6E2D3] bg-white px-3.5 text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-[#1B4332]/25 focus:border-[#1B4332]"
            />
          </div>

          <div>
            <span className="block text-sm font-medium text-gray-800 mb-2">
              {t.profile.primaryCrops}
            </span>
            <div className="flex flex-wrap gap-2">
              {CROP_OPTIONS.filter((c) => c.value !== 'Other').map((crop) => {
                const selected = primaryCrops.includes(crop.value)
                return (
                  <button
                    key={crop.value}
                    type="button"
                    onClick={() => toggleCrop(crop.value)}
                    className={`rounded-full border px-3 py-1.5 text-xs font-medium transition-colors duration-150 cursor-pointer ${
                      selected
                        ? 'bg-[#1B4332] border-[#1B4332] text-white'
                        : 'bg-[#F8F6EE] border-[#E6E2D3] text-gray-700 hover:border-[#C5BEA5]'
                    }`}
                  >
                    {crop.label[language] || crop.label.en}
                  </button>
                )
              })}
            </div>
          </div>

          <div>
            <span className="block text-sm font-medium text-gray-800 mb-1.5">
              {t.profile.preferredLang}
            </span>
            <LanguageSelector value={preferredLanguage} onChange={setPreferredLanguage} />
          </div>

          <button
            type="submit"
            disabled={savingProfile}
            className="w-full inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-[#1B4332] px-5 text-sm font-semibold text-white hover:bg-[#143326] transition-colors duration-150 cursor-pointer disabled:opacity-60"
          >
            {savingProfile && <Loader2 className="h-4 w-4 animate-spin" />}
            {t.profile.saveChanges}
          </button>
        </form>

        {/* Right Card: Change Password */}
        <form
          onSubmit={handleUpdatePassword}
          className="rounded-2xl border border-[#E6E2D3] bg-white/90 backdrop-blur-sm shadow-xs p-5 sm:p-6 space-y-4"
        >
          <h2 className="text-base font-bold text-[#143A26] border-b border-[#E6E2D3] pb-3.5">
            {t.profile.security}
          </h2>

          <PasswordField
            id="cur-pw"
            label={t.profile.currentPassword}
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            error={pwErrors.current}
          />

          <div>
            <PasswordField
              id="new-pw"
              label={t.profile.newPassword}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              error={pwErrors.newPw}
            />
            {newPassword && (
              <div className="mt-2">
                <div className="h-1.5 w-full rounded-full bg-[#E6E2D3] overflow-hidden">
                  <div
                    className={`h-full transition-all ${strength.color}`}
                    style={{ width: `${strength.width}%` }}
                  />
                </div>
                <p className="mt-1 text-[11px] text-gray-600">{strength.text}</p>
              </div>
            )}
          </div>

          <PasswordField
            id="confirm-pw"
            label={t.profile.confirmPassword}
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            error={pwErrors.confirm}
          />

          <button
            type="submit"
            disabled={savingPw}
            className="w-full inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-[#1B4332] px-5 text-sm font-semibold text-white hover:bg-[#143326] transition-colors duration-150 cursor-pointer disabled:opacity-60"
          >
            {savingPw && <Loader2 className="h-4 w-4 animate-spin" />}
            {t.profile.updatePassword}
          </button>
        </form>
      </div>

      {/* Delete Confirmation Modal */}
      {showDeleteModal && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
          role="dialog"
          aria-modal="true"
          aria-labelledby="delete-modal-title"
        >
          <div className="w-full max-w-md rounded-2xl border border-[#E6E2D3] bg-white p-6 space-y-4">
            <div className="flex items-start gap-3">
              <span className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-red-50 text-red-600">
                <AlertTriangle className="h-5 w-5" />
              </span>
              <div>
                <h3 id="delete-modal-title" className="text-base font-bold text-gray-900">
                  {t.profile.confirmDeleteTitle}
                </h3>
                <p className="mt-1 text-sm text-gray-600">{t.profile.confirmDeleteBody}</p>
              </div>
            </div>
            <div className="flex justify-end gap-2.5 pt-2">
              <button
                type="button"
                onClick={() => setShowDeleteModal(false)}
                className="h-10 rounded-xl border border-[#E6E2D3] bg-white px-4 text-sm font-semibold text-gray-700 hover:bg-[#F8F6EE] cursor-pointer"
              >
                {t.profile.cancel}
              </button>
              <button
                type="button"
                onClick={handleDelete}
                disabled={deleting}
                className="inline-flex h-10 items-center gap-2 rounded-xl bg-red-600 px-4 text-sm font-semibold text-white hover:bg-red-700 cursor-pointer disabled:opacity-60"
              >
                {deleting && <Loader2 className="h-4 w-4 animate-spin" />}
                {t.profile.deleteBtn}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
