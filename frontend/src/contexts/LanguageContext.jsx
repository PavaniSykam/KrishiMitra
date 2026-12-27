import { useCallback, useMemo, useState } from 'react'
import { LANG_STORAGE_KEY, LanguageContext, TRANSLATIONS } from './languageUtils'

export function LanguageProvider({ children }) {
  const [language, setLanguageState] = useState(() => {
    try {
      const saved = localStorage.getItem(LANG_STORAGE_KEY)
      return saved === 'te' ? 'te' : 'en'
    } catch {
      return 'en'
    }
  })

  const setLanguage = useCallback((nextLang) => {
    const normalized = nextLang === 'te' ? 'te' : 'en'
    setLanguageState(normalized)
    try {
      localStorage.setItem(LANG_STORAGE_KEY, normalized)
    } catch {
      // Ignore storage errors
    }
  }, [])

  const toggleLanguage = useCallback(() => {
    setLanguageState((prev) => {
      const next = prev === 'en' ? 'te' : 'en'
      try {
        localStorage.setItem(LANG_STORAGE_KEY, next)
      } catch {
        // Ignore storage errors
      }
      return next
    })
  }, [])

  const value = useMemo(
    () => ({
      language,
      setLanguage,
      toggleLanguage,
      t: TRANSLATIONS[language],
    }),
    [language, setLanguage, toggleLanguage]
  )

  return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>
}
