/**
 * Verified Government Schemes Catalogue for KrishiMitra (Module 7).
 *
 * Security policy:
 * - Only individually verified official government hostnames are allowlisted.
 * - Unverified or unreachable URLs are never enabled as clickable portal links.
 * - KrishiMitra never collects Aadhaar, OTPs, passwords, or banking details.
 */

export const VERIFIED_OFFICIAL_HOSTS = new Set([
  'pmkisan.gov.in',
  'pmfby.gov.in',
  'www.myscheme.gov.in',
  'www.jansamarth.in',
  'fasalrin.gov.in',
  'soilhealth.dac.gov.in',
  'enam.gov.in',
  'rythubharosa.telangana.gov.in',
])

export function isVerifiedOfficialUrl(rawUrl) {
  if (typeof rawUrl !== 'string' || !rawUrl.trim()) {
    return false
  }
  try {
    const parsed = new URL(rawUrl.trim())
    return parsed.protocol === 'https:' && VERIFIED_OFFICIAL_HOSTS.has(parsed.hostname.toLowerCase())
  } catch {
    return false
  }
}

export const SCHEMES_CATALOGUE = [
  {
    scheme_id: 'pm-kisan',
    scheme_name: 'PM-KISAN (Pradhan Mantri Kisan Samman Nidhi)',
    category: 'central',
    state: 'all',
    description_en:
      'Central sector income support scheme providing direct financial assistance to landholding farmer families across India.',
    description_te:
      'దేశవ్యాప్తంగా భూమి ఉన్న రైతు కుటుంబాలకు నేరుగా ఆర్థిక సహాయం అందించే కేంద్ర ప్రభుత్వ ఆదాయ మద్దతు పథకం.',
    benefits_en:
      'Rs. 6,000 per year transferred in three equal installments of Rs. 2,000 directly to Aadhaar-linked bank accounts via DBT.',
    benefits_te:
      'ఆధార్ లింక్ అయిన బ్యాంకు ఖాతాలకు DBT ద్వారా సంవత్సరానికి రూ. 6,000 మూడు సమాన వాయిదాలలో (ఒక్కొక్కటి రూ. 2,000) జమ చేయబడుతుంది.',
    eligibility_en:
      'Cultivable landholding farmer families, subject to scheme exclusion criteria and mandatory e-KYC.',
    eligibility_te:
      'సాగుభూమి ఉన్న రైతు కుటుంబాలు (పథకం మినహాయింపు నిబంధనలు మరియు తప్పనిసరి e-KYC కు లోబడి).',
    official_info_url: 'https://pmkisan.gov.in',
    official_application_url: 'https://pmkisan.gov.in',
    source_authority: 'Ministry of Agriculture & Farmers Welfare, Government of India',
    last_verified_date: '2026-12-26',
  },
  {
    scheme_id: 'pmfby',
    scheme_name: 'PMFBY (Pradhan Mantri Fasal Bima Yojana)',
    category: 'central',
    state: 'all',
    description_en:
      'National crop insurance scheme protecting farmers against non-preventable natural risks from pre-sowing to post-harvest.',
    description_te:
      'విత్తడానికి ముందు నుండి పంట కోత తర్వాత వరకు ప్రకృతి వైపరీత్యాల నష్టాల నుండి రైతులకు రక్షణ కల్పించే జాతీయ పంట బీమా పథకం.',
    benefits_en:
      'Subsidized crop insurance coverage for notified crops against yield loss, prevented sowing, and post-harvest losses.',
    benefits_te:
      'నోటిఫై చేసిన పంటలకు దిగుబడి నష్టం, విత్తన వైఫల్యం మరియు కోత అనంతర నష్టాలకు రాయితీ పంట బీమా కవరేజ్.',
    eligibility_en:
      'All farmers (loanee and non-loanee, including sharecroppers and tenant farmers) growing notified crops in notified areas.',
    eligibility_te:
      'నోటిఫై చేసిన ప్రాంతాల్లో నోటిఫై చేసిన పంటలు సాగు చేసే రైతులందరూ (రుణగ్రహీతలు, రుణేతర రైతులు మరియు కౌలు రైతులు).',
    official_info_url: 'https://pmfby.gov.in',
    official_application_url: 'https://pmfby.gov.in',
    source_authority: 'Ministry of Agriculture & Farmers Welfare, Government of India',
    last_verified_date: '2026-12-26',
  },
  {
    scheme_id: 'kcc',
    scheme_name: 'Kisan Credit Card (KCC)',
    category: 'central',
    state: 'all',
    description_en:
      'Timely institutional credit facility for farmers to meet cultivation expenses, post-harvest needs, and allied activities.',
    description_te:
      'పంట సాగు ఖర్చులు, కోత అనంతర అవసరాలు మరియు అనుబంధ వ్యవసాయ కార్యకలాపాల కోసం రైతులకు సకాలంలో బ్యాంకు రుణ సదుపాయం.',
    benefits_en:
      'Short-term crop loans and working capital credit at concessional interest rates through participating banks.',
    benefits_te:
      'పాల్గొనే బ్యాంకుల ద్వారా రాయితీ వడ్డీ రేట్లకు స్వల్పకాలిక పంట రుణాలు మరియు వర్కింగ్ క్యాపిటల్ క్రెడిట్.',
    eligibility_en:
      'Individual/joint farmers, tenant farmers, oral lessees, sharecroppers, and SHGs/JLGs engaged in agriculture or allied sectors.',
    eligibility_te:
      'వ్యవసాయం లేదా అనుబంధ రంగాల్లో ఉన్న వ్యక్తిగత/ఉమ్మడి రైతులు, కౌలు రైతులు మరియు స్వయం సహాయక సంఘాలు.',
    official_info_url: 'https://www.myscheme.gov.in',
    official_application_url: 'https://www.jansamarth.in',
    source_authority: 'Dept. of Agriculture & Farmers Welfare / JanSamarth, Govt. of India',
    last_verified_date: '2026-12-26',
  },
  {
    scheme_id: 'soil-health-card',
    scheme_name: 'Soil Health Card Scheme',
    category: 'central',
    state: 'all',
    description_en:
      'Provides farmers with soil nutrient status reports and crop-wise fertilizer recommendations to improve soil fertility.',
    description_te:
      'భూమి సారవంతాన్ని మెరుగుపరచడానికి రైతులకు నేల పోషకాల స్థితి నివేదిక మరియు పంటల వారీ ఎరువుల సిఫార్సులను అందిస్తుంది.',
    benefits_en:
      'Access to soil test-based nutrient recommendations (N, P, K, pH, micronutrients) via the Farmer Corner.',
    benefits_te:
      'ఫార్మర్ కార్నర్ ద్వారా నేల పరీక్ష ఆధారిత పోషక సిఫార్సులు (N, P, K, pH, సూక్ష్మపోషకాలు) పొందవచ్చు.',
    eligibility_en:
      'All farmers across India whose soil samples are collected and tested through state agriculture laboratories.',
    eligibility_te:
      'రాష్ట్ర వ్యవసాయ ప్రయోగశాలల ద్వారా మట్టి నమూనాలు పరీక్షించబడిన భారతదేశంలోని రైతులందరూ.',
    official_info_url: 'https://soilhealth.dac.gov.in',
    official_application_url: 'https://soilhealth.dac.gov.in',
    source_authority: 'Ministry of Agriculture & Farmers Welfare, Government of India',
    last_verified_date: '2026-12-26',
  },
  {
    scheme_id: 'e-nam',
    scheme_name: 'e-NAM (National Agriculture Market)',
    category: 'central',
    state: 'all',
    description_en:
      'Pan-India electronic trading portal networking APMC mandis for transparent agricultural commodity price discovery.',
    description_te:
      'పారదర్శక ధరల కోసం APMC మార్కెట్లను అనుసంధానించే అఖిల భారత ఎలక్ట్రానిక్ వ్యవసాయ మార్కెట్ పోర్టల్.',
    benefits_en:
      'Online bidding, transparent quality assaying, wider buyer access across integrated mandis, and direct online payments.',
    benefits_te:
      'ఆన్‌లైన్ బిడ్డింగ్, పారదర్శక నాణ్యత పరీక్ష, అనుసంధానిత మండీలలో విస్తృత కొనుగోలుదారుల యాక్సెస్ మరియు నేరుగా ఆన్‌లైన్ చెల్లింపులు.',
    eligibility_en:
      'Farmers, FPOs, and licensed traders registered with e-NAM integrated APMC mandis.',
    eligibility_te:
      'e-NAM అనుసంధానిత APMC మండీలలో నమోదు చేసుకున్న రైతులు, FPOలు మరియు లైసెన్స్ పొందిన వ్యాపారులు.',
    official_info_url: 'https://enam.gov.in',
    official_application_url: 'https://enam.gov.in',
    source_authority: 'Small Farmers Agribusiness Consortium (SFAC), Govt. of India',
    last_verified_date: '2026-12-26',
  },
  {
    scheme_id: 'annadata-sukhibhava',
    scheme_name: 'Annadata Sukhibhava (Andhra Pradesh)',
    category: 'state',
    state: 'andhra_pradesh',
    description_en:
      'Andhra Pradesh farmer input support scheme providing annual financial assistance alongside PM-KISAN.',
    description_te:
      'PM-KISAN తో పాటు ఆంధ్రప్రదేశ్ రైతులకు వార్షిక పెట్టుబడి ఆర్థిక సహాయం అందించే రాష్ట్ర ప్రభుత్వ పథకం.',
    benefits_en:
      'Annual investment support (Rs. 20,000 total including Rs. 14,000 state share and Rs. 6,000 PM-KISAN) transferred via DBT.',
    benefits_te:
      'DBT ద్వారా వార్షిక పెట్టుబడి సహాయం (రాష్ట్ర వాటా రూ. 14,000 మరియు PM-KISAN రూ. 6,000 కలిపి మొత్తం రూ. 20,000).',
    eligibility_en:
      'Eligible landholding and CCRC tenant farmer families in Andhra Pradesh completing e-KYC and NPCI bank mapping.',
    eligibility_te:
      'e-KYC మరియు NPCI బ్యాంకు మ్యాపింగ్ పూర్తి చేసిన ఆంధ్రప్రదేశ్ అర్హత గల భూమి మరియు CCRC కౌలు రైతు కుటుంబాలు.',
    official_info_url: null,
    official_application_url: null,
    portal_note_en:
      'Direct portal URL timed out during verification; please verify and apply through your local Rythu Seva Kendra (RSK) / Grama Sachivalayam.',
    portal_note_te:
      'ధృవీకరణ సమయంలో పోర్టల్ లింక్ అందుబాటులో లేదు; దయచేసి మీ స్థానిక రైతు సేవా కేంద్రం (RSK) / గ్రామ సచివాలయం ద్వారా ధృవీకరించండి.',
    source_authority: 'Department of Agriculture, Government of Andhra Pradesh',
    last_verified_date: '2026-12-26',
  },
  {
    scheme_id: 'rythu-bharosa-tg',
    scheme_name: 'Rythu Bharosa (Telangana)',
    category: 'state',
    state: 'telangana',
    description_en:
      'Telangana state crop investment support scheme assisting farmers with seasonal agricultural input expenses.',
    description_te:
      'తెలంగాణ రాష్ట్రంలో రైతులకు సీజనల్ వ్యవసాయ పెట్టుబడి ఖర్చుల కోసం ఆర్థిక సహాయం అందించే పథకం.',
    benefits_en:
      'Direct seasonal investment support for eligible agricultural landholders in Telangana.',
    benefits_te:
      'తెలంగాణలోని అర్హత గల వ్యవసాయ భూ యజమానులకు నేరుగా సీజనల్ పెట్టుబడి ఆర్థిక సహాయం.',
    eligibility_en:
      'Eligible agricultural landholding farmers in Telangana as per state government guidelines.',
    eligibility_te:
      'రాష్ట్ర ప్రభుత్వ మార్గదర్శకాల ప్రకారం తెలంగాణలోని అర్హత గల వ్యవసాయ భూమి గల రైతులు.',
    official_info_url: 'https://rythubharosa.telangana.gov.in',
    official_application_url: 'https://rythubharosa.telangana.gov.in',
    source_authority: 'Department of Agriculture, Government of Telangana',
    last_verified_date: '2026-12-26',
  },
]

export function filterSchemes(schemes, { search = '', filter = 'all' } = {}) {
  const query = search.trim().toLowerCase()
  return schemes.filter((scheme) => {
    if (filter === 'central' && scheme.category !== 'central') return false
    if (filter === 'andhra_pradesh' && scheme.state !== 'andhra_pradesh') return false
    if (filter === 'telangana' && scheme.state !== 'telangana') return false

    if (!query) return true
    const haystack = [
      scheme.scheme_name,
      scheme.description_en,
      scheme.description_te,
      scheme.source_authority,
    ]
      .join(' ')
      .toLowerCase()
    return haystack.includes(query)
  })
}
