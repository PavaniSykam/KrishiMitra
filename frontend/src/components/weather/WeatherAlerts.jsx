import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  AlertTriangle,
  CheckCircle2,
  CloudRain,
  Droplets,
  Loader2,
  MapPin,
  RefreshCw,
  Sprout,
  Sun,
  Thermometer,
  Wind,
} from 'lucide-react'
import { localizeCropName, useLanguage } from '../../contexts/LanguageContext'
import { fetchBackendWeather } from '../../services/weatherService'

export const AP_LOCATIONS = [
  { id: 'vijayawada', name: { en: 'Vijayawada', te: 'విజయవాడ' }, lat: 16.5062, lon: 80.648 },
  { id: 'guntur', name: { en: 'Guntur', te: 'గుంటూరు' }, lat: 16.3067, lon: 80.4365 },
  { id: 'eluru', name: { en: 'Eluru', te: 'ఏలూరు' }, lat: 16.7107, lon: 81.0952 },
  { id: 'kurnool', name: { en: 'Kurnool', te: 'కర్నూలు' }, lat: 15.8281, lon: 78.0373 },
  {
    id: 'visakhapatnam',
    name: { en: 'Visakhapatnam', te: 'విశాఖపట్నం' },
    lat: 17.6868,
    lon: 83.2185,
  },
]

export const WEATHER_CROPS = [
  { value: 'Tomato', label: { en: 'Tomato', te: 'టమాటా' } },
  { value: 'Chilli', label: { en: 'Chilli', te: 'మిర్చి' } },
  { value: 'Cotton', label: { en: 'Cotton', te: 'పత్తి' } },
]

export const CROP_STAGES = [
  { value: 'seedling', label: { en: 'Seedling / Nursery', te: 'నారు దశ' } },
  { value: 'vegetative', label: { en: 'Vegetative', te: 'మొక్క పెరుగుదల దశ' } },
  { value: 'flowering', label: { en: 'Flowering / Fruit Set', te: 'పూత / పిందె దశ' } },
  { value: 'harvest', label: { en: 'Fruiting / Harvest', te: 'కాయ / కోత దశ' } },
]

const COPY = {
  en: {
    title: 'Weather-Based Crop Alerts',
    subtitle: 'Live local conditions and preventive advisories for your crop.',
    locationLabel: 'Location',
    cropLabel: 'Crop',
    stageLabel: 'Crop Stage',
    refresh: 'Refresh',
    loading: 'Fetching live weather conditions...',
    errorTitle: 'Unable to load weather data',
    errorBody: 'Please check your internet connection and try again.',
    retry: 'Retry',
    temp: 'Temperature',
    humidity: 'Humidity',
    rainChance: 'Rain Chance (12h)',
    windSpeed: 'Wind Speed',
    advisoriesHeading: 'Field Advisories',
    sourceNote: 'Live data via Open-Meteo (Asia/Kolkata)',
    updatedAt: 'Updated',
  },
  te: {
    title: 'వాతావరణ ఆధారిత పంట హెచ్చరికలు',
    subtitle: 'మీ పంట కోసం ప్రత్యక్ష వాతావరణ వివరాలు మరియు నివారణ సూచనలు.',
    locationLabel: 'ప్రాంతం',
    cropLabel: 'పంట',
    stageLabel: 'పంట దశ',
    refresh: 'రిఫ్రెష్',
    loading: 'ప్రత్యక్ష వాతావరణ వివరాలు తీసుకుంటోంది...',
    errorTitle: 'వాతావరణ డేటాను లోడ్ చేయలేకపోయాము',
    errorBody: 'దయచేసి మీ ఇంటర్నెట్ కనెక్షన్‌ను తనిఖీ చేసి మళ్లీ ప్రయత్నించండి.',
    retry: 'మళ్లీ ప్రయత్నించండి',
    temp: 'ఉష్ణోగ్రత',
    humidity: 'తేమ శాతం',
    rainChance: 'వర్షం అవకాశం (12 గం.)',
    windSpeed: 'గాలి వేగం',
    advisoriesHeading: 'పొలం సలహాలు',
    sourceNote: 'Open-Meteo ప్రత్యక్ష డేటా (Asia/Kolkata)',
    updatedAt: 'నవీకరణ',
  },
}

