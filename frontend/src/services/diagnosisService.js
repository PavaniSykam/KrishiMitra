import { simulateDelay } from './api'

export const CROP_OPTIONS = [
  { value: 'Rice', label: { en: 'Rice (Paddy)', te: 'వరి' } },
  { value: 'Tomato', label: { en: 'Tomato', te: 'టమాటా' } },
  { value: 'Chili', label: { en: 'Chili', te: 'మిర్చి' } },
  { value: 'Cotton', label: { en: 'Cotton', te: 'పత్తి' } },
  { value: 'Maize', label: { en: 'Maize (Corn)', te: 'మొక్కజొన్న' } },
  { value: 'Groundnut', label: { en: 'Groundnut', te: 'వేరుశనగ' } },
  { value: 'Other', label: { en: 'Other Crop', te: 'ఇతర పంట' } },
]

const MOCK_DIAGNOSES = {
  Rice: {
    en: {
      condition: 'Leaf Blast (Magnaporthe oryzae)',
      confidence: 86,
      severity: 'Moderate',
      summary:
        'Spindle-shaped lesions with grayish centers and dark brown borders are consistent with early-to-moderate rice leaf blast.',
      nextSteps: [
        'Avoid excess nitrogen fertilizer application for the next 10–14 days.',
        'Maintain proper field drainage and avoid prolonged stagnant water.',
        'Consult a local agricultural extension officer before applying a recommended fungicide such as tricyclazole.',
        'Monitor neighboring tillers every 3 days for spreading spots.',
      ],
      preventiveTips: [
        'Use blast-resistant seed varieties in the next sowing season.',
        'Ensure balanced spacing between seedlings for better airflow.',
      ],
    },
    te: {
      condition: 'ఆకు అగ్గి తెగులు (Leaf Blast)',
      confidence: 86,
      severity: 'మధ్యస్థం',
      summary:
        'ఆకులపై మధ్యలో బూడిద రంగు మరియు చుట్టూ ముదురు గోధుమ రంగు అంచులు ఉన్న మచ్చలు ఆకు అగ్గి తెగులు లక్షణాలకు సరిపోలుతున్నాయి.',
      nextSteps: [
        'రాబోయే 10–14 రోజుల పాటు అధిక నత్రజని ఎరువుల వాడకాన్ని తగ్గించండి.',
        'పొలంలో నీరు ఎక్కువ సేపు నిల్వ ఉండకుండా సరైన డ్రైనేజీ పాటించండి.',
        'ట్రైసైక్లజోల్ వంటి శిలీంద్రనాశని వాడే ముందు స్థానిక వ్యవసాయ అధికారిని సంప్రదించండి.',
        'ప్రతి 3 రోజులకు ఒకసారి పక్కనున్న మొక్కలను పరిశీలించండి.',
      ],
      preventiveTips: [
        'తదుపరి సీజన్‌లో తెగులు నిరోధక విత్తనాలను ఎంచుకోండి.',
        'గాలి ఆడేందుకు మొక్కల మధ్య సరైన దూరం పాటించండి.',
      ],
    },
  },
  Tomato: {
    en: {
      condition: 'Early Blight (Alternaria solani)',
      confidence: 82,
      severity: 'Moderate',
      summary:
        'Concentric ring spots on older lower leaves with surrounding yellowing typically indicate fungal early blight.',
      nextSteps: [
        'Prune and safely dispose of severely affected lower leaves away from the field.',
        'Water at the base of the plant instead of overhead watering to keep foliage dry.',
        'Ask an agronomist about a copper-based or recommended protective fungicide spray.',
        'Stake plants to improve air circulation around leaves.',
      ],
      preventiveTips: [
        'Rotate tomato crops with non-solanaceous crops every season.',
        'Apply organic mulch to prevent soil-borne spore splash.',
      ],
    },
    te: {
      condition: 'ముందస్తు ఎండు తెగులు (Early Blight)',
      confidence: 82,
      severity: 'మధ్యస్థం',
      summary:
        'కింది ఆకులపై వృత్తాకార గోధుమ రంగు మచ్చలు మరియు చుట్టూ పసుపు రంగు కనిపించడం ముందస్తు ఎండు తెగులును సూచిస్తుంది.',
      nextSteps: [
        'బాగా ప్రభావితమైన కింది ఆకులను తొలగించి పొలం బయట సురక్షితంగా నాశనం చేయండి.',
        'ఆకులపై నీరు పడకుండా మొక్క మొదలు వద్దే నీరు పోయండి.',
        'కాపర్ ఆధారిత లేదా సిఫార్సు చేసిన శిలీంద్రనాశని పిచికారీ కోసం వ్యవసాయ అధికారిని సంప్రదించండి.',
        'గాలి ఆడేలా మొక్కలకు ఆధారం (staking) కట్టండి.',
      ],
      preventiveTips: [
        'ప్రతి సీజన్‌లో పంట మార్పిడి పాటించండి.',
        'మట్టి నుండి తెగులు వ్యాప్తి తగ్గించడానికి మల్చింగ్ వాడండి.',
      ],
    },
  },
  Chili: {
    en: {
      condition: 'Chili Leaf Curl Virus (Suspected)',
      confidence: 78,
      severity: 'High',
      summary:
        'Upward curling, puckering, and reduced leaf size suggest possible viral infection spread by whiteflies or thrips.',
      nextSteps: [
        'Install yellow and blue sticky traps (10–12 per acre) to monitor vector insects.',
        'Remove and destroy severely stunted plants to prevent spread to healthy rows.',
        'Spray neem oil solution (3–5 ml/L) as a supportive organic measure while seeking expert advice.',
        'Contact your nearest Krishi Vigyan Kendra (KVK) for vector management guidance.',
      ],
      preventiveTips: [
        'Raise seedlings under insect-proof net houses.',
        'Control weeds around field bunds that harbor whiteflies.',
      ],
    },
    te: {
      condition: 'మిర్చి ముడుత తెగులు (Leaf Curl)',
      confidence: 78,
      severity: 'ఎక్కువ',
      summary:
        'ఆకులు పైకి ముడుచుకుపోవడం మరియు చిన్నవి కావడం తెల్లదోమ లేదా తామర పురుగుల ద్వారా వ్యాపించే వైరస్ లక్షణం కావచ్చు.',
      nextSteps: [
        'పురుగుల నియంత్రణకు ఎకరానికి 10–12 పసుపు మరియు నీలం జిగురు అట్టలు అమర్చండి.',
        'బాగా ప్రభావితమైన మొక్కలను తొలగించి పొలం నుండి దూరంగా నాశనం చేయండి.',
        'వేప నూనె (లీటరు నీటికి 3–5 మి.లీ.) పిచికారీ చేసి నిపుణుల సలహా తీసుకోండి.',
        'సమీప కృషి విజ్ఞాన కేంద్రాన్ని (KVK) సంప్రదించండి.',
      ],
      preventiveTips: [
        'కీటక నిరోధక నెట్ హౌస్‌లో నారు పెంచండి.',
        'పొలం గట్లపై కలుపు మొక్కలను శుభ్రం చేయండి.',
      ],
    },
  },
  Cotton: {
    en: {
      condition: 'Angular Leaf Spot / Bacterial Blight',
      confidence: 74,
      severity: 'Moderate',
      summary:
        'Water-soaked angular spots bounded by leaf veins point toward possible bacterial blight under humid conditions.',
      nextSteps: [
        'Avoid working in the field when foliage is wet to reduce spread.',
        'Ensure excess rainwater drains quickly from furrows.',
        'Consult a local cotton extension specialist before any bactericide application.',
        'Collect affected debris after harvest to reduce carryover.',
      ],
      preventiveTips: [
        'Use certified acid-delinted seeds for future plantings.',
        'Maintain recommended plant population density.',
      ],
    },
    te: {
      condition: 'కోణీయ ఆకు మచ్చ తెగులు (Bacterial Blight)',
      confidence: 74,
      severity: 'మధ్యస్థం',
      summary:
        'ఆకు ఈనెల మధ్యలో నీటితో తడిసినట్లు కనిపించే కోణీయ మచ్చలు తేమ వాతావరణంలో బాక్టీరియల్ తెగులును సూచిస్తాయి.',
      nextSteps: [
        'ఆకులు తడిగా ఉన్నప్పుడు పొలంలో పనులు చేయడం తగ్గించండి.',
        'అదనపు వర్షపు నీరు పొలంలో నిల్వ ఉండకుండా చూడండి.',
        'మందుల పిచికారీ ముందు స్థానిక పత్తి వ్యవసాయ నిపుణుడిని సంప్రదించండి.',
        'పంట కోత తర్వాత వ్యాధిగ్రస్త అవశేషాలను తొలగించండి.',
      ],
      preventiveTips: [
        'ధృవీకరించబడిన నాణ్యమైన విత్తనాలను ఉపయోగించండి.',
        'సిఫార్సు చేసిన మొక్కల సాంద్రతను పాటించండి.',
      ],
    },
  },
  Maize: {
    en: {
      condition: 'Northern Corn Leaf Blight',
      confidence: 80,
      severity: 'Moderate',
      summary:
        'Long, cigar-shaped gray-green lesions parallel to leaf margins are characteristic of northern corn leaf blight.',
      nextSteps: [
        'Assess whether lesions have reached the ear leaf or upper canopy.',
        'Improve field aeration by managing weeds between rows.',
        'Check with an agricultural officer on whether fungicide treatment is economically justified.',
        'Record affected zones for targeted monitoring.',
      ],
      preventiveTips: [
        'Choose resistant maize hybrids suited to your district.',
        'Incorporate or clear crop residue after harvesting.',
      ],
    },
    te: {
      condition: 'మొక్కజొన్న ఆకు ఎండు తెగులు',
      confidence: 80,
      severity: 'మధ్యస్థం',
      summary:
        'ఆకు అంచులకు సమాంతరంగా పొడవైన బూడిద-ఆకుపచ్చ మచ్చలు ఆకు ఎండు తెగులు లక్షణాలను సూచిస్తాయి.',
      nextSteps: [
        'మచ్చలు కండె దశ ఆకులకు లేదా పైభాగానికి వ్యాపించాయో పరిశీలించండి.',
        'వరుసల మధ్య కలుపును తొలగించి గాలి ఆడేలా చూడండి.',
        'శిలీంద్రనాశని పిచికారీ అవసరమా కాదా అని వ్యవసాయ అధికారిని అడగండి.',
        'ప్రభావిత ప్రాంతాలను గమనించి నమోదు చేయండి.',
      ],
      preventiveTips: [
        'మీ జిల్లాకు అనుకూలమైన నిరోధక హైబ్రిడ్ విత్తనాలను ఎంచుకోండి.',
        'పంట కోత తర్వాత పొలం అవశేషాలను శుభ్రం చేయండి.',
      ],
    },
  },
  Groundnut: {
    en: {
      condition: 'Tikka Leaf Spot (Early/Late Spot)',
      confidence: 84,
      severity: 'Moderate',
      summary:
        'Circular dark brown to black spots on upper leaf surfaces, sometimes ringed with yellow halos, resemble Tikka disease.',
      nextSteps: [
        'Avoid overhead sprinkler irrigation late in the evening.',
        'Check lower canopy humidity and remove dense weeds.',
        'Speak with your local agricultural advisor regarding appropriate protective fungicide sprays.',
        'Re-inspect after 7 days to confirm whether new spots appear.',
      ],
      preventiveTips: [
        'Practice crop rotation with cereals like sorghum or pearl millet.',
        'Maintain proper phosphorus and potash nutrition.',
      ],
    },
    te: {
      condition: 'టిక్కా ఆకు మచ్చ తెగులు',
      confidence: 84,
      severity: 'మధ్యస్థం',
      summary:
        'ఆకుల పైభాగంలో పసుపు వలయాలతో కూడిన గోధుమ లేదా నలుపు వృత్తాకార మచ్చలు టిక్కా తెగులుకు సరిపోలుతున్నాయి.',
      nextSteps: [
        'సాయంత్రం వేళల్లో స్ప్రింక్లర్ నీటి పారుదలను నివారించండి.',
        'కింది ఆకుల వద్ద తేమ తగ్గడానికి కలుపు తొలగించండి.',
        'తగిన శిలీంద్రనాశని పిచికారీ కోసం స్థానిక వ్యవసాయ సలహాదారుని సంప్రదించండి.',
        'కొత్త మచ్చలు వస్తున్నాయో లేదో 7 రోజుల తర్వాత మళ్లీ పరిశీలించండి.',
      ],
      preventiveTips: [
        'జొన్న లేదా సజ్జ వంటి పంటలతో పంట మార్పిడి చేయండి.',
        'సమతుల్య ఫాస్ఫరస్ మరియు పొటాష్ ఎరువులు అందించండి.',
      ],
    },
  },
  Other: {
    en: {
      condition: 'Possible Fungal Foliage Stress',
      confidence: 65,
      severity: 'Low–Moderate',
      summary:
        'Visual cues suggest mild-to-moderate leaf stress. Because the crop type is general, a closer inspection by a local agronomist is recommended.',
      nextSteps: [
        'Check both sides of affected leaves for insects, mites, or powdery coating.',
        'Avoid excessive irrigation or foliar spraying during peak afternoon heat.',
        'Compare soil moisture at root depth before watering again.',
        'Share a clear close-up photo with your local KVK or extension officer.',
      ],
      preventiveTips: [
        'Keep tools clean and ensure good soil drainage.',
        'Log symptoms with date and rainfall changes for accurate follow-up.',
      ],
    },
    te: {
      condition: 'ఆకులపై శిలీంద్ర ఒత్తిడి (అంచనా)',
      confidence: 65,
      severity: 'తక్కువ–మధ్యస్థం',
      summary:
        'లక్షణాలు స్వల్ప లేదా మధ్యస్థ ఆకు ఒత్తిడిని సూచిస్తున్నాయి. ఇది సాధారణ పంట వర్గం కాబట్టి స్థానిక వ్యవసాయ నిపుణుడిని సంప్రదించడం మంచిది.',
      nextSteps: [
        'ఆకుల రెండు వైపులా పురుగులు లేదా తెల్లని పొర ఉందో పరిశీలించండి.',
        'మధ్యాహ్నం ఎండ ఎక్కువగా ఉన్నప్పుడు పిచికారీ చేయవద్దు.',
        'నీరు పోసే ముందు వేర్ల వద్ద మట్టిలో తేమను పరిశీలించండి.',
        'స్పష్టమైన ఫోటోను స్థానిక KVK లేదా వ్యవసాయ అధికారికి చూపించండి.',
      ],
      preventiveTips: [
        'పనిముట్లను శుభ్రంగా ఉంచి, మట్టిలో నీరు నిల్వ ఉండకుండా చూడండి.',
        'సరైన పర్యవేక్షణ కోసం లక్షణాలను తేదీతో నమోదు చేయండి.',
      ],
    },
  },
}

