import { simulateDelay } from './api'

export const STARTER_QUESTIONS = {
  en: [
    'Why are my rice leaves turning yellow?',
    'How can I control whiteflies in chili naturally?',
    'What is the best watering schedule for tomato?',
    'How to improve soil health after cotton harvest?',
  ],
  te: [
    'నా వరి ఆకులు పసుపు రంగులోకి ఎందుకు మారుతున్నాయి?',
    'మిర్చిలో తెల్లదోమను సహజంగా ఎలా నియంత్రించాలి?',
    'టమాటాకు నీరు పోయడానికి ఉత్తమ సమయం ఏది?',
    'పత్తి కోత తర్వాత భూసారాన్ని ఎలా పెంచాలి?',
  ],
}

const RESPONSES = {
  en: [
    {
      keywords: ['rice', 'paddy', 'yellow'],
      reply:
        'Yellowing rice leaves can result from nitrogen deficiency, poor drainage, or early leaf blast. First check whether older lower leaves are yellowing evenly (often nitrogen) or showing brown spots (fungal stress). Ensure excess water drains properly and consult your local agricultural officer before adding fertilizer or sprays.',
    },
    {
      keywords: ['chili', 'whitefly', 'curl', 'thrips', 'pest'],
      reply:
        'For whiteflies and thrips in chili, install 10–12 yellow and blue sticky traps per acre. Spray neem oil (3–5 ml per liter of water with a little mild soap) early in the morning or late evening. Remove weeds along field bunds to break the pest cycle.',
    },
    {
      keywords: ['tomato', 'water', 'watering', 'blight'],
      reply:
        'Water tomato plants at the base early in the morning rather than on the leaves. Keep soil evenly moist—overwatering causes root stress while dry-wet swings can cause fruit cracking. Mulching around the base helps retain moisture and reduce soil-borne splash.',
    },
    {
      keywords: ['cotton', 'soil', 'health', 'harvest'],
      reply:
        'After cotton harvest, safely remove or shred crop residue to reduce pest carryover. Test your soil before the next crop, apply well-decomposed farmyard manure or compost, and consider rotating with legumes like red gram or green gram to replenish nitrogen naturally.',
    },
  ],
  te: [
    {
      keywords: ['వరి', 'పసుపు', 'ఆకు'],
      reply:
        'వరి ఆకులు పసుపు రంగులోకి మారడానికి నత్రజని లోపం, నీరు ఎక్కువగా నిల్వ ఉండటం లేదా ఆకు తెగులు కారణం కావచ్చు. ముందుగా కింది ఆకులు సమానంగా పసుపుగా ఉన్నాయో లేక గోధుమ మచ్చలు ఉన్నాయో గమనించండి. అదనపు నీటిని బయటకు పంపి, ఎరువులు వేసే ముందు స్థానిక వ్యవసాయ అధికారిని సంప్రదించండి.',
    },
    {
      keywords: ['మిర్చి', 'తెల్లదోమ', 'ముడుత', 'పురుగు'],
      reply:
        'మిర్చిలో తెల్లదోమ మరియు తామర పురుగుల నియంత్రణకు ఎకరానికి 10–12 పసుపు మరియు నీలం జిగురు అట్టలు అమర్చండి. ఉదయం లేదా సాయంత్రం వేప నూనె (లీటరు నీటికి 3–5 మి.లీ.) పిచికారీ చేయండి. పొలం గట్లపై కలుపు మొక్కలను శుభ్రం చేయండి.',
    },
    {
      keywords: ['టమాటా', 'నీరు', 'సమయం'],
      reply:
        'టమాటా మొక్కలకు ఆకులు తడవకుండా ఉదయం వేళలో మొదలు వద్దే నీరు పోయండి. మట్టిలో తేమ సమానంగా ఉండేలా చూసుకోండి. మల్చింగ్ చేయడం వల్ల తేమ నిలుస్తుంది మరియు మట్టి ద్వారా వచ్చే తెగుళ్లు తగ్గుతాయి.',
    },
    {
      keywords: ['పత్తి', 'భూసారం', 'కోత', 'మట్టి'],
      reply:
        'పత్తి కోత తర్వాత పురుగుల నివారణకు పంట అవశేషాలను సురక్షితంగా తొలగించండి. తదుపరి పంట ముందు మట్టి పరీక్ష చేయించుకొని, కుళ్లిన పశువుల ఎరువు వేయండి. కంది లేదా పెసర వంటి పప్పు ధాన్యాలతో పంట మార్పిడి చేయడం భూసారానికి చాలా మంచిది.',
    },
  ],
}

export async function sendChatMessage({ message, language = 'en' }) {
  await simulateDelay(900)
  const lower = (message || '').toLowerCase()
  const pool = RESPONSES[language] || RESPONSES.en

  const matched = pool.find((item) => item.keywords.some((kw) => lower.includes(kw.toLowerCase())))

  if (matched) {
    return {
      id: `msg-${Date.now()}`,
      role: 'assistant',
      text: matched.reply,
      language,
      timestamp: new Date().toISOString(),
    }
  }

  const fallback =
    language === 'te'
      ? `"${message}" గురించి అడిగినందుకు ధన్యవాదాలు. మంచి మార్గదర్శకత్వం కోసం దయచేసి పంట పేరు, వయస్సు, మరియు ఆకులపై కనిపిస్తున్న లక్షణాలను తెలియజేయండి. ఫోటో ఉంటే 'పంట నిర్ధారణ' పేజీలో అప్‌లోడ్ చేసి విశ్లేషించుకోండి. ఈ సలహా ప్రాథమిక మార్గదర్శకత్వం మాత్రమే.`
      : `Thank you for asking about "${message}". For more specific guidance, please share your crop name, growth stage, and any visible leaf or soil symptoms. You can also upload a clear photo on the Diagnose Crop page. Note that AI advice is preliminary guidance only.`

  return {
    id: `msg-${Date.now()}`,
    role: 'assistant',
    text: fallback,
    language,
    timestamp: new Date().toISOString(),
  }
}
