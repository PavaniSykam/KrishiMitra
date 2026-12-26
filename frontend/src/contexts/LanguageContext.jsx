import { createContext, useContext, useMemo, useState } from 'react'

const LANG_STORAGE_KEY = 'krishimitra_lang'

const TRANSLATIONS = {
  en: {
    brand: 'KrishiMitra',
    tagline: 'AI Agricultural Assistant',
    common: {
      open: 'Open',
      back: 'Back',
      close: 'Close',
      save: 'Save',
      cancel: 'Cancel',
      loading: 'Loading...',
      thinking: 'Thinking...',
      generatingPdf: 'Generating PDF...',
    },
    nav: {
      home: 'Home',
      diagnosis: 'Diagnose Crop',
      chatbot: 'AI Chatbot',
      reports: 'Reports',
      weather: 'Weather Alerts',
      schemes: 'Gov Schemes',
      profile: 'Profile',
      logout: 'Log Out',
    },
    home: {
      greeting: 'Namaste',
      subtitle: 'How can we help your farm today?',
      quickActions: 'Quick Actions',
      diagnoseTitle: 'Diagnose Crop',
      diagnoseDesc: 'Upload a leaf photo and get instant preliminary AI crop guidance.',
      chatbotTitle: 'Ask AI Chatbot',
      chatbotDesc: 'Speak or type farming questions in English or Telugu anytime.',
      reportsTitle: 'Crop Health Reports',
      reportsDesc: 'Review past analyses, filter by crop, and download reports.',
      recentActivity: 'Recent Activity',
      viewAllReports: 'View all reports',
      noRecentReports: 'No recent reports yet.',
      disclaimerTitle: 'Advisory Notice',
      disclaimerBody:
        'AI-generated results are for guidance only and are not guaranteed diagnoses. Always consult a local agricultural officer or KVK expert before applying treatments.',
    },
    diagnosis: {
      title: 'Crop Diagnosis',
      subtitle: 'Upload a clear photo of the affected leaf or plant and describe symptoms.',
      uploadLabel: 'Crop Leaf Photo',
      cropLabel: 'Select Crop',
      symptomsLabel: 'Describe Symptoms (Optional)',
      symptomsPlaceholder: 'e.g., yellow spots on lower leaves, curling edges, dry tips...',
      analyzeBtn: 'Analyze Crop',
      analyzing: 'Analyzing image...',
      analyzingDesc: 'Checking leaf patterns and preparing preliminary guidance...',
      emptyTitle: 'Ready for Analysis',
      emptyDesc: 'Upload a crop photo on the left and click "Analyze Crop" to view preliminary guidance here.',
      downloadPdf: 'Download PDF Report',
      likelyCondition: 'Likely Condition',
      nextSteps: 'Recommended Next Steps',
      preventiveTips: 'Preventive Care',
      confidence: 'Confidence',
      severity: 'Severity',
      voiceFallback: 'You can always type symptoms directly if voice input is unavailable.',
    },
    chatbot: {
      title: 'AI Farming Assistant',
      subtitle: 'Ask questions by voice or text in your preferred language.',
      placeholder: 'Type your farming question...',
      send: 'Send',
      starterHeading: 'Try asking one of these questions',
      play: 'Play',
      stop: 'Stop',
      voiceUnsupported:
        'Voice input is not supported in this browser. Please type your question below.',
      activeLang: 'English',
    },
    reports: {
      title: 'Crop Health Reports',
      subtitle: 'Search, review, and download your saved preliminary crop diagnoses.',
      searchPlaceholder: 'Search by crop name or issue...',
      filterAll: 'All Crops',
      colId: 'Report ID',
      colCrop: 'Crop Name',
      colDate: 'Date',
      colIssue: 'Likely Issue',
      colConfidence: 'Confidence',
      colAction: 'Action',
      download: 'Download PDF',
      emptyTitle: 'No matching reports',
      emptyDesc: 'Try clearing your search filter or run a new crop diagnosis.',
      loading: 'Loading reports...',
      loadError: 'Unable to load crop health reports.',
    },
    profile: {
      title: 'Farmer Profile',
      subtitle: 'Manage your personal information, language, and account security.',
      personalDetails: 'Personal Details',
      fullName: 'Full Name',
      identifier: 'Email / Phone Number',
      location: 'District / Location',
      primaryCrops: 'Primary Crops',
      preferredLang: 'Preferred Language',
      memberSince: 'Member since',
      saveChanges: 'Save Changes',
      security: 'Security & Password',
      currentPassword: 'Current Password',
      newPassword: 'New Password',
      confirmPassword: 'Confirm New Password',
      updatePassword: 'Update Password',
      dangerZone: 'Session & Danger Zone',
      logoutDesc: 'Sign out of your current KrishiMitra session on this device.',
      deleteDesc: 'Permanently remove your local account data and saved session.',
      deleteBtn: 'Delete Account',
      confirmDeleteTitle: 'Delete Account?',
      confirmDeleteBody:
        'This will permanently clear your profile and session from this device. This action cannot be undone.',
      cancel: 'Cancel',
    },
    voice: {
      ready: 'Ready',
      listening: 'Listening...',
      transcribing: 'Transcribing...',
      unsupported: 'Voice unavailable',
    },
    footer: {
      note: 'KrishiMitra • Supporting Indian farmers with multilingual AI guidance.',
      advisory: 'Preliminary guidance only — consult local agricultural experts for confirmation.',
    },
  },
  te: {
    brand: 'కృషిమిత్ర',
    tagline: 'AI వ్యవసాయ సహాయకుడు',
    common: {
      open: 'తెరవండి',
      back: 'వెనుకకు',
      close: 'మూసివేయండి',
      save: 'సేవ్ చేయండి',
      cancel: 'రద్దు చేయండి',
      loading: 'లోడ్ అవుతోంది...',
      thinking: 'ఆలోచిస్తోంది...',
      generatingPdf: 'PDF తయారవుతోంది...',
    },
    nav: {
      home: 'హోమ్',
      diagnosis: 'పంట నిర్ధారణ',
      chatbot: 'AI చాట్‌బాట్',
      reports: 'నివేదికలు',
      weather: 'వాతావరణ హెచ్చరికలు',
      schemes: 'ప్రభుత్వ పథకాలు',
      profile: 'ప్రొఫైల్',
      logout: 'లాగ్ అవుట్',
    },
    home: {
      greeting: 'నమస్కారం',
      subtitle: 'ఈరోజు మీ వ్యవసాయానికి మేము ఎలా సహాయం చేయగలము?',
      quickActions: 'త్వరిత సేవలు',
      diagnoseTitle: 'పంట నిర్ధారణ',
      diagnoseDesc: 'ఆకు ఫోటోను అప్‌లోడ్ చేసి ప్రాథమిక AI పంట సూచనలను పొందండి.',
      chatbotTitle: 'AI చాట్‌బాట్‌ను అడగండి',
      chatbotDesc: 'తెలుగు లేదా ఇంగ్లీష్‌లో మాట్లాడి లేదా టైప్ చేసి వ్యవసాయ ప్రశ్నలు అడగండి.',
      reportsTitle: 'పంట ఆరోగ్య నివేదికలు',
      reportsDesc: 'గత విశ్లేషణలను చూడండి, పంట వారీగా వెతకండి, నివేదికలను డౌన్‌లోడ్ చేయండి.',
      recentActivity: 'ఇటీవలి కార్యకలాపాలు',
      viewAllReports: 'అన్ని నివేదికలు చూడండి',
      noRecentReports: 'ఇంకా ఇటీవలి నివేదికలు లేవు.',
      disclaimerTitle: 'సలహా గమనిక',
      disclaimerBody:
        'AI ఫలితాలు ప్రాథమిక మార్గదర్శకత్వం మాత్రమే, ఇవి ఖచ్చితమైన నిర్ధారణలు కావు. మందులు వాడే ముందు స్థానిక వ్యవసాయ అధికారి లేదా KVK నిపుణుడిని సంప్రదించండి.',
    },
    diagnosis: {
      title: 'పంట నిర్ధారణ',
      subtitle: 'ప్రభావితమైన ఆకు లేదా మొక్క ఫోటోను అప్‌లోడ్ చేసి లక్షణాలను వివరించండి.',
      uploadLabel: 'పంట ఆకు ఫోటో',
      cropLabel: 'పంటను ఎంచుకోండి',
      symptomsLabel: 'లక్షణాలను వివరించండి (ఐచ్ఛికం)',
      symptomsPlaceholder: 'ఉదా: కింది ఆకులపై పసుపు మచ్చలు, ముడుచుకున్న అంచులు...',
      analyzeBtn: 'పంటను విశ్లేషించండి',
      analyzing: 'ఫోటో విశ్లేషిస్తోంది...',
      analyzingDesc: 'ఆకు లక్షణాలను పరిశీలించి ప్రాథమిక మార్గదర్శకత్వాన్ని సిద్ధం చేస్తోంది...',
      emptyTitle: 'విశ్లేషణకు సిద్ధం',
      emptyDesc: 'ఎడమ వైపు పంట ఫోటోను అప్‌లోడ్ చేసి "పంటను విశ్లేషించండి" బటన్ నొక్కండి.',
      downloadPdf: 'PDF నివేదిక డౌన్‌లోడ్',
      likelyCondition: 'అనుమానిత సమస్య',
      nextSteps: 'తదుపరి సిఫార్సులు',
      preventiveTips: 'నివారణ సూచనలు',
      confidence: 'నమ్మక స్థాయి',
      severity: 'తీవ్రత',
      voiceFallback: 'వాయిస్ ఇన్‌పుట్ అందుబాటులో లేకపోతే నేరుగా టైప్ చేయవచ్చు.',
    },
    chatbot: {
      title: 'AI వ్యవసాయ సహాయకుడు',
      subtitle: 'మీకు నచ్చిన భాషలో వాయిస్ లేదా టెక్స్ట్ ద్వారా ప్రశ్నలు అడగండి.',
      placeholder: 'మీ వ్యవసాయ ప్రశ్నను టైప్ చేయండి...',
      send: 'పంపండి',
      starterHeading: 'ఈ ప్రశ్నలలో ఒకదానిని అడిగి చూడండి',
      play: 'వినండి',
      stop: 'ఆపండి',
      voiceUnsupported:
        'ఈ బ్రౌజర్‌లో వాయిస్ ఇన్‌పుట్ అందుబాటులో లేదు. దయచేసి మీ ప్రశ్నను టైప్ చేయండి.',
      activeLang: 'తెలుగు',
    },
    reports: {
      title: 'పంట ఆరోగ్య నివేదికలు',
      subtitle: 'మీ పంట నిర్ధారణ నివేదికలను వెతకండి, చూడండి మరియు డౌన్‌లోడ్ చేయండి.',
      searchPlaceholder: 'పంట పేరు లేదా సమస్య ద్వారా వెతకండి...',
      filterAll: 'అన్ని పంటలు',
      colId: 'రిపోర్ట్ ID',
      colCrop: 'పంట పేరు',
      colDate: 'తేదీ',
      colIssue: 'అనుమానిత సమస్య',
      colConfidence: 'నమ్మక స్థాయి',
      colAction: 'చర్య',
      download: 'PDF డౌన్‌లోడ్',
      emptyTitle: 'నివేదికలు కనిపించలేదు',
      emptyDesc: 'సెర్చ్ ఫిల్టర్ మార్చి చూడండి లేదా కొత్త పంట నిర్ధారణ చేయండి.',
      loading: 'నివేదికలు లోడ్ అవుతున్నాయి...',
      loadError: 'పంట ఆరోగ్య నివేదికలను లోడ్ చేయలేకపోయాము.',
    },
    profile: {
      title: 'రైతు ప్రొఫైల్',
      subtitle: 'మీ వ్యక్తిగత వివరాలు, భాష మరియు ఖాతా భద్రతను నిర్వహించండి.',
      personalDetails: 'వ్యక్తిగత వివరాలు',
      fullName: 'పూర్తి పేరు',
      identifier: 'ఇమెయిల్ / ఫోన్ నంబర్',
      location: 'జిల్లా / ప్రాంతం',
      primaryCrops: 'ప్రధాన పంటలు',
      preferredLang: 'ప్రాధాన్య భాష',
      memberSince: 'సభ్యులుగా ఉన్నప్పటి నుండి',
      saveChanges: 'మార్పులను సేవ్ చేయండి',
      security: 'భద్రత & పాస్‌వర్డ్',
      currentPassword: 'ప్రస్తుత పాస్‌వర్డ్',
      newPassword: 'కొత్త పాస్‌వర్డ్',
      confirmPassword: 'కొత్త పాస్‌వర్డ్ నిర్ధారించండి',
      updatePassword: 'పాస్‌వర్డ్ మార్చండి',
      dangerZone: 'సెషన్ & ఖాతా తొలగింపు',
      logoutDesc: 'ఈ పరికరంలో మీ ప్రస్తుత కృషిమిత్ర సెషన్ నుండి లాగ్ అవుట్ అవ్వండి.',
      deleteDesc: 'మీ స్థానిక ఖాతా డేటా మరియు సెషన్‌ను శాశ్వతంగా తొలగించండి.',
      deleteBtn: 'ఖాతా తొలగించండి',
      confirmDeleteTitle: 'ఖాతాను తొలగించాలా?',
      confirmDeleteBody:
        'ఇది ఈ పరికరం నుండి మీ ప్రొఫైల్ మరియు సెషన్‌ను శాశ్వతంగా తొలగిస్తుంది. ఈ చర్యను వెనక్కి తీసుకోలేము.',
      cancel: 'రద్దు చేయండి',
    },
    voice: {
      ready: 'సిద్ధం',
      listening: 'వింటోంది...',
      transcribing: 'అక్షరీకరిస్తోంది...',
      unsupported: 'వాయిస్ లేదు',
    },
    footer: {
      note: 'కృషిమిత్ర • బహుభాషా AI మార్గదర్శకత్వంతో భారతీయ రైతులకు అండగా.',
      advisory: 'ప్రాథమిక మార్గదర్శకత్వం మాత్రమే — నిర్ధారణ కోసం స్థానిక వ్యవసాయ నిపుణులను సంప్రదించండి.',
    },
  },
}