function getNext12HourMaxRain(hourly) {
  const times = hourly?.time
  const probs = hourly?.precipitation_probability
  if (!Array.isArray(times) || !Array.isArray(probs) || probs.length === 0) return 0

  const now = Date.now()
  let startIdx = times.findIndex((ts) => new Date(ts).getTime() >= now)
  if (startIdx < 0) startIdx = 0

  const windowSlice = probs
    .slice(startIdx, startIdx + 12)
    .map((v) => (typeof v === 'number' && !Number.isNaN(v) ? v : 0))

  if (windowSlice.length === 0) return 0
  return Math.round(Math.max(...windowSlice))
}

export async function fetchOpenMeteoWeather(location, language = 'en') {
  const params = new URLSearchParams({
    latitude: String(location.lat),
    longitude: String(location.lon),
    current: 'temperature_2m,relative_humidity_2m,wind_speed_10m',
    hourly: 'precipitation_probability',
    forecast_days: '2',
    timezone: 'Asia/Kolkata',
  })

  const response = await fetch(`https://api.open-meteo.com/v1/forecast?${params.toString()}`)
  if (!response.ok) {
    throw new Error(`Weather API responded with status ${response.status}`)
  }
  const data = await response.json()
  const current = data?.current || {}

  return {
    temperature: Math.round(Number(current.temperature_2m ?? 0)),
    humidity: Math.round(Number(current.relative_humidity_2m ?? 0)),
    windSpeed: Math.round(Number(current.wind_speed_10m ?? 0)),
    rainChance: getNext12HourMaxRain(data?.hourly),
    fetchedAt: new Date().toLocaleTimeString(language === 'te' ? 'te-IN' : 'en-IN', {
      hour: '2-digit',
      minute: '2-digit',
    }),
  }
}

