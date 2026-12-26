import { useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { AlertCircle, ArrowLeft, Eye, EyeOff, Loader2 } from 'lucide-react'
import logoImg from '../assets/logo.png'
import heroFarmerImg from '../assets/hero-farmer.jpg'
import { useAuth } from '../contexts/AuthContext'
import { useLanguage } from '../contexts/LanguageContext'
import { resetPassword, sendPasswordResetCode } from '../services/authService'
import LanguageSelector from '../components/common/LanguageSelector'
import { useToast } from '../components/common/Toast'

function getPasswordStrength(password) {
  if (!password) return { level: 0, label: '', color: 'bg-gray-200' }
  let score = 0
  if (password.length >= 8) score += 1
  if (/[A-Z]/.test(password) && /[a-z]/.test(password)) score += 1
  if (/\d/.test(password)) score += 1
  if (/[^A-Za-z0-9]/.test(password)) score += 1

  if (score <= 1) return { level: 25, label: 'Weak — use 8+ characters', color: 'bg-red-500' }
  if (score === 2) return { level: 55, label: 'Fair — add numbers or symbols', color: 'bg-[#D97706]' }
  if (score === 3) return { level: 80, label: 'Good password', color: 'bg-[#1B4332]' }
  return { level: 100, label: 'Strong password', color: 'bg-[#1B4332]' }
}

function PasswordInput({ id, label, value, onChange, placeholder, error }) {
  const [visible, setVisible] = useState(false)

  return (
    <div>
      <label htmlFor={id} className="block text-sm font-medium text-gray-800 mb-1.5">
        {label}
      </label>
      <div className="relative">
        <input
          id={id}
          type={visible ? 'text' : 'password'}
          value={value}
          onChange={onChange}
          placeholder={placeholder}
          className={`w-full h-11 rounded-xl border bg-white pl-3.5 pr-11 text-sm text-gray-900 placeholder:text-gray-400 focus:outline-none focus:ring-2 focus:ring-[#1B4332]/25 focus:border-[#1B4332] ${
            error ? 'border-red-400' : 'border-[#E6E2D3]'
          }`}
        />
        <button
          type="button"
          onClick={() => setVisible((prev) => !prev)}
          className="absolute right-2.5 top-1/2 -translate-y-1/2 p-1.5 text-gray-500 hover:text-gray-800 cursor-pointer"
          aria-label={visible ? 'Hide password' : 'Show password'}
        >
          {visible ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
        </button>
      </div>
      {error && <p className="mt-1 text-xs text-red-600">{error}</p>}
    </div>
  )
}

export default function Login() {
  const { login, register, loginAsGuest } = useAuth()
  const { language, setLanguage, t } = useLanguage()
  const { showToast } = useToast()
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()

  const [mode, setMode] = useState(() =>
    searchParams.get('mode') === 'register' ? 'register' : 'signin'
  ) // 'signin' | 'register' | 'forgot'
  const [forgotStep, setForgotStep] = useState(1)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [formError, setFormError] = useState('')
  const [fieldErrors, setFieldErrors] = useState({})

  const [signInId, setSignInId] = useState('')
  const [signInPassword, setSignInPassword] = useState('')

  const [regName, setRegName] = useState('')
  const [regId, setRegId] = useState('')
  const [regLocation, setRegLocation] = useState('')
  const [regPassword, setRegPassword] = useState('')
  const [regConfirm, setRegConfirm] = useState('')

  const [forgotId, setForgotId] = useState('')
  const [resetCode, setResetCode] = useState('')
  const [devResetHint, setDevResetHint] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmNewPassword, setConfirmNewPassword] = useState('')

  const switchMode = (nextMode) => {
    setMode(nextMode)
    setFormError('')
    setFieldErrors({})
    if (nextMode === 'forgot') {
      setForgotStep(1)
      setDevResetHint('')
    }
  }

  const handleSignIn = async (e) => {
    e.preventDefault()
    setFormError('')
    const errors = {}
    if (!signInId.trim()) errors.signInId = 'Email or phone number is required.'
    if (!signInPassword.trim()) errors.signInPassword = 'Password is required.'
    setFieldErrors(errors)
    if (Object.keys(errors).length) return

    setIsSubmitting(true)
    try {
      await login({
        identifier: signInId,
        password: signInPassword,
        preferredLanguage: language,
      })
      showToast(language === 'te' ? 'స్వాగతం!' : 'Welcome back to KrishiMitra!', 'success')
      navigate('/dashboard')
    } catch (err) {
      setFormError(err.message || 'Sign in failed.')
    } finally {
      setIsSubmitting(false)
    }
  }

  const handleRegister = async (e) => {
    e.preventDefault()
    setFormError('')
    const errors = {}
    if (!regName.trim()) errors.regName = 'Full name is required.'
    if (!regId.trim()) errors.regId = 'Email or phone number is required.'
    if (regPassword.length < 8) errors.regPassword = 'Password must be at least 8 characters.'
    if (regPassword !== regConfirm) errors.regConfirm = 'Passwords do not match.'
    setFieldErrors(errors)
    if (Object.keys(errors).length) return

    setIsSubmitting(true)
    try {
      await register({
        fullName: regName,
        identifier: regId,
        location: regLocation || 'India',
        password: regPassword,
        preferredLanguage: language,
      })
      showToast(
        language === 'te' ? 'ఖాతా విజయవంతంగా సృష్టించబడింది!' : 'Account created successfully!',
        'success'
      )
      navigate('/dashboard')
    } catch (err) {
      setFormError(err.message || 'Registration failed.')
    } finally {
      setIsSubmitting(false)
    }
  }

  const handleForgotSubmit = async (e) => {
    e.preventDefault()
    setFormError('')
    setFieldErrors({})

    setIsSubmitting(true)
    try {
      if (forgotStep === 1) {
        if (!forgotId.trim()) {
          setFieldErrors({ forgotId: 'Enter your registered email or phone number.' })
          return
        }
        const res = await sendPasswordResetCode(forgotId)
        setDevResetHint(res.devResetCode || '')
        showToast(res.message || 'Reset code requested.', 'info', 4500)
        setForgotStep(2)
      } else if (forgotStep === 2) {
        if (!resetCode.trim()) {
          setFieldErrors({ resetCode: 'Enter the reset code.' })
          return
        }
        setForgotStep(3)
      } else {
        if (newPassword.length < 8) {
          setFieldErrors({ newPassword: 'Password must be at least 8 characters.' })
          return
        }
        if (newPassword !== confirmNewPassword) {
          setFieldErrors({ confirmNewPassword: 'Passwords do not match.' })
          return
        }
        await resetPassword({
          identifier: forgotId,
          resetCode,
          newPassword,
        })
        showToast('Password reset successful. Please sign in.', 'success')
        setSignInId(forgotId)
        setSignInPassword('')
        setDevResetHint('')
        switchMode('signin')
      }
    } catch (err) {
      setFormError(err.message || 'Unable to process request.')
    } finally {
      setIsSubmitting(false)
    }
  }

  const handleGuest = async () => {
    setIsSubmitting(true)
    try {
      await loginAsGuest(language)
      showToast(
        language === 'te' ? 'అతిథిగా కొనసాగుతున్నారు.' : 'Continuing as guest farmer.',
        'info'
      )
      navigate('/dashboard')
    } finally {
      setIsSubmitting(false)
    }
  }

  const regStrength = getPasswordStrength(regPassword)
  const forgotStrength = getPasswordStrength(newPassword)

  return (
    <div className="min-h-screen grid grid-cols-1 lg:grid-cols-2 bg-[#F8F6EE]">
      {/* Left Split Panel: Hero Farmer Background */}
      <div className="relative hidden lg:flex flex-col justify-between overflow-hidden bg-[#143A26] p-10 text-white">
        <img
          src={heroFarmerImg}
          alt=""
          aria-hidden="true"
          className="absolute inset-0 h-full w-full object-cover object-center"
        />
        <div
          aria-hidden="true"
          className="absolute inset-0 bg-gradient-to-t from-[#143A26]/92 via-[#143A26]/65 to-[#143A26]/45"
        />

        <div className="relative z-10 flex items-center gap-3">
          <img src={logoImg} alt={t.brand} className="w-10 h-10 object-contain rounded-xl shrink-0" />
          <div>
            <p className="text-xl font-bold tracking-tight">{t.brand}</p>
            <p className="text-xs text-[#FEF6E0]">{t.tagline}</p>
          </div>
        </div>

        <div className="relative z-10 max-w-md space-y-4">
          <h2 className="text-3xl font-bold leading-tight">{t.home.subtitle}</h2>
          <p className="text-sm text-[#FEF6E0]/90 leading-relaxed">{t.footer.note}</p>
          <p className="text-xs text-white/75">{t.footer.advisory}</p>
        </div>
      </div>

      {/* Right Split Panel: Auth Card */}
      <div className="flex flex-col justify-center px-4 py-8 sm:px-8 lg:px-12">
        <div className="w-full max-w-md mx-auto">
          <div className="flex items-center justify-between mb-6">
            <div className="flex items-center gap-2.5 lg:invisible">
              <img src={logoImg} alt={t.brand} className="w-9 h-9 object-contain rounded-lg shrink-0" />
              <div>
                <h1 className="text-xl font-bold text-[#143A26] leading-tight">{t.brand}</h1>
                <p className="text-xs text-gray-500">{t.tagline}</p>
              </div>
            </div>
            <LanguageSelector value={language} onChange={setLanguage} compact />
          </div>

          <div className="rounded-2xl border border-[#E6E2D3] bg-white shadow-xs p-6 sm:p-8">
            {mode !== 'forgot' ? (
              <div className="grid grid-cols-2 rounded-xl bg-[#F8F6EE] p-1 border border-[#E6E2D3] mb-6">
                <button
                  type="button"
                  onClick={() => switchMode('signin')}
                  className={`py-2.5 text-sm font-semibold rounded-lg transition-colors duration-150 cursor-pointer ${
                    mode === 'signin'
                      ? 'bg-[#1B4332] text-white'
                      : 'text-gray-600 hover:text-gray-900'
                  }`}
                >
                  {language === 'te' ? 'సైన్ ఇన్' : 'Login'}
                </button>
                <button
                  type="button"
                  onClick={() => switchMode('register')}
                  className={`py-2.5 text-sm font-semibold rounded-lg transition-colors duration-150 cursor-pointer ${
                    mode === 'register'
                      ? 'bg-[#1B4332] text-white'
                      : 'text-gray-600 hover:text-gray-900'
                  }`}
                >
                  {language === 'te' ? 'ఖాతా సృష్టించండి' : 'Register'}
                </button>
              </div>
            ) : (
              <div className="mb-5">
                <button
                  type="button"
                  onClick={() => switchMode('signin')}
                  className="inline-flex items-center gap-1.5 text-sm font-medium text-[#1B4332] hover:underline cursor-pointer mb-2"
                >
                  <ArrowLeft className="h-4 w-4" />
                  {language === 'te' ? 'సైన్ ఇన్‌కు తిరిగి వెళ్ళండి' : 'Back to Login'}
                </button>
                <h2 className="text-lg font-bold text-[#143A26]">
                  {language === 'te' ? 'పాస్‌వర్డ్ రీసెట్' : 'Reset Password'}
                </h2>
                <p className="text-xs text-gray-500 mt-1">
                  {forgotStep === 1
                    ? '1 / 3'
                    : forgotStep === 2
                      ? '2 / 3'
                      : '3 / 3'}
                </p>
                {devResetHint && forgotStep === 2 && (
                  <p className="mt-2 rounded-lg border border-[#F3DFA6] bg-[#FEF6E0] px-3 py-1.5 text-xs font-medium text-[#92400E]">
                    Dev reset code: <span className="font-mono font-bold">{devResetHint}</span>
                  </p>
                )}
              </div>
            )}

            {formError && (
              <div className="mb-4 flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs font-medium text-red-800">
                <AlertCircle className="h-4 w-4 shrink-0" />
                <span>{formError}</span>
              </div>
            )}

            {mode === 'signin' && (
              <form onSubmit={handleSignIn} className="space-y-4">
                <div>
                  <label htmlFor="signin-id" className="block text-sm font-medium text-gray-800 mb-1.5">
                    {t.profile.identifier}
                  </label>
                  <input
                    id="signin-id"
                    type="text"
                    value={signInId}
                    onChange={(e) => setSignInId(e.target.value)}
                    placeholder="farmer@example.com or 9876543210"
                    className={`w-full h-11 rounded-xl border bg-white px-3.5 text-sm text-gray-900 placeholder:text-gray-400 focus:outline-none focus:ring-2 focus:ring-[#1B4332]/25 focus:border-[#1B4332] ${
                      fieldErrors.signInId ? 'border-red-400' : 'border-[#E6E2D3]'
                    }`}
                  />
                  {fieldErrors.signInId && (
                    <p className="mt-1 text-xs text-red-600">{fieldErrors.signInId}</p>
                  )}
                </div>

                <PasswordInput
                  id="signin-password"
                  label={language === 'te' ? 'పాస్‌వర్డ్' : 'Password'}
                  value={signInPassword}
                  onChange={(e) => setSignInPassword(e.target.value)}
                  placeholder="••••••••"
                  error={fieldErrors.signInPassword}
                />

                <div className="flex justify-end">
                  <button
                    type="button"
                    onClick={() => switchMode('forgot')}
                    className="text-xs font-semibold text-[#1B4332] hover:underline cursor-pointer"
                  >
                    {language === 'te' ? 'పాస్‌వర్డ్ మర్చిపోయారా?' : 'Forgot password?'}
                  </button>
                </div>

                <button
                  type="submit"
                  disabled={isSubmitting}
                  className="w-full h-11 inline-flex items-center justify-center gap-2 rounded-xl bg-[#1B4332] text-sm font-semibold text-white hover:bg-[#143326] transition-colors duration-150 cursor-pointer disabled:opacity-60"
                >
                  {isSubmitting && <Loader2 className="h-4 w-4 animate-spin" />}
                  {language === 'te' ? 'సైన్ ఇన్ చేయండి' : 'Login'}
                </button>
              </form>
            )}

            {mode === 'register' && (
              <form onSubmit={handleRegister} className="space-y-4">
                <div>
                  <label htmlFor="reg-name" className="block text-sm font-medium text-gray-800 mb-1.5">
                    {t.profile.fullName}
                  </label>
                  <input
                    id="reg-name"
                    type="text"
                    value={regName}
                    onChange={(e) => setRegName(e.target.value)}
                    placeholder="Ramesh Reddy"
                    className={`w-full h-11 rounded-xl border bg-white px-3.5 text-sm text-gray-900 placeholder:text-gray-400 focus:outline-none focus:ring-2 focus:ring-[#1B4332]/25 focus:border-[#1B4332] ${
                      fieldErrors.regName ? 'border-red-400' : 'border-[#E6E2D3]'
                    }`}
                  />
                  {fieldErrors.regName && (
                    <p className="mt-1 text-xs text-red-600">{fieldErrors.regName}</p>
                  )}
                </div>

                <div>
                  <label htmlFor="reg-id" className="block text-sm font-medium text-gray-800 mb-1.5">
                    {t.profile.identifier}
                  </label>
                  <input
                    id="reg-id"
                    type="text"
                    value={regId}
                    onChange={(e) => setRegId(e.target.value)}
                    placeholder="farmer@example.com or 9876543210"
                    className={`w-full h-11 rounded-xl border bg-white px-3.5 text-sm text-gray-900 placeholder:text-gray-400 focus:outline-none focus:ring-2 focus:ring-[#1B4332]/25 focus:border-[#1B4332] ${
                      fieldErrors.regId ? 'border-red-400' : 'border-[#E6E2D3]'
                    }`}
                  />
                  {fieldErrors.regId && (
                    <p className="mt-1 text-xs text-red-600">{fieldErrors.regId}</p>
                  )}
                </div>

                <div>
                  <label htmlFor="reg-location" className="block text-sm font-medium text-gray-800 mb-1.5">
                    {t.profile.location}
                  </label>
                  <input
                    id="reg-location"
                    type="text"
                    value={regLocation}
                    onChange={(e) => setRegLocation(e.target.value)}
                    placeholder="Guntur, Andhra Pradesh"
                    className="w-full h-11 rounded-xl border border-[#E6E2D3] bg-white px-3.5 text-sm text-gray-900 placeholder:text-gray-400 focus:outline-none focus:ring-2 focus:ring-[#1B4332]/25 focus:border-[#1B4332]"
                  />
                </div>

                <div>
                  <PasswordInput
                    id="reg-password"
                    label={language === 'te' ? 'పాస్‌వర్డ్' : 'Password'}
                    value={regPassword}
                    onChange={(e) => setRegPassword(e.target.value)}
                    placeholder="••••••••"
                    error={fieldErrors.regPassword}
                  />
                  {regPassword && (
                    <div className="mt-2">
                      <div className="h-1.5 w-full rounded-full bg-[#E6E2D3] overflow-hidden">
                        <div
                          className={`h-full transition-all ${regStrength.color}`}
                          style={{ width: `${regStrength.level}%` }}
                        />
                      </div>
                      <p className="mt-1 text-[11px] text-gray-600">{regStrength.label}</p>
                    </div>
                  )}
                </div>

                <PasswordInput
                  id="reg-confirm"
                  label={t.profile.confirmPassword}
                  value={regConfirm}
                  onChange={(e) => setRegConfirm(e.target.value)}
                  placeholder="••••••••"
                  error={fieldErrors.regConfirm}
                />

                <button
                  type="submit"
                  disabled={isSubmitting}
                  className="w-full h-11 inline-flex items-center justify-center gap-2 rounded-xl bg-[#1B4332] text-sm font-semibold text-white hover:bg-[#143326] transition-colors duration-150 cursor-pointer disabled:opacity-60"
                >
                  {isSubmitting && <Loader2 className="h-4 w-4 animate-spin" />}
                  {language === 'te' ? 'ఖాతా సృష్టించండి' : 'Create Account'}
                </button>
              </form>
            )}

            {mode === 'forgot' && (
              <form onSubmit={handleForgotSubmit} className="space-y-4">
                {forgotStep === 1 && (
                  <div>
                    <label htmlFor="forgot-id" className="block text-sm font-medium text-gray-800 mb-1.5">
                      {t.profile.identifier}
                    </label>
                    <input
                      id="forgot-id"
                      type="text"
                      value={forgotId}
                      onChange={(e) => setForgotId(e.target.value)}
                      placeholder="farmer@example.com or 9876543210"
                      className={`w-full h-11 rounded-xl border bg-white px-3.5 text-sm text-gray-900 placeholder:text-gray-400 focus:outline-none focus:ring-2 focus:ring-[#1B4332]/25 focus:border-[#1B4332] ${
                        fieldErrors.forgotId ? 'border-red-400' : 'border-[#E6E2D3]'
                      }`}
                    />
                    {fieldErrors.forgotId && (
                      <p className="mt-1 text-xs text-red-600">{fieldErrors.forgotId}</p>
                    )}
                  </div>
                )}

                {forgotStep === 2 && (
                  <div>
                    <label htmlFor="reset-code" className="block text-sm font-medium text-gray-800 mb-1.5">
                      {language === 'te' ? 'రీసెట్ కోడ్' : 'Reset Code'}
                    </label>
                    <input
                      id="reset-code"
                      type="text"
                      value={resetCode}
                      onChange={(e) => setResetCode(e.target.value)}
                      placeholder="123456"
                      className={`w-full h-11 rounded-xl border bg-white px-3.5 text-sm text-gray-900 placeholder:text-gray-400 focus:outline-none focus:ring-2 focus:ring-[#1B4332]/25 focus:border-[#1B4332] ${
                        fieldErrors.resetCode ? 'border-red-400' : 'border-[#E6E2D3]'
                      }`}
                    />
                    {fieldErrors.resetCode && (
                      <p className="mt-1 text-xs text-red-600">{fieldErrors.resetCode}</p>
                    )}
                  </div>
                )}

                {forgotStep === 3 && (
                  <>
                    <div>
                      <PasswordInput
                        id="forgot-new-password"
                        label={t.profile.newPassword}
                        value={newPassword}
                        onChange={(e) => setNewPassword(e.target.value)}
                        placeholder="••••••••"
                        error={fieldErrors.newPassword}
                      />
                      {newPassword && (
                        <div className="mt-2">
                          <div className="h-1.5 w-full rounded-full bg-[#E6E2D3] overflow-hidden">
                            <div
                              className={`h-full transition-all ${forgotStrength.color}`}
                              style={{ width: `${forgotStrength.level}%` }}
                            />
                          </div>
                          <p className="mt-1 text-[11px] text-gray-600">{forgotStrength.label}</p>
                        </div>
                      )}
                    </div>
                    <PasswordInput
                      id="forgot-confirm-password"
                      label={t.profile.confirmPassword}
                      value={confirmNewPassword}
                      onChange={(e) => setConfirmNewPassword(e.target.value)}
                      placeholder="••••••••"
                      error={fieldErrors.confirmNewPassword}
                    />
                  </>
                )}

                <button
                  type="submit"
                  disabled={isSubmitting}
                  className="w-full h-11 inline-flex items-center justify-center gap-2 rounded-xl bg-[#1B4332] text-sm font-semibold text-white hover:bg-[#143326] transition-colors duration-150 cursor-pointer disabled:opacity-60"
                >
                  {isSubmitting && <Loader2 className="h-4 w-4 animate-spin" />}
                  {forgotStep === 1
                    ? language === 'te'
                      ? 'రీసెట్ కోడ్ పంపండి'
                      : 'Send Reset Code'
                    : forgotStep === 2
                      ? language === 'te'
                        ? 'కోడ్ నిర్ధారించండి'
                        : 'Verify Code'
                      : language === 'te'
                        ? 'కొత్త పాస్‌వర్డ్ సేవ్ చేయండి'
                        : 'Save New Password'}
                </button>
              </form>
            )}

            <div className="mt-6 pt-5 border-t border-[#E6E2D3] text-center">
              <button
                type="button"
                onClick={handleGuest}
                disabled={isSubmitting}
                className="text-sm font-medium text-gray-600 hover:text-[#1B4332] transition-colors duration-150 cursor-pointer disabled:opacity-50"
              >
                {language === 'te' ? 'అతిథిగా కొనసాగండి →' : 'Continue as Guest →'}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