/**
 * Analyzes crop image and symptom description (mock implementation).
 * Ready to swap with `apiRequest('/api/diagnose', { method: 'POST', body: formData })`.
 */
export async function analyzeCrop({ imageFile, cropType = 'Rice', symptoms = '', language = 'en' }) {
  await simulateDelay(1400)

  if (!imageFile) {
    throw new Error(
      language === 'te'
        ? 'దయచేసి విశ్లేషణ కోసం పంట ఫోటోను అప్‌లోడ్ చేయండి.'
        : 'Please upload a crop image before analyzing.'
    )
  }

  const cropEntry = MOCK_DIAGNOSES[cropType] || MOCK_DIAGNOSES.Other
  const localized = cropEntry[language] || cropEntry.en
  const reportId = `KM-${new Date().getFullYear()}-${String(Math.floor(1000 + Math.random() * 9000))}`

  return {
    id: reportId,
    cropType,
    date: new Date().toISOString().split('T')[0],
    imageName: imageFile.name,
    symptomsProvided: symptoms.trim(),
    condition: localized.condition,
    confidence: localized.confidence,
    severity: localized.severity,
    summary: localized.summary,
    nextSteps: localized.nextSteps,
    preventiveTips: localized.preventiveTips,
    disclaimer:
      language === 'te'
        ? 'ఈ AI ఫలితం ప్రాథమిక మార్గదర్శకత్వం మాత్రమే. ఇది ఖచ్చితమైన నిర్ధారణ కాదు. మందుల పిచికారీ ముందు స్థానిక వ్యవసాయ అధికారిని సంప్రదించండి.'
        : 'AI-generated results are for preliminary guidance only and are not guaranteed diagnoses. Always verify with a qualified agricultural officer before applying treatments.',
  }
}
