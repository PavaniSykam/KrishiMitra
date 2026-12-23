import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertTriangle,
  ArrowRight,
  Clock,
  FileText,
  MessageSquareText,
  ScanSearch,
} from 'lucide-react'
import { useAuth } from '../contexts/AuthContext'
import { useLanguage } from '../contexts/LanguageContext'
import { fetchReports } from '../services/reportService'
import ConfidenceIndicator from '../components/diagnosis/ConfidenceIndicator'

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
      icon: ScanSearch,
      accent: 'bg-[#DCFCE7] text-[#166534]',
    },
    {
      to: '/chatbot',
      title: t.home.chatbotTitle,
      desc: t.home.chatbotDesc,
      icon: MessageSquareText,
      accent: 'bg-[#FEF3C7] text-[#92400e]',
    },
    {
      to: '/reports',
      title: t.home.reportsTitle,
      desc: t.home.reportsDesc,
      icon: FileText,
      accent: 'bg-[#DCFCE7] text-[#166534]',
    },
  ]

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-[#E5E7EB] bg-white p-6 sm:p-7">
        <h1 className="text-2xl sm:text-3xl font-bold text-gray-900">
          {t.home.greeting}, <span className="text-[#166534]">{firstName}</span>
        </h1>
        <p className="mt-1.5 text-sm sm:text-base text-gray-600">{t.home.subtitle}</p>
      </section>

      <section>
        <h2 className="text-base font-bold text-gray-900 mb-3">{t.home.quickActions}</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {quickActions.map(({ to, title, desc, icon: Icon, accent }) => (
            <Link
              key={to}
              to={to}
              className="group rounded-2xl border border-[#E5E7EB] bg-white p-5 hover:border-[#166534]/50 transition-colors flex flex-col"
            >
              <span className={`inline-flex h-11 w-11 items-center justify-center rounded-xl ${accent} mb-4`}>
                <Icon className="h-5 w-5" />
              </span>
              <h3 className="text-base font-bold text-gray-900 group-hover:text-[#166534] transition-colors">
                {title}
              </h3>
              <p className="mt-1.5 text-sm text-gray-600 leading-relaxed flex-1">{desc}</p>
              <span className="mt-4 inline-flex items-center gap-1 text-sm font-semibold text-[#166534]">
                Open
                <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
              </span>
            </Link>
          ))}
        </div>
      </section>

      <section className="rounded-2xl border border-[#E5E7EB] bg-white overflow-hidden">
        <div className="flex items-center justify-between gap-2 px-5 py-4 border-b border-[#E5E7EB]">
          <div className="flex items-center gap-2">
            <Clock className="h-4 w-4 text-[#166534]" />
            <h2 className="text-base font-bold text-gray-900">{t.home.recentActivity}</h2>
          </div>
          <Link to="/reports" className="text-xs sm:text-sm font-semibold text-[#166534] hover:underline">
            {t.home.viewAllReports}
          </Link>
        </div>

        <div className="divide-y divide-[#E5E7EB]">
          {recentReports.length === 0 ? (
            <p className="px-5 py-6 text-sm text-gray-500">No recent reports yet.</p>
          ) : (
            recentReports.map((item) => (
              <div
                key={item.id}
                className="px-5 py-3.5 flex flex-wrap items-center justify-between gap-3 hover:bg-[#F8FAF7] transition-colors"
              >
                <div className="min-w-0">
                  <p className="text-sm font-semibold text-gray-900 truncate">
                    {item.cropName} — {item.issue}
                  </p>
                  <p className="text-xs text-gray-500 mt-0.5">
                    {item.id} • {item.date}
                  </p>
                </div>
                <ConfidenceIndicator value={item.confidence} compact />
              </div>
            ))
          )}
        </div>
      </section>

      <section className="flex items-start gap-3 rounded-2xl border border-[#D97706]/35 bg-[#FFFBEB] p-4 sm:p-5">
        <AlertTriangle className="h-5 w-5 text-[#D97706] shrink-0 mt-0.5" />
        <div>
          <p className="text-sm font-bold text-[#92400e]">{t.home.disclaimerTitle}</p>
          <p className="mt-1 text-xs sm:text-sm text-[#92400e]/90 leading-relaxed">
            {t.home.disclaimerBody}
          </p>
        </div>
      </section>
    </div>
  )
}
