import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { AlertTriangle, ArrowRight, CheckCircle2, CloudSun, Loader2, MapPin } from 'lucide-react'
import { localizeCropName, useLanguage } from '../../contexts/LanguageContext'
import { AP_LOCATIONS, buildCropAlerts } from './WeatherAlerts'
import { fetchBackendWeather } from '../../services/weatherService'

export default function WeatherSummaryCard({ crop = 'Tomato' }) {
  const { language } = useLanguage()
  const location = AP_LOCATIONS[0] // Vijayawada default

  const [weather, setWeather] = useState(null)
  const [isLoading, setIsLoading] = useState(true)
  const [hasError, setHasError] = useState(false)

  useEffect(() => {
    let active = true
    setIsLoading(true)
    setHasError(false)

    fetchBackendWeather(location.name.en, language)
      .then((data) => {
        if (active) setWeather(data)
      })
      .catch(() => {
        if (active) setHasError(true)
      })
      .finally(() => {
        if (active) setIsLoading(false)
      })

    return () => {
      active = false
    }
  }, [location, language])

  const localizedCrop = localizeCropName(crop === 'Chilli' ? 'Chili' : crop, language)
  const topAlert = weather ? buildCropAlerts(weather, localizedCrop, null, language)[0] : null
  const isOk = topAlert?.severity === 'ok'

  return (
    <section className="rounded-2xl border border-[#E6E2D3] bg-[#FAFAF5] shadow-xs px-5 py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
      <div className="flex items-center gap-3.5 min-w-0">
        <span className="inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#E9F2EC] text-[#143A26]">
          <CloudSun className="h-5 w-5" />
        </span>

        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1 text-sm font-bold text-[#143A26]">
              <MapPin className="h-3.5 w-3.5 text-[#2D6A4F]" />
              {weather?.locationName || location.name[language] || location.name.en}
            </span>

            {isLoading ? (
              <Loader2 className="h-4 w-4 animate-spin text-[#1B4332]" />
            ) : hasError ? (
              <span className="text-xs text-gray-500">
                {language === 'te' ? 'డేటా అందుబాటులో లేదు' : 'Unavailable'}
              </span>
            ) : (
              <>
                <span className="text-sm font-bold text-gray-900">• {weather.temperature}°C</span>
                {topAlert && (
                  <span
                    className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${
                      isOk
                        ? 'bg-[#ECFDF3] border-[#D1FADF] text-[#143A26]'
                        : 'bg-[#FEF6E0] border-[#F3DFA6] text-[#B45309]'
                    }`}
                  >
                    {isOk ? (
                      <CheckCircle2 className="h-3 w-3" />
                    ) : (
                      <AlertTriangle className="h-3 w-3" />
                    )}
                    {topAlert.shortLabel}
                  </span>
                )}
              </>
            )}
          </div>
        </div>
      </div>

      <Link
        to="/weather"
        className="inline-flex h-9 shrink-0 items-center justify-center gap-1.5 rounded-xl bg-[#1B4332] px-4 text-xs sm:text-sm font-semibold text-white hover:bg-[#143326] transition-colors duration-150 self-start sm:self-center whitespace-nowrap"
      >
        <span>
          {language === 'te' ? 'పూర్తి వాతావరణ నివేదిక చూడండి' : 'View Full Weather Report'}
        </span>
        <ArrowRight className="h-4 w-4" />
      </Link>
    </section>
  )
}
