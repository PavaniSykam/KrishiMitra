import { useAuth } from '../contexts/AuthContext'
import { useLanguage } from '../contexts/LanguageContext'
import WeatherAlerts from '../components/weather/WeatherAlerts'

export default function WeatherPage() {
  const { user } = useAuth()
  const { t, language } = useLanguage()

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-[#143A26]">{t.nav.weather}</h1>
        <p className="mt-1 text-sm text-gray-600">
          {language === 'te'
            ? 'మీ ప్రాంతం మరియు పంటకు అనుగుణంగా ప్రత్యక్ష వాతావరణ హెచ్చరికలు.'
            : 'Real-time weather conditions and preventive crop alerts for Andhra Pradesh.'}
        </p>
      </div>

      <WeatherAlerts crop={user?.primaryCrops?.[0] || 'Tomato'} language={language} />
    </div>
  )
}
