import { setAuthToken, simulateDelay } from './api'

const USER_STORAGE_KEY = 'krishimitra_user'

const DEFAULT_MOCK_USER = {
  id: 'usr-101',
  fullName: 'Ramesh Reddy',
  identifier: 'ramesh.reddy@example.com',
  location: 'Guntur, Andhra Pradesh',
  primaryCrops: ['Rice', 'Chili', 'Cotton'],
  preferredLanguage: 'en',
  memberSince: 'March 2025',
  isGuest: false,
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

export async function signIn({ identifier, password, preferredLanguage }) {
  await simulateDelay(700)

  if (!identifier?.trim() || !password?.trim()) {
    throw new Error('Please enter your email/phone and password.')
  }

  if (password.length < 6) {
    throw new Error('Invalid credentials. Password must be at least 6 characters.')
  }

  const stored = readStoredUser()
  const user = {
    ...(stored && !stored.isGuest ? stored : DEFAULT_MOCK_USER),
    identifier: identifier.trim(),
    preferredLanguage: preferredLanguage || stored?.preferredLanguage || 'en',
    isGuest: false,
  }

  setAuthToken('mock-jwt-token-krishimitra')
  writeStoredUser(user)
  return user
}

export async function register({
  fullName,
  identifier,
  password,
  location = 'Guntur, Andhra Pradesh',
  preferredLanguage = 'en',
}) {
  await simulateDelay(850)

  if (!fullName?.trim() || !identifier?.trim() || !password?.trim()) {
    throw new Error('All required fields must be filled in.')
  }

  const now = new Date()
  const memberSince = now.toLocaleDateString('en-US', { month: 'long', year: 'numeric' })

  const user = {
    id: `usr-${Date.now()}`,
    fullName: fullName.trim(),
    identifier: identifier.trim(),
    location: location.trim() || 'India',
    primaryCrops: ['Rice'],
    preferredLanguage,
    memberSince,
    isGuest: false,
  }

  setAuthToken('mock-jwt-token-krishimitra')
  writeStoredUser(user)
  return user
}

export async function continueAsGuest(preferredLanguage = 'en') {
  await simulateDelay(350)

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
  await simulateDelay(650)
  if (!identifier?.trim()) {
    throw new Error('Please enter your registered email or phone number.')
  }
  return {
    success: true,
    sentTo: identifier.trim(),
    demoCode: '123456',
  }
}

export async function verifyPasswordResetCode(code) {
  await simulateDelay(500)
  if (!code || code.trim().length < 4) {
    throw new Error('Please enter a valid reset code (use 123456 for demo).')
  }
  return { valid: true }
}

export async function resetPassword({ identifier, code, newPassword }) {
  await simulateDelay(700)
  if (!identifier || !code || !newPassword || newPassword.length < 8) {
    throw new Error('Password must be at least 8 characters long.')
  }
  return { success: true }
}

export async function updateUserProfile(updates) {
  await simulateDelay(600)
  const current = readStoredUser() || DEFAULT_MOCK_USER
  const updated = {
    ...current,
    ...updates,
    memberSince: current.memberSince,
  }
  writeStoredUser(updated)
  return updated
}

export async function updateUserPassword({ currentPassword, newPassword }) {
  await simulateDelay(700)
  if (!currentPassword?.trim()) {
    throw new Error('Current password is required.')
  }
  if (!newPassword || newPassword.length < 8) {
    throw new Error('New password must be at least 8 characters long.')
  }
  if (currentPassword === newPassword) {
    throw new Error('New password must be different from your current password.')
  }
  return { success: true }
}

export async function signOut() {
  await simulateDelay(250)
  setAuthToken(null)
  writeStoredUser(null)
}

export async function deleteAccount() {
  await simulateDelay(600)
  setAuthToken(null)
  writeStoredUser(null)
  return { deleted: true }
}
