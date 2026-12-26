import { Link } from 'react-router-dom'
import {
  ArrowRight,
  Camera,
  CheckCircle2,
  CloudSun,
  FileDown,
  GitCompare,
  Landmark,
  Leaf,
  Mic,
  ScanSearch,
  ShieldCheck,
  Sparkles,
  Sprout,
  UploadCloud,
} from 'lucide-react'
import logoImg from '../assets/logo.png'
import { useLanguage } from '../contexts/LanguageContext'
import LanguageSelector from '../components/common/LanguageSelector'

const LANDING_COPY = {
  en: {
    navFeatures: 'Features',
    navHow: 'How It Works',
    navWeather: 'Weather',
    navSchemes: 'Schemes',
    login: 'Login',
    getStarted: 'Get Started',
    heroBadge: 'AI-Powered Farming Assistant • EN & తెలుగు',
    heroTitle: 'Protect Every Crop, From Leaf to Harvest.',
    heroSubtitle:
      'Get instant leaf disease detection, Telugu & English voice advisory, stage-aware weather crop alerts, and government scheme guidance in one simple app.',
    primaryCta: 'Diagnose a Crop',
    secondaryCta: 'Try Voice Chat',
    mockupLabel: 'Live AI Diagnosis Preview',
    mockupCrop: 'Tomato',
    mockupDisease: 'Early Blight',
    mockupMatch: 'Primary match',
    mockupQuality: 'Image Quality: Acceptable',
    mockupTip: 'Remove affected lower leaves & avoid evening overhead watering.',
    mockupWeather: 'Vijayawada • 31°C • High Humidity',
    mockupVoice: 'Telugu & English',
    highlights: [
      { title: '8+ Smart Modules', sub: 'Diagnosis to Schemes' },
      { title: 'EN & తెలుగు', sub: 'Text + Voice Support' },
      { title: 'ICAR-Grounded RAG', sub: 'Preventive IPM Advice' },
      { title: 'PDF Reports', sub: 'Shareable Crop Health Records' },
    ],
    featuresTag: 'Core Features',
    featuresTitle: 'Everything a Farmer Needs in One Place',
    featuresSubtitle:
      'Built for speed, clarity, and real-world decisions on mobile and desktop.',
    features: [
      {
        title: 'Leaf Disease Detection',
        desc: 'Vision AI analyzes leaf photos with automatic image quality screening and primary disease matching.',
        icon: ScanSearch,
        badge: 'bg-[#E9F2EC] text-[#1B4332]',
      },
      {
        title: 'Voice & Chat Assistant',
        desc: 'Ask farming questions by voice or text in Telugu or English and listen to spoken replies.',
        icon: Mic,
        badge: 'bg-[#FEF6E0] text-[#B45309]',
      },
      {
        title: 'Weather-Based Crop Alerts',
        desc: 'Live Andhra Pradesh weather forecasts with crop-stage risk warnings for blight, rain, heat, and wind.',
        icon: CloudSun,
        badge: 'bg-[#EFF6FF] text-[#1D4ED8]',
      },
      {
        title: 'Crop Health History Comparison',
        desc: 'Compare two saved diagnosis scans side-by-side to track symptoms and condition changes over time.',
        icon: GitCompare,
        badge: 'bg-[#E9F2EC] text-[#2D6A4F]',
      },
      {
        title: 'Government Scheme Guidance',
        desc: 'Filter PM-KISAN, PMFBY, Annadata Sukhibhava, KCC, and solar pump schemes with eligibility checklists.',
        icon: Landmark,
        badge: 'bg-[#FEF6E0] text-[#92400E]',
      },
      {
        title: 'Downloadable PDF Reports',
        desc: 'Generate bilingual, print-ready crop advisory PDFs to save or share with local agricultural officers.',
        icon: FileDown,
        badge: 'bg-[#E6F4F1] text-[#0F766E]',
      },
    ],
    howTag: 'How It Works',
    howTitle: 'Three Simple Steps to Healthier Crops',
    steps: [
      {
        num: '1',
        title: 'Snap a Leaf Photo',
        desc: 'Upload from phone or camera — our quality check ensures a clear shot.',
        icon: UploadCloud,
      },
      {
        num: '2',
        title: 'Get Instant AI Diagnosis',
        desc: 'Receive the primary disease match, preventive IPM steps, and live weather risk.',
        icon: Sparkles,
      },
      {
        num: '3',
        title: 'Act & Track Progress',
        desc: 'Download a PDF report, compare past scans, or ask follow-ups in Telugu voice.',
        icon: ShieldCheck,
      },
    ],
    ctaTitle: 'Ready to give your crops smarter care?',
    ctaSubtitle:
      'Start diagnosing leaves, checking weather alerts, and exploring farmer schemes in seconds.',
    ctaBtn: 'Launch KrishiMitra',
    disclaimer:
      'Preliminary AI guidance only — always confirm severe outbreaks with a local agricultural officer or KVK expert.',
  },
  te: {
    navFeatures: 'ఫీచర్లు',
    navHow: 'ఎలా పనిచేస్తుంది',
    navWeather: 'వాతావరణం',
    navSchemes: 'పథకాలు',
    login: 'లాగిన్',
    getStarted: 'ప్రారంభించండి',
    heroBadge: 'AI వ్యవసాయ సహాయకుడు • EN & తెలుగు',
    heroTitle: 'ప్రతి పంటను రక్షించండి — ఆకు నుండి కోత వరకు.',
    heroSubtitle:
      'తక్షణ ఆకు తెగులు నిర్ధారణ, తెలుగు & ఇంగ్లీష్ వాయిస్ సలహాలు, పంట దశల వారీ వాతావరణ హెచ్చరికలు మరియు ప్రభుత్వ పథకాల మార్గదర్శకత్వం ఒకే యాప్‌లో.',
    primaryCta: 'పంటను నిర్ధారించండి',
    secondaryCta: 'వాయిస్ చాట్ చూడండి',
    mockupLabel: 'ప్రత్యక్ష AI నిర్ధారణ ఉదాహరణ',
    mockupCrop: 'టమాటా',
    mockupDisease: 'ఎర్లీ బ్లైట్',
    mockupMatch: 'ప్రధాన సంభావ్యత',
    mockupQuality: 'చిత్ర నాణ్యత: ఆమోదయోగ్యం',
    mockupTip: 'ప్రభావిత కింది ఆకులను తొలగించి, సాయంత్రం పైనుండి నీరు పోయడం నివారించండి.',
    mockupWeather: 'విజయవాడ • 31°C • అధిక తేమ',
    mockupVoice: 'తెలుగు & ఇంగ్లీష్',
    highlights: [
      { title: '8+ స్మార్ట్ మాడ్యూల్స్', sub: 'నిర్ధారణ నుండి పథకాల వరకు' },
      { title: 'EN & తెలుగు', sub: 'టెక్స్ట్ + వాయిస్ మద్దతు' },
      { title: 'ICAR-ఆధారిత RAG', sub: 'నివారణ IPM సూచనలు' },
      { title: 'PDF నివేదికలు', sub: 'పంచుకోగల పంట రికార్డులు' },
    ],
    featuresTag: 'ప్రధాన ఫీచర్లు',
    featuresTitle: 'ప్రతి రైతుకు అవసరమైనవన్నీ ఒకే చోట',
    featuresSubtitle:
      'మొబైల్ మరియు డెస్క్‌టాప్‌లో వేగవంతమైన, స్పష్టమైన వ్యవసాయ నిర్ణయాల కోసం.',
    features: [
      {
        title: 'ఆకు తెగులు నిర్ధారణ',
        desc: 'విజన్ AI చిత్ర నాణ్యతను పరిశీలించి ప్రధాన తెగులు అంచనాను తక్షణమే ఇస్తుంది.',
        icon: ScanSearch,
        badge: 'bg-[#E9F2EC] text-[#1B4332]',
      },
      {
        title: 'వాయిస్ & చాట్ సహాయకుడు',
        desc: 'తెలుగు లేదా ఇంగ్లీష్‌లో మాట్లాడి లేదా టైప్ చేసి ప్రశ్నలు అడిగి సమాధానాలు వినండి.',
        icon: Mic,
        badge: 'bg-[#FEF6E0] text-[#B45309]',
      },
      {
        title: 'వాతావరణ ఆధారిత హెచ్చరికలు',
        desc: 'పంట దశకు అనుగుణంగా వర్షం, తేమ, వేడి మరియు గాలి ప్రమాద సూచనలు పొందండి.',
        icon: CloudSun,
        badge: 'bg-[#EFF6FF] text-[#1D4ED8]',
      },
      {
        title: 'పంట ఆరోగ్య చరిత్ర పోలిక',
        desc: 'రెండు పాత స్కాన్‌లను పక్కపక్కనే పోల్చి లక్షణాలు మరియు మార్పులను గమనించండి.',
        icon: GitCompare,
        badge: 'bg-[#E9F2EC] text-[#2D6A4F]',
      },
      {
        title: 'ప్రభుత్వ పథకాల మార్గదర్శకత్వం',
        desc: 'PM-KISAN, PMFBY, అన్నదాత సుఖీభవ, KCC మరియు సౌర పంపుల పథకాల అర్హతలు తెలుసుకోండి.',
        icon: Landmark,
        badge: 'bg-[#FEF6E0] text-[#92400E]',
      },
      {
        title: 'PDF నివేదికల డౌన్‌లోడ్',
        desc: 'వ్యవసాయ అధికారులతో పంచుకోవడానికి స్పష్టమైన ద్విభాషా PDF నివేదికలను రూపొందించండి.',
        icon: FileDown,
        badge: 'bg-[#E6F4F1] text-[#0F766E]',
      },
    ],
    howTag: 'ఎలా పనిచేస్తుంది',
    howTitle: 'ఆరోగ్యకరమైన పంటల కోసం 3 సులభమైన దశలు',
    steps: [
      {
        num: '1',
        title: 'ఆకు ఫోటో తీయండి',
        desc: 'ఫోన్ లేదా కెమెరా నుండి అప్‌లోడ్ చేయండి — చిత్ర నాణ్యతను వెంటనే తనిఖీ చేస్తాము.',
        icon: UploadCloud,
      },
      {
        num: '2',
        title: 'తక్షణ AI నిర్ధారణ పొందండి',
        desc: 'ప్రధాన తెగులు అంచనా, నివారణ IPM చర్యలు మరియు వాతావరణ హెచ్చరికలు చూడండి.',
        icon: Sparkles,
      },
      {
        num: '3',
        title: 'చర్యలు తీసుకొని పురోగతి చూడండి',
        desc: 'PDF నివేదిక సేవ్ చేయండి, స్కాన్‌లను పోల్చండి లేదా తెలుగులో వాయిస్ ప్రశ్న అడగండి.',
        icon: ShieldCheck,
      },
    ],
    ctaTitle: 'మీ పంటలకు స్మార్ట్ సంరక్షణ అందించడానికి సిద్ధమా?',
    ctaSubtitle:
      'సెకన్లలో ఆకులను నిర్ధారించండి, వాతావరణ హెచ్చరికలు చూడండి మరియు రైతు పథకాలను తెలుసుకోండి.',
    ctaBtn: 'కృషిమిత్ర ప్రారంభించండి',
    disclaimer:
      'ప్రాథమిక AI మార్గదర్శకత్వం మాత్రమే — తీవ్రమైన తెగుళ్లకు స్థానిక వ్యవసాయ అధికారి లేదా KVK నిపుణుడిని సంప్రదించండి.',
  },
}

