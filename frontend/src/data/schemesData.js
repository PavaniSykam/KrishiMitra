export const SCHEME_CATEGORIES = [
  { id: 'all', label: { en: 'All', te: 'అన్నీ' } },
  { id: 'income_support', label: { en: 'Income Support', te: 'ఆదాయ మద్దతు' } },
  { id: 'crop_insurance', label: { en: 'Crop Insurance', te: 'పంట బీమా' } },
  { id: 'soil_irrigation', label: { en: 'Soil & Irrigation', te: 'మట్టి & నీటిపారుదల' } },
  { id: 'credit_loans', label: { en: 'Credit & Loans', te: 'రుణాలు & క్రెడిట్' } },
]

export const SCHEMES_DATA = [
  {
    id: 'pm-kisan',
    category: 'income_support',
    title: {
      en: 'PM-KISAN',
      te: 'పిఎం-కిసాన్ (PM-KISAN)',
    },
    shortDescription: {
      en: 'Central direct income support scheme providing assured financial assistance to landholding farmer families across India.',
      te: 'భారతదేశంలోని భూమి కలిగిన రైతు కుటుంబాలకు నేరుగా ఆర్థిక సహాయం అందించే కేంద్ర ప్రభుత్వ పథకం.',
    },
    benefit: {
      en: '₹6,000 per year paid directly to bank account in 3 equal installments of ₹2,000.',
      te: 'సంవత్సరానికి ₹6,000 — మూడు సమాన వాయిదాలలో (₹2,000 చొప్పున) నేరుగా బ్యాంకు ఖాతాలో జమ.',
    },
    eligibility: {
      en: 'All landholding farmer families with cultivable land recorded in state land records, subject to standard exclusion criteria (income tax payers, institutional landholders, etc.).',
      te: 'రాష్ట్ర భూ రికార్డులలో సాగు భూమి నమోదై ఉన్న అన్ని రైతు కుటుంబాలు (ఆదాయపు పన్ను చెల్లించేవారు, సంస్థాగత భూ యజమానులు మినహా).',
    },
    documentsRequired: {
      en: ['Aadhaar Card', 'Land Ownership Records (Pattadar Passbook)', 'Active Bank Account Passbook', 'Linked Mobile Number'],
      te: ['ఆధార్ కార్డు', 'భూ యాజమాన్య పత్రాలు (పట్టాదార్ పాస్‌బుక్)', 'బ్యాంకు ఖాతా పాస్‌బుక్', 'లింక్ చేసిన మొబైల్ నంబర్'],
    },
    officialUrl: 'https://pmkisan.gov.in/',
  },
  {
    id: 'pmfby',
    category: 'crop_insurance',
    title: {
      en: 'PMFBY — Pradhan Mantri Fasal Bima Yojana',
      te: 'PMFBY — ప్రధానమంత్రి ఫసల్ బీమా యోజన',
    },
    shortDescription: {
      en: 'Affordable crop insurance protecting farmers against yield loss caused by drought, floods, pests, diseases, and unseasonal weather.',
      te: 'వరదలు, కరువు, తెగుళ్లు మరియు అకాల వర్షాల వల్ల కలిగే పంట నష్టం నుండి రైతులకు రక్షణ కల్పించే బీమా పథకం.',
    },
    benefit: {
      en: 'Low farmer premium (2% Kharif, 1.5% Rabi, 5% commercial/horticultural crops) with comprehensive loss coverage.',
      te: 'తక్కువ ప్రీమియం (ఖరీఫ్ 2%, రబీ 1.5%, వాణిజ్య పంటలకు 5%) తో పూర్తి పంట నష్ట పరిహారం.',
    },
    eligibility: {
      en: 'All farmers including sharecroppers and tenant farmers growing notified crops in notified areas during the crop season.',
      te: 'నోటిఫై చేసిన ప్రాంతాలలో నోటిఫై చేసిన పంటలను సాగు చేసే రైతులు, కౌలు రైతులు అందరూ అర్హులు.',
    },
    documentsRequired: {
      en: ['Aadhaar Card', 'Bank Account Details', 'Land Records / Tenancy Agreement', 'Sowing Certificate'],
      te: ['ఆధార్ కార్డు', 'బ్యాంకు ఖాతా వివరాలు', 'భూ రికార్డులు / కౌలు ఒప్పందం', 'విత్తన సాగు ధృవీకరణ పత్రం'],
    },
    officialUrl: 'https://pmfby.gov.in/',
  },
  {
    id: 'annadata-sukhibhava',
    category: 'income_support',
    title: {
      en: 'Annadata Sukhibhava / Rythu Bharosa',
      te: 'అన్నదాత సుఖీభవ / రైతు భరోసా',
    },
    shortDescription: {
      en: 'Andhra Pradesh state farmer investment support programme helping families cover seed, fertilizer, and cultivation expenses before sowing.',
      te: 'విత్తనాలు, ఎరువులు మరియు సాగు ఖర్చులకు సహాయపడే ఆంధ్రప్రదేశ్ రాష్ట్ర ప్రభుత్వ రైతు పెట్టుబడి మద్దతు పథకం.',
    },
    benefit: {
      en: 'State investment assistance supplementing central income support for eligible AP farmer families (check portal for current year installment schedule).',
      te: 'అర్హులైన ఆంధ్రప్రదేశ్ రైతు కుటుంబాలకు కేంద్ర సహాయానికి అదనంగా రాష్ట్ర ప్రభుత్వ పెట్టుబడి మద్దతు (ప్రస్తుత వాయిదాల కోసం పోర్టల్ చూడండి).',
    },
    eligibility: {
      en: 'Eligible landholding and qualifying tenant farmer families residing in Andhra Pradesh with verified e-KYC and state agricultural records.',
      te: 'ధృవీకరించిన e-KYC మరియు రాష్ట్ర వ్యవసాయ రికార్డులు కలిగిన ఆంధ్రప్రదేశ్ రైతు మరియు అర్హత గల కౌలు రైతు కుటుంబాలు.',
    },
    documentsRequired: {
      en: ['Aadhaar Card (e-KYC verified)', 'Pattadar Passbook / CCRC Card', 'Aadhaar-linked Bank Account', 'Rice / Family Card (if required)'],
      te: ['ఆధార్ కార్డు (e-KYC ధృవీకరించినది)', 'పట్టాదార్ పాస్‌బుక్ / CCRC కార్డు', 'ఆధార్ లింక్ చేసిన బ్యాంకు ఖాతా', 'కుటుంబ / రైస్ కార్డు'],
    },
    officialUrl: 'https://annadathasukhibhava.ap.gov.in/',
  },
  {
    id: 'soil-health-card',
    category: 'soil_irrigation',
    title: {
      en: 'Soil Health Card Scheme',
      te: 'మట్టి ఆరోగ్య కార్డు పథకం (Soil Health Card)',
    },
    shortDescription: {
      en: 'Provides crop-wise soil nutrient testing and fertilizer dosage recommendations to improve soil fertility and reduce input costs.',
      te: 'భూసారాన్ని పెంచడానికి మరియు ఎరువుల ఖర్చును తగ్గించడానికి పంట వారీగా మట్టి పరీక్ష మరియు ఎరువుల సిఫార్సులను అందిస్తుంది.',
    },
    benefit: {
      en: 'Free/subsidized soil testing covering 12 parameters (N, P, K, pH, micronutrients) with tailored fertilizer advice.',
      te: '12 పోషక అంశాల (N, P, K, pH, సూక్ష్మ పోషకాలు) మట్టి పరీక్షతో పాటు సరైన ఎరువుల వాడక సూచనలు.',
    },
    eligibility: {
      en: 'All farmers across India can request soil sample testing through their local Rythu Bharosa Kendra / agriculture office or online portal.',
      te: 'భారతదేశంలోని రైతులందరూ స్థానిక వ్యవసాయ కార్యాలయం లేదా ఆన్‌లైన్ పోర్టల్ ద్వారా మట్టి పరీక్ష చేయించుకోవచ్చు.',
    },
    documentsRequired: {
      en: ['Farmer ID / Aadhaar Card', 'Land Survey Number Details', 'Mobile Number for Report SMS'],
      te: ['రైతు ID / ఆధార్ కార్డు', 'భూమి సర్వే నంబర్ వివరాలు', 'రిపోర్ట్ SMS కోసం మొబైల్ నంబర్'],
    },
    officialUrl: 'https://soilhealth.dac.gov.in/',
  },
  {
    id: 'pm-kusum',
    category: 'soil_irrigation',
    title: {
      en: 'PM-KUSUM',
      te: 'పిఎం-కుసుమ్ (PM-KUSUM)',
    },
    shortDescription: {
      en: 'Promotes solar-powered agricultural irrigation pumps and clean farm energy to lower diesel and electricity expenses.',
      te: 'డీజిల్ మరియు విద్యుత్ ఖర్చులను తగ్గించడానికి సౌరశక్తి ఆధారిత వ్యవసాయ నీటి పంపులను ప్రోత్సహించే పథకం.',
    },
    benefit: {
      en: 'Substantial capital subsidy (up to 60% combined central/state support) for standalone solar irrigation pumps and feeder solarization.',
      te: 'సౌర నీటి పంపుల ఏర్పాటుపై కేంద్ర మరియు రాష్ట్ర ప్రభుత్వాల ద్వారా గణనీయమైన సబ్సిడీ (60% వరకు మద్దతు).',
    },
    eligibility: {
      en: 'Individual farmers, farmer groups, FPOs, and cooperatives with cultivable land and irrigation requirements as notified by the state nodal agency.',
      te: 'సాగు భూమి మరియు నీటిపారుదల అవసరాలు ఉన్న వ్యక్తిగత రైతులు, రైతు సంఘాలు మరియు సహకార సంస్థలు.',
    },
    documentsRequired: {
      en: ['Aadhaar Card', 'Land Ownership Documents', 'Bank Account Passbook', 'Water Source / Borewell Details'],
      te: ['ఆధార్ కార్డు', 'భూ యాజమాన్య పత్రాలు', 'బ్యాంకు ఖాతా పాస్‌బుక్', 'నీటి వనరు / బోరుబావి వివరాలు'],
    },
    officialUrl: 'https://pmkusum.mnre.gov.in/',
  },
  {
    id: 'kcc',
    category: 'credit_loans',
    title: {
      en: 'Kisan Credit Card (KCC)',
      te: 'కిసాన్ క్రెడిట్ కార్డు (KCC)',
    },
    shortDescription: {
      en: 'Provides timely, low-interest short-term credit for crop cultivation, seeds, fertilizers, and allied agricultural needs.',
      te: 'విత్తనాలు, ఎరువులు మరియు ఇతర వ్యవసాయ అవసరాల కోసం తక్కువ వడ్డీతో తక్షణ స్వల్పకాలిక రుణాలను అందించే పథకం.',
    },
    benefit: {
      en: 'Concessional interest rate (effectively ~4% p.a. with timely repayment incentive) and flexible revolving credit limit.',
      te: 'సకాలంలో తిరిగి చెల్లిస్తే తక్కువ వడ్డీ రేటు (~4% వరకు) మరియు అవసరానికి అనుగుణంగా రుణ పరిమితి.',
    },
    eligibility: {
      en: 'Individual/joint owner-cultivators, tenant farmers, oral lessees, sharecroppers, and SHG/JLG farmer groups.',
      te: 'భూమి కలిగిన రైతులు, కౌలు రైతులు, వాటాదారులు మరియు రైతు స్వయం సహాయక సంఘాలు.',
    },
    documentsRequired: {
      en: ['Filled KCC Application Form', 'Aadhaar / Voter ID / PAN', 'Land Records / Crop Details', 'Passport-size Photographs'],
      te: ['పూరించిన KCC దరఖాస్తు ఫారం', 'ఆధార్ / ఓటర్ ID / PAN', 'భూ రికార్డులు / పంట వివరాలు', 'పాస్‌పోర్ట్ సైజు ఫోటోలు'],
    },
    officialUrl: 'https://www.myscheme.gov.in/schemes/kcc',
  },
]