export const CROP_NAME_TE = {
  Rice: 'వరి',
  Tomato: 'టమాటా',
  Chili: 'మిరప',
  Cotton: 'పత్తి',
  Maize: 'మొక్కజొన్న',
  Groundnut: 'వేరుశనగ',
  Other: 'ఇతర పంట',
}

export const KNOWN_ISSUE_TE = {
  'Preliminary stub result - AI analysis pending':
    'ప్రాథమిక ఫలితం - AI విశ్లేషణ పెండింగ్‌లో ఉంది',
}

export function localizeCropName(cropName, language) {
  if (language !== 'te' || !cropName) return cropName
  return CROP_NAME_TE[cropName] || cropName
}

export function localizeIssueText(issue, language) {
  if (language !== 'te' || !issue) return issue
  return KNOWN_ISSUE_TE[issue] || issue
}

const LanguageContext = createContext(null)

export function LanguageProvider({ children }) {
  const [language, setLanguageState] = useState(() => {
    try {
      const saved = localStorage.getItem(LANG_STORAGE_KEY)
      return saved === 'te' ? 'te' : 'en'
    } catch {
      return 'en'
    }
  })

  const setLanguage = (nextLang) => {
    const normalized = nextLang === 'te' ? 'te' : 'en'
    setLanguageState(normalized)
    try {
      localStorage.setItem(LANG_STORAGE_KEY, normalized)
    } catch {
      // Ignore storage errors
    }
  }

  const toggleLanguage = () => {
    setLanguage(language === 'en' ? 'te' : 'en')
  }

  const value = useMemo(
    () => ({
      language,
      setLanguage,
      toggleLanguage,
      t: TRANSLATIONS[language],
    }),
    [language]
  )

  return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>
}

export function useLanguage() {
  const ctx = useContext(LanguageContext)
  if (!ctx) {
    throw new Error('useLanguage must be used within a LanguageProvider')
  }
  return ctx
}