export function buildCropAlerts(weather, cropLabel, stage = null, language = 'en') {
  const alerts = []
  const cropText = cropLabel || (language === 'te' ? 'మీ పంట' : 'your crop')
  const covered = { humidity: false, rain: false, temp: false, wind: false }

  // Stage-specific rules
  if (stage === 'seedling' && (weather.rainChance >= 50 || weather.humidity >= 75)) {
    covered.rain = weather.rainChance >= 50
    covered.humidity = weather.humidity >= 75
    alerts.push({
      id: 'seedling-damping-off',
      severity: 'warning',
      shortLabel: language === 'te' ? 'నారు కుళ్లు ప్రమాదం' : 'Damping-off Risk',
      title:
        language === 'te'
          ? 'నారు కుళ్లు (Damping-off) మరియు వేరు కుళ్లు ప్రమాదం'
          : 'High Risk of Damping-off & Root Rot',
      body:
        language === 'te'
          ? `నారు దశలో అధిక తేమ (${weather.humidity}%) లేదా వర్షం (${weather.rainChance}%) వల్ల నారు కుళ్లు మరియు వేరు కుళ్లు వచ్చే అవకాశం ఉంది. ${cropText} నారుమడిలో నీరు నిల్వ ఉండకుండా సరైన డ్రైనేజీ ఏర్పాటు చేయండి.`
          : `During the seedling stage, high humidity (${weather.humidity}%) or rain chance (${weather.rainChance}%) raises the risk of damping-off and root rot in ${cropText}. Ensure drainage and avoid waterlogging.`,
    })
  }

  if (stage === 'vegetative' && weather.humidity >= 75) {
    covered.humidity = true
    alerts.push({
      id: 'veg-blight-risk',
      severity: 'warning',
      shortLabel: language === 'te' ? 'శిలీంద్ర తెగులు ప్రమాదం' : 'High Fungal Risk',
      title:
        language === 'te'
          ? 'ఎర్లీ బ్లైట్ / ఆకు మచ్చ తెగులు ప్రమాదం ఎక్కువ'
          : 'Elevated Early Blight / Leaf Spot Risk',
      body:
        language === 'te'
          ? `మొక్క పెరుగుదల దశలో తేమ ${weather.humidity}% వద్ద ఉంది. ${cropText} లో ఎర్లీ బ్లైట్ మరియు ఆకు మచ్చ తెగులు ప్రమాదం ఎక్కువ. సాయంత్రం పైనుండి నీరు పోయడం నివారించి, కింది ఆకులను పరిశీలించండి.`
          : `Humidity is ${weather.humidity}% during the vegetative stage, elevating Early Blight and Leaf Spot risk in ${cropText}. Avoid evening overhead irrigation and scout lower leaves.`,
    })
  }

  if (stage === 'vegetative' && weather.windSpeed >= 20) {
    covered.wind = true
    alerts.push({
      id: 'veg-wind-stress',
      severity: 'caution',
      shortLabel: language === 'te' ? 'బలమైన గాలులు' : 'Gusty Wind',
      title:
        language === 'te'
          ? 'బలమైన గాలులు — లేత కాండాలపై ఒత్తిడి'
          : 'Strong Winds May Stress Young Stems',
      body:
        language === 'te'
          ? `గాలి వేగం ${weather.windSpeed} కి.మీ/గం వద్ద ఉంది. ${cropText} లేత కాండాలకు ఒత్తిడి కలుగవచ్చు; ఆకు పిచికారీని (foliar spraying) వాయిదా వేయండి.`
          : `Wind speed is ${weather.windSpeed} km/h, which may stress young ${cropText} stems. Hold foliar spraying until winds calm down.`,
    })
  }

  if (stage === 'flowering' && weather.temperature >= 34) {
    covered.temp = true
    alerts.push({
      id: 'flowering-heat-drop',
      severity: 'warning',
      shortLabel: language === 'te' ? 'పూత రాలే ప్రమాదం' : 'Flower Drop Risk',
      title:
        language === 'te'
          ? 'పూత రాలడం మరియు పరాగసంపర్క లోపం ప్రమాదం'
          : 'High Risk of Flower Drop & Poor Pollination',
      body:
        language === 'te'
          ? `పూత / పిందె దశలో ఉష్ణోగ్రత ${weather.temperature}°C వద్ద ఉంది. వేడి ఒత్తిడిని తగ్గించడానికి ${cropText} కు ఉదయం వేళల్లో నీరు పోసి, మల్చింగ్ వాడండి.`
          : `Temperature is ${weather.temperature}°C during flowering/fruit set in ${cropText}. Irrigate early morning and use mulching to reduce heat stress and flower drop.`,
    })
  }

  if (stage === 'flowering' && weather.rainChance >= 50) {
    covered.rain = true
    alerts.push({
      id: 'flowering-rain-pollination',
      severity: 'warning',
      shortLabel: language === 'te' ? 'వర్ష సూచన' : 'Rain Expected',
      title:
        language === 'te'
          ? 'వర్షం వల్ల పరాగసంపర్కానికి ఆటంకం'
          : 'Rain May Disrupt Pollination & Wash Off Sprays',
      body:
        language === 'te'
          ? `రాబోయే 12 గంటల్లో వర్షం అవకాశం ${weather.rainChance}% ఉంది. ${cropText} పూత దశలో పరాగసంపర్కం ప్రభావితమై మందు కొట్టుకుపోవచ్చు; పిచికారీని వాయిదా వేయండి.`
          : `Rain probability is ${weather.rainChance}% over the next 12 hours, which may disrupt pollination and wash off sprays in ${cropText}. Postpone spraying.`,
    })
  }

  if (stage === 'harvest' && (weather.rainChance >= 50 || weather.humidity >= 75)) {
    covered.rain = weather.rainChance >= 50
    covered.humidity = weather.humidity >= 75
    alerts.push({
      id: 'harvest-moisture-risk',
      severity: 'warning',
      shortLabel: language === 'te' ? 'కాయ కుళ్లు / తేమ ప్రమాదం' : 'Fruit Rot Risk',
      title:
        language === 'te'
          ? 'కాయ కుళ్లు / పత్తి మరకల ప్రమాదం'
          : 'Risk of Fruit Rot / Lint Staining',
      body:
        language === 'te'
          ? `కోత దశలో అధిక తేమ (${weather.humidity}%) లేదా వర్ష సూచన (${weather.rainChance}%) ఉంది. ${cropText} కోత/పిచికారీని వాయిదా వేసి, కోసిన దిగుబడిని తేమ నుండి రక్షించండి.`
          : `High humidity (${weather.humidity}%) or rain chance (${weather.rainChance}%) during harvest risks fruit rot or lint staining in ${cropText}. Hold picking/spraying and protect harvested produce from moisture.`,
    })
  }

  // General fallback / additional rules
  if (!covered.humidity && weather.humidity >= 75) {
    alerts.push({
      id: 'fungal-risk',
      severity: 'warning',
      shortLabel: language === 'te' ? 'శిలీంద్ర తెగులు ప్రమాదం' : 'High Fungal Risk',
      title:
        language === 'te'
          ? 'అధిక శిలీంద్ర / ఆకు మచ్చ తెగులు ప్రమాదం'
          : 'High Fungal / Early Blight / Leaf Spot Risk',
      body:
        language === 'te'
          ? `గాలిలో తేమ ${weather.humidity}% వద్ద అధికంగా ఉంది. ${cropText} లో ఎర్లీ బ్లైట్ మరియు ఆకు మచ్చ తెగులు వ్యాపించే అవకాశం ఉంది. సాయంత్రం పైనుండి నీరు పోయడం నివారించండి.`
          : `Humidity is elevated at ${weather.humidity}%, increasing fungal, Early Blight, and Leaf Spot risk in ${cropText}. Avoid evening overhead irrigation.`,
    })
  }

  if (!covered.rain && weather.rainChance >= 50) {
    alerts.push({
      id: 'rain-spray',
      severity: 'warning',
      shortLabel: language === 'te' ? 'వర్ష సూచన' : 'Rain Expected',
      title:
        language === 'te'
          ? 'మందుల పిచికారీ వాయిదా వేయండి — వర్ష సూచన'
          : 'Hold Spraying & Check Field Drainage',
      body:
        language === 'te'
          ? `రాబోయే 12 గంటల్లో వర్షం పడే అవకాశం ${weather.rainChance}% ఉంది. శిలీంద్రనాశనులు లేదా పురుగుమందుల పిచికారీని వాయిదా వేసి, ${cropText} పొలంలో డ్రైనేజీని తనిఖీ చేయండి.`
          : `Rain probability is ${weather.rainChance}% over the next 12 hours. Hold fungicide/pesticide spraying and check drainage channels in ${cropText}.`,
    })
  }

  if (!covered.temp && weather.temperature >= 34) {
    alerts.push({
      id: 'heat-stress',
      severity: 'caution',
      shortLabel: language === 'te' ? 'వేడి ఒత్తిడి' : 'Heat Stress',
      title:
        language === 'te'
          ? 'అధిక ఉష్ణోగ్రత / వేడి ఒత్తిడి సూచన'
          : 'Heat Stress Advisory',
      body:
        language === 'te'
          ? `ఉష్ణోగ్రత ${weather.temperature}°C వద్ద ఉంది. ${cropText} ను వేడి ఒత్తిడి నుండి రక్షించడానికి ఉదయం వేళల్లో నీరు పోసి, మల్చింగ్ వాడండి.`
          : `Temperature has reached ${weather.temperature}°C. Water ${cropText} early in the morning and use organic mulching to reduce heat stress.`,
    })
  }

  if (!covered.wind && weather.windSpeed >= 20) {
    alerts.push({
      id: 'wind-drift',
      severity: 'caution',
      shortLabel: language === 'te' ? 'బలమైన గాలులు' : 'Gusty Wind',
      title:
        language === 'te'
          ? 'బలమైన గాలుల హెచ్చరిక — పిచికారీ నివారించండి'
          : 'Gusty Wind Warning',
      body:
        language === 'te'
          ? `గాలి వేగం ${weather.windSpeed} కి.మీ/గం వద్ద ఉంది. మందు ఇతర పంటలపైకి వెళ్లకుండా (spray drift) ఉండటానికి పిచికారీని వాయిదా వేయండి.`
          : `Wind speed is ${weather.windSpeed} km/h. Avoid foliar spraying during gusty conditions to prevent spray drift.`,
    })
  }

  if (alerts.length === 0) {
    alerts.push({
      id: 'favorable',
      severity: 'ok',
      shortLabel: language === 'te' ? 'అనుకూల వాతావరణం' : 'Favorable',
      title:
        language === 'te'
          ? 'పొలం పనులకు అనుకూల వాతావరణం'
          : 'Favorable Field Conditions',
      body:
        language === 'te'
          ? `ప్రస్తుత వాతావరణం ${cropText} పంటకు మరియు సాధారణ పొలం పనులకు అనుకూలంగా ఉంది. నేలలో తేమను గమనిస్తూ సాధారణ పర్యవేక్షణ కొనసాగించండి.`
          : `Current weather is favorable for ${cropText} and routine field activities. Continue regular scouting and balanced irrigation.`,
    })
  }

  return alerts
}

