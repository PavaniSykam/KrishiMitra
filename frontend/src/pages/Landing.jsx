import { Link } from 'react-router-dom'
import { ArrowRight, Sprout } from 'lucide-react'
import logoImg from '../assets/logo.png'
import heroFarmerImg from '../assets/hero-farmer.jpg'
import cardDiagnoseImg from '../assets/card-diagnose.png'
import cardChatbotImg from '../assets/card-chatbot.png'
import cardReportsImg from '../assets/card-reports.png'
import { useLanguage } from '../contexts/LanguageContext'
import LanguageSelector from '../components/common/LanguageSelector'

export default function Landing() {
  const { t } = useLanguage()

  const features = [
    {
      title: t.landing.feature1Title,
      desc: t.landing.feature1Desc,
      image: cardDiagnoseImg,
      cardClass: 'bg-[#ECFDF3] border-[#D1FADF]',
    },
    {
      title: t.landing.feature2Title,
      desc: t.landing.feature2Desc,
      image: cardChatbotImg,
      cardClass: 'bg-[#EFF6FF] border-[#DBEAFE]',
    },
    {
      title: t.landing.feature3Title,
      desc: t.landing.feature3Desc,
      image: cardReportsImg,
      cardClass: 'bg-[#FEF9EC] border-[#FDE68A]',
    },
  ]

  const steps = [
    { number: '1', title: t.landing.step1Title, desc: t.landing.step1Desc },
    { number: '2', title: t.landing.step2Title, desc: t.landing.step2Desc },
    { number: '3', title: t.landing.step3Title, desc: t.landing.step3Desc },
  ]

  const scrollToFeatures = () => {
    document.getElementById('features')?.scrollIntoView({ behavior: 'smooth' })
  }

  return (
    <div className="min-h-screen flex flex-col bg-[#F8F6EE] text-[#1C241E]">
      {/* Top Navbar */}
      <header className="sticky top-0 z-30 h-16 bg-white/95 backdrop-blur-sm border-b border-[#E6E2D3]">
        <div className="max-w-6xl mx-auto h-full px-3 sm:px-6 flex items-center justify-between gap-2 sm:gap-4">
          <Link to="/" className="flex items-center gap-2 shrink-0">
            <img
              src={logoImg}
              alt={t.brand}
              className="w-8 h-8 object-contain rounded-lg shrink-0"
            />
            <span className="text-sm sm:text-lg font-bold tracking-tight text-[#143A26] whitespace-nowrap">
              {t.brand}
            </span>
          </Link>

          <div className="flex items-center gap-1.5 sm:gap-3 shrink-0">
            <LanguageSelector compact />
            <Link
              to="/login"
              className="hidden sm:inline-flex h-9 items-center justify-center rounded-xl border border-[#E6E2D3] bg-white px-3.5 text-sm font-medium text-[#143A26] hover:bg-[#F8F6EE] transition-colors duration-150 whitespace-nowrap"
            >
              {t.landing.signIn}
            </Link>
            <Link
              to="/login?mode=register"
              className="inline-flex h-9 items-center justify-center rounded-xl bg-[#1B4332] px-3 sm:px-4 text-xs sm:text-sm font-semibold text-white hover:bg-[#143326] transition-colors duration-150 whitespace-nowrap"
            >
              {t.landing.getStarted}
            </Link>
          </div>
        </div>
      </header>

      {/* Full-Bleed Hero Section */}
      <section
        className="relative overflow-hidden bg-cover bg-right md:bg-center min-h-[460px] sm:min-h-[520px] flex items-center"
        style={{ backgroundImage: `url(${heroFarmerImg})` }}
      >
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 bg-gradient-to-r from-[#143A26]/90 via-[#143A26]/65 to-transparent"
        />

        <div className="relative z-10 max-w-6xl w-full mx-auto px-4 sm:px-6 py-16">
          <div className="max-w-xl flex flex-col items-start gap-3 text-white">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-white/15 backdrop-blur-sm border border-white/20 px-3.5 py-1 text-xs font-semibold text-white">
              <Sprout className="h-3.5 w-3.5" />
              {t.tagline}
            </span>

            <h1 className="text-3xl sm:text-4xl lg:text-5xl font-bold tracking-tight leading-tight">
              {t.landing.heroTitle}
            </h1>

            <p className="text-sm sm:text-base text-white/90 leading-relaxed max-w-lg">
              {t.landing.heroSubtitle}
            </p>

            <div className="mt-3 flex flex-wrap items-center gap-3">
              <Link
                to="/login?mode=register"
                className="inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-[#1B4332] hover:bg-[#143326] border border-[#235841] px-5 text-sm font-semibold text-white transition-colors duration-150 shadow-sm"
              >
                <span>{t.landing.getStarted}</span>
                <ArrowRight className="h-4 w-4" />
              </Link>
              <button
                type="button"
                onClick={scrollToFeatures}
                className="inline-flex h-11 items-center justify-center rounded-xl bg-white/15 hover:bg-white/25 backdrop-blur-sm border border-white/25 px-5 text-sm font-semibold text-white transition-colors duration-150 cursor-pointer"
              >
                {t.landing.exploreFeatures}
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section id="features" className="max-w-6xl w-full mx-auto px-4 sm:px-6 py-14 sm:py-16">
        <div className="text-center max-w-xl mx-auto mb-10">
          <h2 className="text-2xl sm:text-3xl font-bold text-[#143A26]">
            {t.landing.featuresTitle}
          </h2>
          <p className="mt-2 text-sm sm:text-base text-gray-600">{t.landing.featuresSubtitle}</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          {features.map(({ title, desc, image, cardClass }) => (
            <div
              key={title}
              className={`rounded-2xl border p-6 shadow-xs flex flex-col items-center text-center ${cardClass}`}
            >
              <img
                src={image}
                alt={title}
                className="w-28 h-28 object-contain mb-4"
              />
              <h3 className="text-lg font-bold text-[#143A26]">{title}</h3>
              <p className="mt-2 text-sm text-gray-700 leading-relaxed">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* How It Works */}
      <section className="bg-[#F8F6EE] border-t border-[#E6E2D3] py-12 sm:py-14">
        <div className="max-w-6xl mx-auto px-4 sm:px-6">
          <h2 className="text-xl sm:text-2xl font-bold text-[#143A26] text-center mb-8">
            {t.landing.howTitle}
          </h2>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            {steps.map(({ number, title, desc }) => (
              <div
                key={number}
                className="rounded-2xl border border-[#E6E2D3] bg-white p-5 shadow-xs flex items-start gap-4"
              >
                <span className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-[#143A26] text-white text-sm font-bold">
                  {number}
                </span>
                <div>
                  <h3 className="text-base font-bold text-[#143A26]">{title}</h3>
                  <p className="mt-1 text-sm text-gray-600 leading-relaxed">{desc}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="mt-auto bg-[#143A26] text-white">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 py-6 flex flex-col sm:flex-row items-center justify-between gap-4 text-center sm:text-left">
          <div className="flex items-center gap-2.5">
            <img
              src={logoImg}
              alt={t.brand}
              className="w-8 h-8 object-contain rounded-lg shrink-0"
            />
            <span className="text-base font-bold tracking-tight">{t.brand}</span>
          </div>
          <p className="text-xs text-white/80 max-w-md">{t.footer.advisory}</p>
        </div>
      </footer>
    </div>
  )
}
