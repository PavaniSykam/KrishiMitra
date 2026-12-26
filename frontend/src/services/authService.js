import {
  USER_STORAGE_KEY,
  apiRequest,
  clearStoredSession,
  getAuthToken,
  setAuthToken,
} from './api'

function formatMemberSince(createdAt) {
  if (!createdAt) return '—'
  const date = new Date(createdAt)
  if (Number.isNaN(date.getTime())) return String(createdAt)
  return date.toLocaleDateString('en-US', { month: 'long', year: 'numeric' })
}

export function normalizeUser(apiUser) {
  if (!apiUser) return null
  const primaryCrops = Array.isArray(apiUser.primary_crops)
    ? apiUser.primary_crops
    : Array.isArray(apiUser.primaryCrops)
      ? apiUser.primaryCrops
      : []

  return {
    id: apiUser.id,
    fullName: apiUser.full_name ?? apiUser.fullName ?? '',
    identifier: apiUser.identifier ?? '',
    preferredLanguage: apiUser.preferred_language ?? apiUser.preferredLanguage ?? 'en',
    location: apiUser.district ?? apiUser.location ?? '',
    primaryCrops,
    memberSince: apiUser.created_at
      ? formatMemberSince(apiUser.created_at)
      : apiUser.memberSince || '—',
    createdAt: apiUser.created_at ?? apiUser.createdAt ?? null,
    isGuest: Boolean(apiUser.isGuest),
  }
}

function readStoredUser() {
  try {
    const raw = localStorage.getItem(USER_STORAGE_KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

function writeStoredUser(user) {
  try {
    if (user) {
      localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(user))
    } else {
      localStorage.removeItem(USER_STORAGE_KEY)
    }
  } catch {
    // Ignore storage errors
  }
}

export function getCurrentUser() {
  return readStoredUser()
}

export async function fetchMe() {
  const token = getAuthToken()
  if (!token) return null
  const data = await apiRequest('/auth/me', { method: 'GET', auth: true })
  const user = normalizeUser(data)
  writeStoredUser(user)
  return user
}

export async function signIn({ identifier, password }) {
  if (!identifier?.trim() || !password?.trim()) {
    throw new Error('Please enter your email/phone and password.')
  }

  const data = await apiRequest('/auth/login', {
    method: 'POST',
    auth: false,
    body: JSON.stringify({
      identifier: identifier.trim(),
      password,
    }),
  })

  if (data?.access_token) {
    setAuthToken(data.access_token)
  }

  const user = normalizeUser(data?.user ?? data)
  writeStoredUser(user)
  return user
}

export async function register({ fullName, identifier, password, preferredLanguage = 'en' }) {
  if (!fullName?.trim() || !identifier?.trim() || !password?.trim()) {
    throw new Error('All required fields must be filled in.')
  }

  const data = await apiRequest('/auth/register', {
    method: 'POST',
    auth: false,
    body: JSON.stringify({
      full_name: fullName.trim(),
      identifier: identifier.trim(),
      password,
      preferred_language: preferredLanguage,
    }),
  })

  if (data?.access_token) {
    setAuthToken(data.access_token)
  }

  const user = normalizeUser(data?.user ?? data)
  writeStoredUser(user)
  return user
}

/**
 * Purely client-side guest session so demo users can browse without an account.
 */
export async function continueAsGuest(preferredLanguage = 'en') {
  const guestUser = {
    id: 'usr-guest',
    fullName: preferredLanguage === 'te' ? 'అతిథి రైతు' : 'Guest Farmer',
    identifier: 'guest@krishimitra.local',
    location: 'India',
    primaryCrops: ['Rice', 'Tomato'],
    preferredLanguage,
    memberSince: 'Guest Session',
    isGuest: true,
  }

  setAuthToken(null)
  writeStoredUser(guestUser)
  return guestUser
}

export async function sendPasswordResetCode(identifier) {
  if (!identifier?.trim()) {
    throw new Error('Please enter your registered email or phone number.')
  }

  const data = await apiRequest('/auth/forgot-password', {
    method: 'POST',
    auth: false,
    body: JSON.stringify({ identifier: identifier.trim() }),
  })

  return {
    message: data?.message || 'Reset code requested.',
    expiresInMinutes: data?.expires_in_minutes ?? 15,
    devResetCode: data?.dev_reset_code ?? null,
  }
}

export async function resetPassword({ identifier, resetCode, newPassword }) {
  if (!identifier?.trim() || !resetCode?.trim() || !newPassword) {
    throw new Error('Identifier, reset code, and new password are required.')
  }

  return apiRequest('/auth/reset-password', {
    method: 'POST',
    auth: false,
    body: JSON.stringify({
      identifier: identifier.trim(),
      reset_code: resetCode.trim(),
      new_password: newPassword,
    }),
  })
}

export async function updateUserProfile(updates) {
  const current = readStoredUser()

  // Allow guest users to update local preview state without calling protected API
  if (current?.isGuest || !getAuthToken()) {
    const updated = normalizeUser({ ...current, ...updates, isGuest: Boolean(current?.isGuest) })
    writeStoredUser(updated)
    return updated
  }

  const payload = {}
  if (updates.fullName !== undefined) payload.full_name = updates.fullName
  if (updates.identifier !== undefined) payload.identifier = updates.identifier
  if (updates.preferredLanguage !== undefined) {
    payload.preferred_language = updates.preferredLanguage
  }
  if (updates.location !== undefined) payload.district = updates.location
  if (updates.primaryCrops !== undefined) payload.primary_crops = updates.primaryCrops

  const data = await apiRequest('/auth/me', {
    method: 'PATCH',
    auth: true,
    body: JSON.stringify(payload),
  })

  const updated = normalizeUser(data)
  writeStoredUser(updated)
  return updated
}

export async function updateUserPassword({ currentPassword, newPassword }) {
  if (!currentPassword?.trim()) {
    throw new Error('Current password is required.')
  }
  if (!newPassword || newPassword.length < 8) {
    throw new Error('New password must be at least 8 characters long.')
  }
  if (currentPassword === newPassword) {
    throw new Error('New password must be different from your current password.')
  }

  return apiRequest('/auth/change-password', {
    method: 'POST',
    auth: true,
    body: JSON.stringify({
      current_password: currentPassword,
      new_password: newPassword,
    }),
  })
}

export async function signOut() {
  clearStoredSession()
}

export async function deleteAccount() {
  const current = readStoredUser()
  if (current && !current.isGuest && getAuthToken()) {
    await apiRequest('/auth/me', { method: 'DELETE', auth: true })
  }
  clearStoredSession()
  return { deleted: true }
}
