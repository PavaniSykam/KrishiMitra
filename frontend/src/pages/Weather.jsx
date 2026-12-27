import { useState } from 'react'
import {
  AlertCircle,
  AlertTriangle,
  CloudRain,
  CloudSun,
  Droplets,
  Loader2,
  MapPin,
  ShieldAlert,
  Thermometer,
  Wind,
} from 'lucide-react'
import { useAuth } from '../contexts/authContextStore'
import { useLanguage } from '../contexts/languageUtils'
import { useToast } from '../components/common/toastContext'
import { fetchWeatherAdvisory } from '../services/weatherService'

const GROWTH_STAGES = ['Unknown', 'Seedling', 'Vegetative', 'Flowering', 'Fruiting', 'Harvesting']
const COMMON_CROPS = ['Rice', 'Tomato', 'Chilli', 'Cotton', 'Maize', 'Groundnut']

const SEVERITY_STYLES = {
  high: 'bg-red-50 border-red-300 text-red-900',
  medium: 'bg-[#FEF6E0] border-[#D97706]/50 text-amber-950',
  low: 'bg-[#E9F2EC] border-[#2D6A4F]/40 text-[#1B4332]',
}

function formatMetric(value, unit = '') {
  if (value === null || value === undefined || Number.isNaN(value)) return '—'
  return unit ? `${value} ${unit}` : String(value)
}

