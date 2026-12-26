import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import { getAuthToken } from '../services/api'
import {
  continueAsGuest as guestService,
  deleteAccount as deleteAccountService,
  fetchMe,
  getCurrentUser,
  register as registerService,
  signIn as signInService,
  signOut as signOutService,
  updateUserPassword,
  updateUserProfile,
} from '../services/authService'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => getCurrentUser())
  const [isLoading, setIsLoading] = useState(false)

  // Hydrate authenticated user profile from GET /auth/me when a token exists
  useEffect(() => {
    const token = getAuthToken()
    if (!token) return undefined

    let active = true
    fetchMe()
      .then((freshUser) => {
        if (active && freshUser) setUser(freshUser)
      })
      .catch(() => {
        if (active) setUser(null)
      })

    return () => {
      active = false
    }
  }, [])

  const login = async (credentials) => {
    setIsLoading(true)
    try {
      const loggedInUser = await signInService(credentials)
      setUser(loggedInUser)
      return loggedInUser
    } finally {
      setIsLoading(false)
    }
  }

  const register = async (details) => {
    setIsLoading(true)
    try {
      const newUser = await registerService(details)
      setUser(newUser)
      return newUser
    } finally {
      setIsLoading(false)
    }
  }

  const loginAsGuest = async (preferredLanguage) => {
    setIsLoading(true)
    try {
      const guest = await guestService(preferredLanguage)
      setUser(guest)
      return guest
    } finally {
      setIsLoading(false)
    }
  }

  const logout = async () => {
    setIsLoading(true)
    try {
      await signOutService()
      setUser(null)
    } finally {
      setIsLoading(false)
    }
  }

  const updateProfile = async (updates) => {
    const updated = await updateUserProfile(updates)
    setUser(updated)
    return updated
  }

  const changePassword = async (payload) => {
    return updateUserPassword(payload)
  }

  const deleteAccount = async () => {
    await deleteAccountService()
    setUser(null)
  }

  const value = useMemo(
    () => ({
      user,
      isAuthenticated: Boolean(user),
      isLoading,
      login,
      register,
      loginAsGuest,
      logout,
      updateProfile,
      changePassword,
      deleteAccount,
    }),
    [user, isLoading]
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return ctx
}