export default function Landing() {
  const { language, t } = useLanguage()
  const copy = LANDING_COPY[language] || LANDING_COPY.en

  const scrollToSection = (id) => {
    document.getElementById(id)?.scrollIntoView({ behavior: 'smooth' })
  }

  return (
    <div className="min-h-screen flex flex-col bg-[#FAFAF5] text-[#1C241E]">
      {/* 1. Sticky Glassmorphic Navbar */}
      <header className="sticky top-0 z-40 h-16 bg-[#FAFAF5]/85 backdrop-blur-md border-b border-[#E6E2D3]/80">
        <div className="max-w-6xl mx-auto h-full px-4 sm:px-6 flex items-center justify-between gap-3">
          <Link to="/" className="flex items-center gap-2 shrink-0">
            <img
              src={logoImg}
              alt={t.brand}
              className="w-8 h-8 object-contain rounded-lg shrink-0"
            />
            <span className="text-base sm:text-lg font-bold tracking-tight text-[#1B4332] whitespace-nowrap">
              {t.brand}
            </span>
            <Leaf className="hidden sm:block h-4 w-4 text-[#2D6A4F]" />
          </Link>

          <nav className="hidden md:flex items-center gap-6 text-sm font-medium text-gray-700">
            <button
              type="button"
              onClick={() => scrollToSection('features')}
              className="hover:text-[#1B4332] transition-colors cursor-pointer"
            >
              {copy.navFeatures}
            </button>
            <button
              type="button"
              onClick={() => scrollToSection('how-it-works')}
              className="hover:text-[#1B4332] transition-colors cursor-pointer"
            >
              {copy.navHow}
            </button>
            <Link to="/weather" className="hover:text-[#1B4332] transition-colors">
              {copy.navWeather}
            </Link>
            <Link to="/schemes" className="hover:text-[#1B4332] transition-colors">
              {copy.navSchemes}
            </Link>
          </nav>

          <div className="flex items-center gap-2 shrink-0">
            <LanguageSelector compact />
            <Link
              to="/login"
              className="hidden sm:inline-flex h-9 items-center justify-center rounded-xl border border-[#E6E2D3] bg-white px-3.5 text-sm font-medium text-[#1B4332] hover:bg-[#F3F6EE] transition-colors whitespace-nowrap"
            >
              {copy.login}
            </Link>
            <Link
              to="/login?mode=register"
              className="inline-flex h-9 items-center justify-center gap-1 rounded-xl bg-[#1B4332] px-3 sm:px-4 text-xs sm:text-sm font-semibold text-white hover:bg-[#143326] transition-colors whitespace-nowrap"
            >
              <span>{copy.getStarted}</span>
              <ArrowRight className="h-3.5 w-3.5 hidden sm:inline" />
            </Link>
          </div>
        </div>
      </header>

      {/* 2. High-Impact 2-Column Hero Section */}
      <section className="relative overflow-hidden bg-gradient-to-b from-[#F3F6EE] via-[#FAFAF5] to-[#FAFAF5] border-b border-[#E6E2D3]/70">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -top-24 -right-24 h-72 w-72 rounded-full bg-[#D8F3DC]/45 blur-3xl"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute bottom-0 -left-24 h-64 w-64 rounded-full bg-[#FEF6E0]/70 blur-3xl"
        />

        <div className="relative max-w-6xl mx-auto px-4 sm:px-6 py-14 sm:py-20 grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-12 items-center">
          {/* Left Column */}
          <div className="lg:col-span-6 space-y-5">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-[#1B4332]/15 bg-white px-3.5 py-1.5 text-xs font-semibold text-[#1B4332] shadow-xs">
              <Sprout className="h-3.5 w-3.5 text-[#2D6A4F]" />
              {copy.heroBadge}
            </span>

            <h1 className="text-3xl sm:text-4xl lg:text-5xl font-bold tracking-tight text-[#143A26] leading-[1.15]">
              {copy.heroTitle}
            </h1>

            <p className="text-sm sm:text-base text-gray-600 leading-relaxed max-w-xl">
              {copy.heroSubtitle}
            </p>

            <div className="flex flex-wrap items-center gap-3 pt-1">
              <Link
                to="/login?mode=register"
                className="inline-flex h-12 items-center justify-center gap-2 rounded-xl bg-[#1B4332] hover:bg-[#143326] px-6 text-sm font-semibold text-white transition-colors shadow-sm"
              >
                <span>{copy.primaryCta}</span>
                <ArrowRight className="h-4 w-4" />
              </Link>

              <Link
                to="/login"
                className="inline-flex h-12 items-center justify-center gap-2 rounded-xl border border-[#1B4332]/25 bg-white hover:bg-[#F3F6EE] px-6 text-sm font-semibold text-[#1B4332] transition-colors"
              >
                <Mic className="h-4 w-4 text-[#2D6A4F]" />
                <span>{copy.secondaryCta}</span>
              </Link>
            </div>
          </div>

          {/* Right Column: Pure Tailwind Floating Product Preview Mockup */}
          <div className="lg:col-span-6 flex justify-center lg:justify-end">
            <div className="relative w-full max-w-md pt-6 pb-8 px-2 sm:px-4">
              {/* Floating mini Weather Alert pill */}
              <div className="relative sm:absolute sm:-top-1 sm:-right-2 z-20 mb-3 sm:mb-0 inline-flex items-center gap-2 rounded-full border border-[#F3DFA6] bg-[#FEF6E0] px-3.5 py-1.5 text-xs font-semibold text-[#92400E] shadow-sm">
                <CloudSun className="h-4 w-4 text-[#D97706] shrink-0" />
                <span>{copy.mockupWeather}</span>
              </div>

              {/* Main Diagnosis Preview Card */}
              <div className="rounded-2xl border border-[#E6E2D3] bg-white p-5 shadow-md space-y-4">
                <div className="flex items-center justify-between gap-2 border-b border-[#E6E2D3] pb-3">
                  <div className="flex items-center gap-2">
                    <span className="inline-flex h-9 w-9 items-center justify-center rounded-xl bg-[#E9F2EC] text-[#1B4332]">
                      <Leaf className="h-5 w-5" />
                    </span>
                    <div>
                      <p className="text-[11px] font-semibold uppercase tracking-wide text-[#2D6A4F]">
                        {copy.mockupLabel}
                      </p>
                      <p className="text-sm font-bold text-[#143A26]">
                        {copy.mockupCrop} • {copy.mockupDisease}
                      </p>
                    </div>
                  </div>
                  <span className="inline-flex items-center rounded-full bg-[#1B4332] px-2.5 py-0.5 text-[11px] font-semibold text-white shrink-0">
                    {copy.mockupMatch}
                  </span>
                </div>

                {/* Image Quality Pill */}
                <div className="inline-flex items-center gap-2 rounded-xl border border-[#D1FADF] bg-[#ECFDF3] px-3 py-2 text-xs font-semibold text-[#143A26] w-full">
                  <Camera className="h-3.5 w-3.5 text-[#1B4332] shrink-0" />
                  <span>{copy.mockupQuality}</span>
                </div>

                {/* Preventive Advisory Row */}
                <div className="rounded-xl border border-[#E6E2D3] bg-[#FAFAF5] p-3.5 flex items-start gap-2.5">
                  <CheckCircle2 className="h-4 w-4 text-[#2D6A4F] shrink-0 mt-0.5" />
                  <p className="text-xs text-gray-700 leading-relaxed">{copy.mockupTip}</p>
                </div>

                {/* Subtle Action Row */}
                <div className="flex items-center justify-between gap-2 pt-1">
                  <span className="inline-flex items-center gap-1.5 text-[11px] font-medium text-gray-500">
                    <FileDown className="h-3.5 w-3.5 text-[#1B4332]" />
                    PDF Report Ready
                  </span>
                  <span className="inline-flex items-center rounded-lg bg-[#E9F2EC] px-2.5 py-1 text-[11px] font-semibold text-[#143A26]">
                    ICAR-Grounded
                  </span>
                </div>
              </div>

              {/* Floating mini Voice badge */}
              <div className="relative sm:absolute sm:bottom-1 sm:-left-2 z-20 mt-3 sm:mt-0 inline-flex items-center gap-2 rounded-full border border-[#E6E2D3] bg-white px-3.5 py-2 text-xs font-semibold text-[#143A26] shadow-sm">
                <span className="inline-flex h-6 w-6 items-center justify-center rounded-full bg-[#1B4332] text-white">
                  <Mic className="h-3.5 w-3.5" />
                </span>
                <span>{copy.mockupVoice}</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 3. Key Trust / Highlights Strip */}
      <section className="bg-white border-b border-[#E6E2D3]">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 py-7 grid grid-cols-2 lg:grid-cols-4 gap-6 lg:gap-0 lg:divide-x lg:divide-[#E6E2D3]">
          {copy.highlights.map((item, idx) => (
            <div key={idx} className="lg:px-6 first:lg:pl-0 last:lg:pr-0 text-center lg:text-left">
              <p className="text-base sm:text-lg font-bold text-[#1B4332]">{item.title}</p>
              <p className="text-xs sm:text-sm text-gray-600 mt-0.5">{item.sub}</p>
            </div>
          ))}
        </div>
      </section>

      {/* 4. Core Features Bento Grid (2x3) */}
      <section id="features" className="max-w-6xl w-full mx-auto px-4 sm:px-6 py-16 sm:py-20">
        <div className="text-center max-w-2xl mx-auto mb-12">
          <span className="inline-flex items-center gap-1 rounded-full bg-[#E9F2EC] px-3 py-1 text-xs font-semibold text-[#1B4332] mb-3">
            {copy.featuresTag}
          </span>
          <h2 className="text-2xl sm:text-3xl font-bold text-[#143A26]">{copy.featuresTitle}</h2>
          <p className="mt-2.5 text-sm sm:text-base text-gray-600">{copy.featuresSubtitle}</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {copy.features.map(({ title, desc, icon: Icon, badge }) => (
            <div
              key={title}
              className="group rounded-2xl border border-[#E6E2D3] bg-white p-6 shadow-xs hover:shadow-md hover:border-[#B7C9BE] hover:-translate-y-1 transition-all duration-200 flex flex-col gap-3.5"
            >
              <span
                className={`inline-flex h-12 w-12 items-center justify-center rounded-xl ${badge}`}
              >
                <Icon className="h-6 w-6" />
              </span>
              <h3 className="text-base font-bold text-[#143A26]">{title}</h3>
              <p className="text-sm text-gray-600 leading-relaxed">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* 5. Simple 3-Step How It Works */}
      <section
        id="how-it-works"
        className="bg-[#F3F6EE] border-y border-[#E6E2D3] py-16 sm:py-20"
      >
        <div className="max-w-6xl mx-auto px-4 sm:px-6">
          <div className="text-center max-w-xl mx-auto mb-12">
            <span className="inline-flex items-center gap-1 rounded-full bg-white border border-[#E6E2D3] px-3 py-1 text-xs font-semibold text-[#1B4332] mb-3">
              {copy.howTag}
            </span>
            <h2 className="text-2xl sm:text-3xl font-bold text-[#143A26]">{copy.howTitle}</h2>
          </div>

          <div className="relative grid grid-cols-1 md:grid-cols-3 gap-6">
            {/* Connecting Line (Desktop) */}
            <div
              aria-hidden="true"
              className="hidden md:block absolute top-7 left-[16%] right-[16%] h-0.5 bg-[#1B4332]/20"
            />

            {copy.steps.map(({ num, title, desc, icon: Icon }) => (
              <div
                key={num}
                className="relative flex flex-col items-center text-center rounded-2xl border border-[#E6E2D3] bg-white p-6 shadow-xs"
              >
                <span className="relative z-10 inline-flex h-14 w-14 items-center justify-center rounded-full bg-[#1B4332] text-white text-lg font-bold shadow-sm mb-4">
                  {num}
                </span>
                <div className="inline-flex items-center gap-1.5 text-sm font-bold text-[#143A26]">
                  <Icon className="h-4 w-4 text-[#2D6A4F]" />
                  <h3>{title}</h3>
                </div>
                <p className="mt-2 text-sm text-gray-600 leading-relaxed">{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 6. Bottom Call-to-Action Banner */}
      <section className="max-w-6xl w-full mx-auto px-4 sm:px-6 py-16">
        <div className="relative overflow-hidden rounded-3xl bg-[#1B4332] px-6 py-12 sm:px-12 sm:py-14 text-center text-white shadow-md">
          <div
            aria-hidden="true"
            className="pointer-events-none absolute -top-14 -right-14 h-48 w-48 rounded-full bg-[#2D6A4F]/50"
          />
          <div
            aria-hidden="true"
            className="pointer-events-none absolute -bottom-16 -left-16 h-48 w-48 rounded-full bg-[#FEF6E0]/10"
          />

          <div className="relative z-10 max-w-2xl mx-auto space-y-4">
            <h2 className="text-2xl sm:text-3xl font-bold tracking-tight">{copy.ctaTitle}</h2>
            <p className="text-sm sm:text-base text-[#E9F2EC]">{copy.ctaSubtitle}</p>
            <div className="pt-2">
              <Link
                to="/login?mode=register"
                className="inline-flex h-12 items-center justify-center gap-2 rounded-xl bg-[#FAFAF5] hover:bg-white px-7 text-sm font-bold text-[#1B4332] transition-colors shadow-sm"
              >
                <span>{copy.ctaBtn}</span>
                <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Minimal Footer */}
      <footer className="mt-auto bg-[#143A26] text-white">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 py-7 flex flex-col md:flex-row items-center justify-between gap-4 text-center md:text-left">
          <div className="flex items-center gap-2.5">
            <img
              src={logoImg}
              alt={t.brand}
              className="w-8 h-8 object-contain rounded-lg shrink-0"
            />
            <span className="text-base font-bold tracking-tight">{t.brand}</span>
          </div>

          <div className="flex flex-wrap items-center justify-center gap-5 text-xs text-white/80">
            <button
              type="button"
              onClick={() => scrollToSection('features')}
              className="hover:text-white cursor-pointer"
            >
              {copy.navFeatures}
            </button>
            <Link to="/weather" className="hover:text-white">
              {copy.navWeather}
            </Link>
            <Link to="/schemes" className="hover:text-white">
              {copy.navSchemes}
            </Link>
            <Link to="/login" className="hover:text-white">
              {copy.login}
            </Link>
          </div>

          <p className="text-[11px] text-white/70 max-w-sm">{copy.disclaimer}</p>
        </div>
      </footer>
    </div>
  )
}