export default function Weather() {
  const { user } = useAuth()
  const { language, t } = useLanguage()
  const { showToast } = useToast()
  const w = t.weather

  const [location, setLocation] = useState(user?.district || '')
  const [crop, setCrop] = useState(user?.primaryCrops?.[0] || 'Rice')
  const [growthStage, setGrowthStage] = useState('Flowering')
  const [latitude, setLatitude] = useState('')
  const [longitude, setLongitude] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')
  const [advisory, setAdvisory] = useState(null)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setIsLoading(true)

    try {
      const data = await fetchWeatherAdvisory({
        location,
        latitude,
        longitude,
        crop,
        growthStage,
        preferredLanguage: language,
      })
      setAdvisory(data)
    } catch (err) {
      const msg = err?.message || w.genericError
      setError(msg)
      showToast(msg, 'error')
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      <header className="rounded-2xl border border-[#E6E2D3] bg-white p-5 sm:p-6 shadow-xs">
        <div className="flex items-start gap-3.5">
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#E9F2EC] text-[#1B4332]">
            <CloudSun className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-[#1C241E]">{w.title}</h1>
            <p className="mt-1 text-sm text-gray-600 leading-relaxed">{w.subtitle}</p>
          </div>
        </div>
      </header>

      <section className="rounded-2xl border border-[#E6E2D3] bg-white p-5 sm:p-6 shadow-xs">
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <div>
              <label htmlFor="weather-location" className="block text-xs font-semibold text-[#1B4332] mb-1.5">
                {w.locationLabel}
              </label>
              <input
                id="weather-location"
                type="text"
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                placeholder={w.locationPlaceholder}
                className="w-full rounded-xl border border-[#E6E2D3] bg-[#F8F6EE]/50 px-3.5 py-2.5 text-sm text-[#1C241E] focus:border-[#1B4332] focus:bg-white focus:outline-none"
              />
            </div>

            <div>
              <label htmlFor="weather-crop" className="block text-xs font-semibold text-[#1B4332] mb-1.5">
                {w.cropLabel} *
              </label>
              <input
                id="weather-crop"
                type="text"
                list="weather-crop-options"
                value={crop}
                onChange={(e) => setCrop(e.target.value)}
                placeholder={w.cropPlaceholder}
                required
                className="w-full rounded-xl border border-[#E6E2D3] bg-[#F8F6EE]/50 px-3.5 py-2.5 text-sm text-[#1C241E] focus:border-[#1B4332] focus:bg-white focus:outline-none"
              />
              <datalist id="weather-crop-options">
                {COMMON_CROPS.map((c) => (
                  <option key={c} value={c} />
                ))}
              </datalist>
            </div>

            <div>
              <label htmlFor="weather-stage" className="block text-xs font-semibold text-[#1B4332] mb-1.5">
                {w.growthStageLabel}
              </label>
              <select
                id="weather-stage"
                value={growthStage}
                onChange={(e) => setGrowthStage(e.target.value)}
                className="w-full rounded-xl border border-[#E6E2D3] bg-[#F8F6EE]/50 px-3.5 py-2.5 text-sm text-[#1C241E] focus:border-[#1B4332] focus:bg-white focus:outline-none"
              >
                {GROWTH_STAGES.map((stage) => (
                  <option key={stage} value={stage}>
                    {w.stages[stage] || stage}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="weather-lat" className="block text-xs font-semibold text-[#1B4332] mb-1.5">
                {w.latitudeLabel}
              </label>
              <input
                id="weather-lat"
                type="number"
                step="any"
                value={latitude}
                onChange={(e) => setLatitude(e.target.value)}
                placeholder="16.5062"
                className="w-full rounded-xl border border-[#E6E2D3] bg-[#F8F6EE]/50 px-3.5 py-2.5 text-sm text-[#1C241E] focus:border-[#1B4332] focus:bg-white focus:outline-none"
              />
            </div>

            <div>
              <label htmlFor="weather-lon" className="block text-xs font-semibold text-[#1B4332] mb-1.5">
                {w.longitudeLabel}
              </label>
              <input
                id="weather-lon"
                type="number"
                step="any"
                value={longitude}
                onChange={(e) => setLongitude(e.target.value)}
                placeholder="80.6480"
                className="w-full rounded-xl border border-[#E6E2D3] bg-[#F8F6EE]/50 px-3.5 py-2.5 text-sm text-[#1C241E] focus:border-[#1B4332] focus:bg-white focus:outline-none"
              />
            </div>

            <div className="flex items-end">
              <button
                type="submit"
                disabled={isLoading}
                className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-[#1B4332] px-5 py-2.5 text-sm font-semibold text-white hover:bg-[#143326] disabled:opacity-60 transition-colors cursor-pointer"
              >
                {isLoading ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    <span>{w.loadingBtn}</span>
                  </>
                ) : (
                  <>
                    <CloudSun className="h-4 w-4" />
                    <span>{w.submitBtn}</span>
                  </>
                )}
              </button>
            </div>
          </div>

          {error && (
            <div
              role="alert"
              className="flex items-start gap-2.5 rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-900"
            >
              <AlertCircle className="h-4 w-4 mt-0.5 shrink-0 text-red-600" />
              <span>{error}</span>
            </div>
          )}
        </form>
      </section>

      {advisory && (
        <div className="space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-[#E9F2EC] border border-[#2D6A4F]/25 px-4 py-3 text-sm text-[#1B4332]">
            <div className="flex items-center gap-2 font-semibold">
              <MapPin className="h-4 w-4 shrink-0" />
              <span>{advisory.location_name}</span>
              <span className="text-xs font-normal text-gray-600">
                ({advisory.latitude?.toFixed(3)}, {advisory.longitude?.toFixed(3)})
              </span>
            </div>
            <div className="text-xs font-medium">
              {advisory.crop} • {advisory.growth_stage}
            </div>
          </div>

          {/* Current Weather & 5-Day Forecast */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <section className="rounded-2xl border border-[#E6E2D3] bg-white p-5 shadow-xs">
              <h2 className="text-base font-bold text-[#1C241E]">{w.currentTitle}</h2>
              {advisory.current_weather?.observed_at && (
                <p className="mt-0.5 text-xs text-gray-500">
                  {w.observedAt}: {advisory.current_weather.observed_at}
                </p>
              )}
              <div className="mt-4 grid grid-cols-2 gap-3">
                <div className="rounded-xl bg-[#F8F6EE] p-3 border border-[#E6E2D3]/70">
                  <div className="flex items-center gap-1.5 text-xs text-gray-600">
                    <Thermometer className="h-3.5 w-3.5 text-[#1B4332]" />
                    <span>{w.tempLabel}</span>
                  </div>
                  <p className="mt-1 text-lg font-bold text-[#1C241E]">
                    {formatMetric(advisory.current_weather?.temperature_c, '°C')}
                  </p>
                </div>
                <div className="rounded-xl bg-[#F8F6EE] p-3 border border-[#E6E2D3]/70">
                  <div className="flex items-center gap-1.5 text-xs text-gray-600">
                    <Droplets className="h-3.5 w-3.5 text-[#1B4332]" />
                    <span>{w.humidityLabel}</span>
                  </div>
                  <p className="mt-1 text-lg font-bold text-[#1C241E]">
                    {formatMetric(advisory.current_weather?.humidity_percent, '%')}
                  </p>
                </div>
                <div className="rounded-xl bg-[#F8F6EE] p-3 border border-[#E6E2D3]/70">
                  <div className="flex items-center gap-1.5 text-xs text-gray-600">
                    <CloudRain className="h-3.5 w-3.5 text-[#1B4332]" />
                    <span>{w.precipLabel}</span>
                  </div>
                  <p className="mt-1 text-lg font-bold text-[#1C241E]">
                    {formatMetric(advisory.current_weather?.precipitation_mm, 'mm')}
                  </p>
                </div>
                <div className="rounded-xl bg-[#F8F6EE] p-3 border border-[#E6E2D3]/70">
                  <div className="flex items-center gap-1.5 text-xs text-gray-600">
                    <Wind className="h-3.5 w-3.5 text-[#1B4332]" />
                    <span>{w.windLabel}</span>
                  </div>
                  <p className="mt-1 text-lg font-bold text-[#1C241E]">
                    {formatMetric(advisory.current_weather?.wind_speed_kmh, 'km/h')}
                  </p>
                </div>
              </div>
            </section>

            <section className="rounded-2xl border border-[#E6E2D3] bg-white p-5 shadow-xs">
              <h2 className="text-base font-bold text-[#1C241E]">
                {advisory.forecast_summary?.days || 5}-{w.forecastTitleSuffix}
              </h2>
              <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
                <div className="rounded-xl bg-[#F8F6EE] p-3 border border-[#E6E2D3]/70">
                  <span className="text-xs text-gray-600">{w.tempRangeLabel}</span>
                  <p className="mt-1 font-bold text-[#1C241E]">
                    {formatMetric(advisory.forecast_summary?.temp_min_c, '°C')} –{' '}
                    {formatMetric(advisory.forecast_summary?.temp_max_c, '°C')}
                  </p>
                </div>
                <div className="rounded-xl bg-[#F8F6EE] p-3 border border-[#E6E2D3]/70">
                  <span className="text-xs text-gray-600">{w.totalRainLabel}</span>
                  <p className="mt-1 font-bold text-[#1C241E]">
                    {formatMetric(advisory.forecast_summary?.total_rainfall_mm, 'mm')}
                  </p>
                </div>
                <div className="rounded-xl bg-[#F8F6EE] p-3 border border-[#E6E2D3]/70">
                  <span className="text-xs text-gray-600">{w.maxHumidityLabel}</span>
                  <p className="mt-1 font-bold text-[#1C241E]">
                    {formatMetric(advisory.forecast_summary?.max_humidity_percent, '%')}
                  </p>
                </div>
                <div className="rounded-xl bg-[#F8F6EE] p-3 border border-[#E6E2D3]/70">
                  <span className="text-xs text-gray-600">{w.maxWindLabel}</span>
                  <p className="mt-1 font-bold text-[#1C241E]">
                    {formatMetric(advisory.forecast_summary?.max_wind_speed_kmh, 'km/h')}
                  </p>
                </div>
              </div>
            </section>
          </div>

          {/* AI Summary */}
          {advisory.summary && (
            <section className="rounded-2xl border border-[#E6E2D3] bg-white p-5 shadow-xs">
              <h2 className="text-base font-bold text-[#1C241E]">{w.summaryTitle}</h2>
              <p className="mt-2 text-sm text-gray-700 leading-relaxed">{advisory.summary}</p>
            </section>
          )}

          {/* Weather Risks */}
          <section className="rounded-2xl border border-[#E6E2D3] bg-white p-5 shadow-xs">
            <div className="flex items-center gap-2">
              <ShieldAlert className="h-5 w-5 text-[#D97706]" />
              <h2 className="text-base font-bold text-[#1C241E]">{w.risksTitle}</h2>
            </div>
            {advisory.weather_risks?.length > 0 ? (
              <div className="mt-3 grid grid-cols-1 md:grid-cols-2 gap-3">
                {advisory.weather_risks.map((risk, idx) => (
                  <div
                    key={`${risk.risk_type}-${idx}`}
                    className={`rounded-xl border p-3.5 ${SEVERITY_STYLES[risk.severity] || SEVERITY_STYLES.medium}`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-sm font-bold">{risk.title}</span>
                      <span className="rounded-full bg-white/70 px-2.5 py-0.5 text-[11px] font-semibold uppercase">
                        {risk.severity}
                      </span>
                    </div>
                    <p className="mt-1 text-xs leading-relaxed">{risk.detail}</p>
                  </div>
                ))}
              </div>
            ) : (
              <p className="mt-2 text-sm text-gray-600">{w.noRisks}</p>
            )}
          </section>

          {/* Irrigation & Crop Protection Advice */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <section className="rounded-2xl border border-[#E6E2D3] bg-white p-5 shadow-xs">
              <h2 className="text-base font-bold text-[#1B4332]">{w.irrigationTitle}</h2>
              {advisory.irrigation_advice?.length > 0 ? (
                <ul className="mt-3 space-y-2 list-disc list-inside text-sm text-gray-700 leading-relaxed">
                  {advisory.irrigation_advice.map((item, idx) => (
                    <li key={idx}>{item}</li>
                  ))}
                </ul>
              ) : (
                <p className="mt-2 text-sm text-gray-500">—</p>
              )}
            </section>

            <section className="rounded-2xl border border-[#E6E2D3] bg-white p-5 shadow-xs">
              <h2 className="text-base font-bold text-[#1B4332]">{w.protectionTitle}</h2>
              {advisory.crop_protection_advice?.length > 0 ? (
                <ul className="mt-3 space-y-2 list-disc list-inside text-sm text-gray-700 leading-relaxed">
                  {advisory.crop_protection_advice.map((item, idx) => (
                    <li key={idx}>{item}</li>
                  ))}
                </ul>
              ) : (
                <p className="mt-2 text-sm text-gray-500">—</p>
              )}
            </section>
          </div>

          {/* Disclaimer & Expert Consultation */}
          <section className="rounded-2xl border border-[#D97706]/40 bg-[#FEF6E0] p-4 sm:p-5 text-xs sm:text-sm text-amber-950 space-y-1.5">
            <div className="flex items-start gap-2.5">
              <AlertTriangle className="h-4 w-4 mt-0.5 shrink-0 text-[#D97706]" />
              <div className="space-y-1">
                <p className="font-semibold">{advisory.disclaimer}</p>
                {advisory.expert_consultation_note && <p>{advisory.expert_consultation_note}</p>}
              </div>
            </div>
          </section>
        </div>
      )}
    </div>
  )
}
