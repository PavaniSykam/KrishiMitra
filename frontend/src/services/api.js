const API_BASE_URL = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000').replace(/\/$/, '')

export const AUTH_TOKEN_KEY = 'krishimitra_auth_token'
export const USER_STORAGE_KEY = 'krishimitra_user'

export function getAuthToken() {
  try {
    return localStorage.getItem(AUTH_TOKEN_KEY)
  } catch {
    return null
  }
}

export function setAuthToken(token) {
  try {
    if (token) {
      localStorage.setItem(AUTH_TOKEN_KEY, token)
    } else {
      localStorage.removeItem(AUTH_TOKEN_KEY)
    }
  } catch {
    // Ignore storage quota or private browsing errors
  }
}

export function clearStoredSession() {
  setAuthToken(null)
  try {
    localStorage.removeItem(USER_STORAGE_KEY)
  } catch {
    // Ignore storage errors
  }
}

function isAuthEntryEndpoint(endpoint) {
  const path = endpoint.startsWith('/') ? endpoint : `/${endpoint}`
  return path.startsWith('/auth/login') || path.startsWith('/auth/register')
}

async function parseErrorMessage(response) {
  const fallbackMessage = `Request failed with status ${response.status}`
  try {
    const data = await response.json()
    if (typeof data?.detail === 'string' && data.detail.trim()) {
      return data.detail
    }
    if (Array.isArray(data?.detail) && data.detail.length > 0) {
      return data.detail.map((item) => item?.msg || String(item)).join(', ')
    }
    if (typeof data?.message === 'string' && data.message.trim()) {
      return data.message
    }
    return fallbackMessage
  } catch {
    return fallbackMessage
  }
}

/**
 * Shared HTTP client configured for the FastAPI backend.
 * Supports JSON, FormData (auto multipart boundary), and Blob responses.
 */
export async function apiRequest(endpoint, options = {}) {
  const path = endpoint.startsWith('/') ? endpoint : `/${endpoint}`
  const url = `${API_BASE_URL}${path}`
  const { auth = true, responseType = 'auto', body, headers: customHeaders, ...rest } = options

  const token = auth ? getAuthToken() : null
  const isFormData = body instanceof FormData

  const headers = {
    ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...customHeaders,
  }

  const response = await fetch(url, {
    ...rest,
    body,
    headers,
  })

  if (!response.ok) {
    if (response.status === 401 && !isAuthEntryEndpoint(path)) {
      clearStoredSession()
    }
    const message = await parseErrorMessage(response)
    const error = new Error(message)
    error.status = response.status
    throw error
  }

  if (responseType === 'blob') {
    return response.blob()
  }

  if (responseType === 'text') {
    return response.text()
  }

  if (response.status === 204) {
    return null
  }

  const contentType = response.headers.get('content-type') || ''
  if (contentType.includes('application/pdf') || contentType.includes('application/octet-stream')) {
    return response.blob()
  }
  if (contentType.includes('application/json')) {
    return response.json()
  }
  return response.text()
}

export { API_BASE_URL }
