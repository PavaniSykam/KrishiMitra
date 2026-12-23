import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { AlertTriangle, Eye, EyeOff, Loader2, LogOut, Trash2 } from 'lucide-react'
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
  return { width: 100, text: 'Strong password', color: 'bg-[#166534]' }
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
          className={`w-full h-11 rounded-xl border bg-white pl-3.5 pr-11 text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-[#166534]/30 focus:border-[#166534] ${
            error ? 'border-red-400' : 'border-[#E5E7EB]'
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

  // Personal details state
  const [fullName, setFullName] = useState(user?.fullName || '')
  const [identifier, setIdentifier] = useState(user?.identifier || '')
  const [location, setLocation] = useState(user?.location || '')
  const [primaryCrops, setPrimaryCrops] = useState(user?.primaryCrops || ['Rice'])
  const [preferredLanguage, setPreferredLanguage] = useState(user?.preferredLanguage || language)
  const [savingProfile, setSavingProfile] = useState(false)

  // Password state
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [pwErrors, setPwErrors] = useState({})
  const [savingPw, setSavingPw] = useState(false)

  // Delete modal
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
      showToast(
        language === 'te' ? 'ఖాతా తొలగించబడింది.' : 'Account deleted.',
        'info'
      )
      navigate('/login')
    } finally {
      setDeleting(false)
    }
  }

  const strength = getStrength(newPassword)

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">{t.profile.title}</h1>
        <p className="mt-1 text-sm text-gray-600">{t.profile.subtitle}</p>
      </div>

      {/* Personal Details Card */}
      <form
        onSubmit={handleSaveProfile}
        className="rounded-2xl border border-[#E5E7EB] bg-white p-5 sm:p-6 space-y-5"
      >
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E5E7EB] pb-3.5">
          <h2 className="text-base font-bold text-gray-900">{t.profile.personalDetails}</h2>
          <span className="text-xs font-medium text-gray-500">
            {t.profile.memberSince}:{' '}
            <strong className="text-gray-800">{user?.memberSince || '—'}</strong>
          </span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label htmlFor="prof-name" className="block text-sm font-medium text-gray-800 mb-1.5">
              {t.profile.fullName}
            </label>
            <input
              id="prof-name"
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full h-11 rounded-xl border border-[#E5E7EB] bg-white px-3.5 text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-[#166534]/30 focus:border-[#166534]"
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
              className="w-full h-11 rounded-xl border border-[#E5E7EB] bg-white px-3.5 text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-[#166534]/30 focus:border-[#166534]"
            />
          </div>

          <div className="sm:col-span-2">
            <label htmlFor="prof-location" className="block text-sm font-medium text-gray-800 mb-1.5">
              {t.profile.location}
            </label>
            <input
              id="prof-location"
              type="text"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              className="w-full h-11 rounded-xl border border-[#E5E7EB] bg-white px-3.5 text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-[#166534]/30 focus:border-[#166534]"
            />
          </div>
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
                  className={`rounded-full border px-3.5 py-1.5 text-xs sm:text-sm font-medium transition-colors cursor-pointer ${
                    selected
                      ? 'bg-[#166534] border-[#166534] text-white'
                      : 'bg-[#F8FAF7] border-[#E5E7EB] text-gray-700 hover:border-[#166534]/50'
                  }`}
                >
                  {crop.label[language] || crop.label.en}
                </button>
              )
            })}
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
          <div>
            <span className="block text-sm font-medium text-gray-800 mb-1.5">
              {t.profile.preferredLang}
            </span>
            <LanguageSelector value={preferredLanguage} onChange={setPreferredLanguage} />
          </div>

          <button
            type="submit"
            disabled={savingProfile}
            className="inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-[#166534] px-5 text-sm font-semibold text-white hover:bg-[#14532d] transition-colors cursor-pointer disabled:opacity-60"
          >
            {savingProfile && <Loader2 className="h-4 w-4 animate-spin" />}
            {t.profile.saveChanges}
          </button>
        </div>
      </form>

      {/* Security / Change Password Card */}
      <form
        onSubmit={handleUpdatePassword}
        className="rounded-2xl border border-[#E5E7EB] bg-white p-5 sm:p-6 space-y-4"
      >
        <h2 className="text-base font-bold text-gray-900 border-b border-[#E5E7EB] pb-3.5">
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
              <div className="h-1.5 w-full rounded-full bg-[#E5E7EB] overflow-hidden">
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

        <div className="flex justify-end pt-1">
          <button
            type="submit"
            disabled={savingPw}
            className="inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-[#166534] px-5 text-sm font-semibold text-white hover:bg-[#14532d] transition-colors cursor-pointer disabled:opacity-60"
          >
            {savingPw && <Loader2 className="h-4 w-4 animate-spin" />}
            {t.profile.updatePassword}
          </button>
        </div>
      </form>

      {/* Session & Danger Zone Card */}
      <section className="rounded-2xl border border-[#E5E7EB] bg-white p-5 sm:p-6 space-y-4">
        <h2 className="text-base font-bold text-gray-900 border-b border-[#E5E7EB] pb-3.5">
          {t.profile.dangerZone}
        </h2>

        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <p className="text-sm font-semibold text-gray-900">{t.nav.logout}</p>
            <p className="text-xs text-gray-500 mt-0.5">{t.profile.logoutDesc}</p>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="inline-flex h-10 items-center justify-center gap-2 rounded-xl border border-[#E5E7EB] bg-white px-4 text-sm font-semibold text-gray-800 hover:bg-[#F8FAF7] transition-colors cursor-pointer shrink-0"
          >
            <LogOut className="h-4 w-4" />
            {t.nav.logout}
          </button>
        </div>

        <div className="border-t border-[#E5E7EB] pt-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <p className="text-sm font-semibold text-red-700">{t.profile.deleteBtn}</p>
            <p className="text-xs text-gray-500 mt-0.5">{t.profile.deleteDesc}</p>
          </div>
          <button
            type="button"
            onClick={() => setShowDeleteModal(true)}
            className="inline-flex h-10 items-center justify-center gap-2 rounded-xl border border-red-200 bg-red-50 px-4 text-sm font-semibold text-red-700 hover:bg-red-100 transition-colors cursor-pointer shrink-0"
          >
            <Trash2 className="h-4 w-4" />
            {t.profile.deleteBtn}
          </button>
        </div>
      </section>

      {/* Delete Confirmation Modal */}
      {showDeleteModal && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
          role="dialog"
          aria-modal="true"
          aria-labelledby="delete-modal-title"
        >
          <div className="w-full max-w-md rounded-2xl border border-[#E5E7EB] bg-white p-6 space-y-4">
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
                className="h-10 rounded-xl border border-[#E5E7EB] bg-white px-4 text-sm font-semibold text-gray-700 hover:bg-[#F8FAF7] cursor-pointer"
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
