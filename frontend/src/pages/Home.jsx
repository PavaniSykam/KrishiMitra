import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { AlertTriangle, ArrowRight, Clock, Sprout } from 'lucide-react'
import heroFarmerImg from '../assets/hero-farmer.jpg'
import cardDiagnoseImg from '../assets/card-diagnose.png'
import cardChatbotImg from '../assets/card-chatbot.png'
import cardReportsImg from '../assets/card-reports.png'
import { useAuth } from '../contexts/AuthContext'
import {
  localizeCropName,
  localizeIssueText,
  useLanguage,
} from '../contexts/LanguageContext'
import { fetchReports } from '../services/reportService'
import ConfidenceIndicator from '../components/diagnosis/ConfidenceIndicator'
import ReportDownload from '../components/reports/ReportDownload'
import WeatherSummaryCard from '../components/weather/WeatherSummaryCard'

export default function Home() {
  const { user } = useAuth()
  const { t, language } = useLanguage()
  const [recentReports, setRecentReports] = useState([])

  useEffect(() => {
    let active = true
    fetchReports()
      .then((data) => {
        if (active) setRecentReports(data.slice(0, 3))
      })
      .catch(() => {})
    return () => {
      active = false
    }
  }, [])

  const firstName =
    user?.fullName?.split(' ')[0] || (language === 'te' ? 'రైతు' : 'Farmer')

  const quickActions = [
    {
      to: '/diagnosis',
      title: t.home.diagnoseTitle,
      desc: t.home.diagnoseDesc,
      image: cardDiagnoseImg,
      cardClass: 'bg-[#ECFDF3] border-[#D1FADF] hover:border-[#86EFAC]',
    },
    {
      to: '/chatbot',
      title: t.home.chatbotTitle,
      desc: t.home.chatbotDesc,
      image: cardChatbotImg,
      cardClass: 'bg-[#EFF6FF] border-[#DBEAFE] hover:border-[#93C5FD]',
    },
    {
      to: '/reports',
      title: t.home.reportsTitle,
      desc: t.home.reportsDesc,
      image: cardReportsImg,
      cardClass: 'bg-[#FEF9EC] border-[#FDE68A] hover:border-[#FCD34D]',
    },
  ]

  return (
    <div className="space-y-6">
      {/* Seamless Full-bleed Hero Banner */}
      <div
        className="relative overflow-hidden rounded-2xl bg-cover bg-right md:bg-center min-h-[240px] flex items-center p-6 md:p-8 shadow-xs"
        style={{ backgroundImage: `url(${heroFarmerImg})` }}
      >
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 bg-gradient-to-r from-[#143A26]/85 via-[#143A26]/60 via-40% to-transparent"
        />

        <div className="relative z-10 max-w-lg flex flex-col items-start gap-2 text-white">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-white/15 backdrop-blur-sm border border-white/10 text-white">
            <Sprout className="h-3.5 w-3.5" />
            {t.tagline}
          </span>
          <h1 className="text-2xl md:text-3xl font-bold tracking-tight text-white mt-1">
            {t.home.greeting}, {firstName}
          </h1>
          <p className="text-white/90 text-sm md:text-base max-w-md">{t.home.subtitle}</p>
          <Link
            to="/diagnosis"
            className="mt-3 inline-flex items-center gap-2 bg-[#1B4332] hover:bg-[#143326] text-white px-5 py-2.5 rounded-xl font-medium transition-colors duration-150 shadow-sm border border-[#235841]"
          >
            <span>{t.home.diagnoseTitle}</span>
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </div>

      {/* Quick Action Cards */}
      <section>
        <h2 className="text-base font-bold text-[#143A26] mb-3.5">{t.home.quickActions}</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {quickActions.map(({ to, title, desc, image, cardClass }) => (
            <Link
              key={to}
              to={to}
              className={`group rounded-2xl border p-5 shadow-xs transition-colors duration-150 flex flex-col sm:flex-row md:flex-col xl:flex-row items-start sm:items-center md:items-start xl:items-center justify-between gap-4 overflow-hidden ${cardClass}`}
            >
              <div className="flex flex-col flex-1 min-w-0 h-full justify-between">
                <div>
                  <h3 className="text-base font-bold text-[#143A26]">{title}</h3>
                  <p className="mt-1.5 text-xs sm:text-sm text-gray-700 leading-relaxed">{desc}</p>
                </div>
                <span className="mt-4 inline-flex items-center gap-1.5 self-start rounded-full bg-[#1B4332] px-4 py-2 text-xs font-semibold text-white group-hover:bg-[#143326] transition-colors duration-150">
                  <span>{t.common.open}</span>
                  <ArrowRight className="h-3.5 w-3.5 transition-transform duration-150 group-hover:translate-x-0.5" />
                </span>
              </div>

              <img
                src={image}
                alt={title}
                className="w-24 h-24 sm:w-28 sm:h-28 md:w-24 md:h-24 xl:w-28 xl:h-28 object-contain shrink-0 self-center"
              />
            </Link>
          ))}
        </div>
      </section>

      {/* Minimal Weather Summary Card */}
      <WeatherSummaryCard crop={user?.primaryCrops?.[0] || 'Tomato'} />

      {/* Recent Diagnoses */}
      <section className="rounded-2xl border border-[#E6E2D3] bg-white shadow-xs overflow-hidden">
        <div className="flex items-center justify-between gap-2 px-5 py-4 border-b border-[#E6E2D3]">
          <div className="flex items-center gap-2">
            <Clock className="h-4 w-4 text-[#143A26]" />
            <h2 className="text-base font-bold text-[#143A26]">{t.home.recentActivity}</h2>
          </div>
          <Link
            to="/reports"
            className="inline-flex items-center gap-1 text-xs sm:text-sm font-semibold text-[#1B4332] hover:underline transition-colors duration-150"
          >
            <span>{t.home.viewAllReports}</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>

        <div className="divide-y divide-[#E6E2D3]/80">
          {recentReports.length === 0 ? (
            <div className="px-5 py-8 text-center">
              <p className="text-sm font-medium text-gray-600">{t.home.noRecentReports}</p>
            </div>
          ) : (
            recentReports.map((item) => (
              <div
                key={item.id}
                className="px-5 py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 hover:bg-[#F8F6EE]/70 transition-colors duration-150"
              >
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="inline-flex items-center rounded-full bg-[#E9F2EC] px-2.5 py-0.5 text-xs font-semibold text-[#143A26]">
                      {localizeCropName(item.cropName, language)}
                    </span>
                    <p className="text-sm font-semibold text-gray-900 truncate">
                      {localizeIssueText(item.issue, language)}
                    </p>
                  </div>
                  <p className="text-xs text-gray-500 mt-1">
                    <span className="font-mono">{item.id}</span> • {item.date}
                  </p>
                </div>

                <div className="flex items-center gap-2.5 shrink-0">
                  <ConfidenceIndicator value={item.confidence} compact />
                  <ReportDownload report={item} />
                </div>
              </div>
            ))
          )}
        </div>
      </section>

      {/* Advisory Disclaimer */}
      <section className="flex items-start gap-3 rounded-2xl border border-[#F3DFA6] border-l-4 border-l-[#D97706] bg-[#FEF6E0] p-4 sm:p-5">
        <AlertTriangle className="h-5 w-5 text-[#D97706] shrink-0 mt-0.5" />
        <div>
          <p className="text-sm font-bold text-[#92400E]">{t.home.disclaimerTitle}</p>
          <p className="mt-1 text-xs sm:text-sm text-[#92400E]/90 leading-relaxed">
            {t.home.disclaimerBody}
          </p>
        </div>
      </section>
    </div>
  )
}