export default function WeatherAlerts({ crop: initialCrop = 'Tomato', language: languageProp }) {
  const { language: contextLanguage } = useLanguage()
  const language = languageProp === 'te' || languageProp === 'en' ? languageProp : contextLanguage
  const copy = COPY[language] || COPY.en

  const normalizedInitialCrop =
    WEATHER_CROPS.find((c) => c.value.toLowerCase() === String(initialCrop).toLowerCase())?.value ||
    'Tomato'

  const [locationId, setLocationId] = useState(AP_LOCATIONS[0].id)
  const [selectedCrop, setSelectedCrop] = useState(normalizedInitialCrop)
  const [selectedStage, setSelectedStage] = useState('vegetative')
  const [weather, setWeather] = useState(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState('')

  const selectedLocation = useMemo(
    () => AP_LOCATIONS.find((loc) => loc.id === locationId) || AP_LOCATIONS[0],
    [locationId]
  )

  const loadWeather = useCallback(async () => {
    setIsLoading(true)
    setError('')
    try {
      const result = await fetchBackendWeather(selectedLocation.name.en, language)
      setWeather(result)
    } catch (err) {
      setError(err?.message || copy.errorBody)
    } finally {
      setIsLoading(false)
    }
  }, [selectedLocation, language, copy.errorBody])

  useEffect(() => {
    loadWeather()
  }, [loadWeather])

  const localizedCrop = localizeCropName(
    selectedCrop === 'Chilli' ? 'Chili' : selectedCrop,
    language
  )

  const alerts = useMemo(() => {
    if (!weather) return []
    return buildCropAlerts(weather, localizedCrop, selectedStage, language)
  }, [weather, localizedCrop, selectedStage, language])

  const statCards = weather
    ? [
        {
          id: 'temp',
          label: copy.temp,
          value: `${weather.temperature}°C`,
          icon: Thermometer,
          tint:
            weather.temperature >= 34
              ? 'bg-[#FEF6E0] border-[#FDE68A] text-[#B45309]'
              : 'bg-[#FAFAF5] border-[#E6E2D3] text-[#143A26]',
        },
        {
          id: 'humidity',
          label: copy.humidity,
          value: `${weather.humidity}%`,
          icon: Droplets,
          tint:
            weather.humidity >= 75
              ? 'bg-[#FEF6E0] border-[#FDE68A] text-[#B45309]'
              : 'bg-[#FAFAF5] border-[#E6E2D3] text-[#143A26]',
        },
        {
          id: 'rain',
          label: copy.rainChance,
          value: `${weather.rainChance}%`,
          icon: CloudRain,
          tint:
            weather.rainChance >= 50
              ? 'bg-[#EFF6FF] border-[#DBEAFE] text-[#1D4ED8]'
              : 'bg-[#FAFAF5] border-[#E6E2D3] text-[#143A26]',
        },
        {
          id: 'wind',
          label: copy.windSpeed,
          value: `${weather.windSpeed} km/h`,
          icon: Wind,
          tint:
            weather.windSpeed >= 20
              ? 'bg-[#FEF6E0] border-[#FDE68A] text-[#B45309]'
              : 'bg-[#FAFAF5] border-[#E6E2D3] text-[#143A26]',
        },
      ]
    : []

  return (
    <section className="rounded-2xl border border-[#E6E2D3] bg-[#FAFAF5] shadow-xs overflow-hidden">
      {/* Controls Header */}
      <div className="px-5 py-4 bg-white border-b border-[#E6E2D3] flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <Sun className="h-5 w-5 text-[#D97706] shrink-0" />
            <h2 className="text-base font-bold text-[#143A26]">{copy.title}</h2>
          </div>
          <p className="text-xs text-gray-600 mt-0.5">{copy.subtitle}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2 shrink-0">
          {/* Location Selector */}
          <div className="relative">
            <label htmlFor="weather-location-select" className="sr-only">
              {copy.locationLabel}
            </label>
            <MapPin className="pointer-events-none h-3.5 w-3.5 text-[#143A26] absolute left-3 top-1/2 -translate-y-1/2" />
            <select
              id="weather-location-select"
              value={locationId}
              onChange={(e) => setLocationId(e.target.value)}
              className="h-9 rounded-xl border border-[#E6E2D3] bg-[#FAFAF5] pl-8 pr-7 text-xs sm:text-sm font-medium text-[#143A26] focus:outline-none focus:ring-2 focus:ring-[#1B4332]/25 focus:border-[#1B4332] cursor-pointer"
            >
              {AP_LOCATIONS.map((loc) => (
                <option key={loc.id} value={loc.id}>
                  {loc.name[language] || loc.name.en}
                </option>
              ))}
            </select>
          </div>

          {/* Crop Selector */}
          <div className="relative">
            <label htmlFor="weather-crop-select" className="sr-only">
              {copy.cropLabel}
            </label>
            <Sprout className="pointer-events-none h-3.5 w-3.5 text-[#143A26] absolute left-3 top-1/2 -translate-y-1/2" />
            <select
              id="weather-crop-select"
              value={selectedCrop}
              onChange={(e) => setSelectedCrop(e.target.value)}
              className="h-9 rounded-xl border border-[#E6E2D3] bg-[#FAFAF5] pl-8 pr-7 text-xs sm:text-sm font-medium text-[#143A26] focus:outline-none focus:ring-2 focus:ring-[#1B4332]/25 focus:border-[#1B4332] cursor-pointer"
            >
              {WEATHER_CROPS.map((item) => (
                <option key={item.value} value={item.value}>
                  {item.label[language] || item.label.en}
                </option>
              ))}
            </select>
          </div>

          {/* Crop Stage Selector */}
          <div className="relative">
            <label htmlFor="weather-stage-select" className="sr-only">
              {copy.stageLabel}
            </label>
            <select
              id="weather-stage-select"
              value={selectedStage}
              onChange={(e) => setSelectedStage(e.target.value)}
              className="h-9 rounded-xl border border-[#E6E2D3] bg-[#FAFAF5] px-3 pr-7 text-xs sm:text-sm font-medium text-[#143A26] focus:outline-none focus:ring-2 focus:ring-[#1B4332]/25 focus:border-[#1B4332] cursor-pointer"
            >
              {CROP_STAGES.map((stage) => (
                <option key={stage.value} value={stage.value}>
                  {stage.label[language] || stage.label.en}
                </option>
              ))}
            </select>
          </div>

          <button
            type="button"
            onClick={loadWeather}
            disabled={isLoading}
            aria-label={copy.refresh}
            title={copy.refresh}
            className="inline-flex h-9 w-9 items-center justify-center rounded-xl border border-[#E6E2D3] bg-white text-[#143A26] hover:bg-[#E9F2EC] transition-colors duration-150 cursor-pointer disabled:opacity-50"
          >
            <RefreshCw className={`h-4 w-4 ${isLoading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {/* Body */}
      <div className="p-5 space-y-5">
        {isLoading ? (
          <div className="py-12 flex flex-col items-center justify-center gap-2.5 text-center">
            <Loader2 className="h-7 w-7 animate-spin text-[#1B4332]" />
            <p className="text-sm font-medium text-gray-600">{copy.loading}</p>
          </div>
        ) : error ? (
          <div className="rounded-xl border border-red-200 bg-red-50 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-start gap-2.5">
              <AlertTriangle className="h-5 w-5 text-red-600 shrink-0 mt-0.5" />
              <div>
                <p className="text-sm font-bold text-red-900">{copy.errorTitle}</p>
                <p className="text-xs text-red-700 mt-0.5">{error}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={loadWeather}
              className="inline-flex h-9 shrink-0 items-center justify-center gap-1.5 rounded-xl bg-[#1B4332] px-4 text-xs font-semibold text-white hover:bg-[#143326] transition-colors duration-150 cursor-pointer"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              <span>{copy.retry}</span>
            </button>
          </div>
        ) : (
          <>
            {/* 4 Stat Cards */}
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-3.5">
              {statCards.map(({ id, label, value, icon: Icon, tint }) => (
                <div
                  key={id}
                  className={`rounded-2xl border px-4 py-3.5 flex items-center gap-3 shadow-xs ${tint}`}
                >
                  <span className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-white/85 border border-black/5">
                    <Icon className="h-5 w-5" />
                  </span>
                  <div className="min-w-0">
                    <p className="text-xs font-medium text-gray-600 truncate">{label}</p>
                    <p className="text-lg font-bold leading-tight mt-0.5">{value}</p>
                  </div>
                </div>
              ))}
            </div>

            {/* Rule-based Crop Alerts */}
            <div className="space-y-3">
              <p className="text-xs font-semibold uppercase tracking-wide text-gray-500">
                {copy.advisoriesHeading}
              </p>

              {alerts.map((alert) => {
                const isOk = alert.severity === 'ok'
                const isWarning = alert.severity === 'warning'
                return (
                  <div
                    key={alert.id}
                    className={`flex items-start gap-3 rounded-xl border border-l-4 p-4 ${
                      isOk
                        ? 'bg-[#ECFDF3] border-[#D1FADF] border-l-[#1B4332] text-[#143A26]'
                        : isWarning
                          ? 'bg-[#FEF6E0] border-[#F3DFA6] border-l-[#D97706] text-[#92400E]'
                          : 'bg-white border-[#E6E2D3] border-l-[#D97706] text-[#1C241E]'
                    }`}
                  >
                    {isOk ? (
                      <CheckCircle2 className="h-5 w-5 text-[#1B4332] shrink-0 mt-0.5" />
                    ) : (
                      <AlertTriangle className="h-5 w-5 text-[#D97706] shrink-0 mt-0.5" />
                    )}
                    <div className="min-w-0">
                      <p className="text-sm font-bold leading-snug">{alert.title}</p>
                      <p className="text-xs sm:text-sm leading-relaxed mt-1 opacity-90">
                        {alert.body}
                      </p>
                    </div>
                  </div>
                )
              })}
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-gray-500 pt-1">
              <span>{copy.sourceNote}</span>
              {weather?.fetchedAt && (
                <span>
                  {copy.updatedAt}: {weather.fetchedAt}
                </span>
              )}
            </div>

            {weather?.advisoryNotes?.length > 0 && (
              <div className="rounded-xl border border-[#E6E2D3] bg-white p-3.5 space-y-1.5">
                <p className="text-[11px] font-semibold uppercase tracking-wide text-gray-500">
                  {language === 'te' ? 'బ్యాకెండ్ సలహా గమనికలు' : 'Server Advisory Notes'}
                </p>
                <ul className="list-disc list-inside text-xs text-gray-700 space-y-1">
                  {weather.advisoryNotes.map((note, idx) => (
                    <li key={idx}>{note}</li>
                  ))}
                </ul>
              </div>
            )}
          </>
        )}
      </div>
    </section>
  )
}
