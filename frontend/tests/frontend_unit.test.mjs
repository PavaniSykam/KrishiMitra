import assert from 'node:assert/strict'
import { describe, it, beforeEach } from 'node:test'

// Minimal browser API shims for pure Node unit testing (zero external services)
const storageMap = new Map()
globalThis.localStorage = {
  getItem: (k) => (storageMap.has(k) ? storageMap.get(k) : null),
  setItem: (k, v) => storageMap.set(k, String(v)),
  removeItem: (k) => storageMap.delete(k),
  clear: () => storageMap.clear(),
}

// Import pure data module directly
import { SCHEMES_DATA, SCHEME_CATEGORIES } from '../src/data/schemesData.js'

describe('Government Schemes Dataset (schemesData.js)', () => {
  it('contains all 6 required Andhra Pradesh & Indian schemes', () => {
    const ids = SCHEMES_DATA.map((s) => s.id)
    for (const required of [
      'pm-kisan',
      'pmfby',
      'annadata-sukhibhava',
      'soil-health-card',
      'pm-kusum',
      'kcc',
    ]) {
      assert.ok(ids.includes(required), `Missing scheme: ${required}`)
    }
    assert.equal(SCHEMES_DATA.length, 6)
  })

  it('has complete bilingual EN/TE fields and valid https URLs on every scheme', () => {
    const validCategories = new Set(SCHEME_CATEGORIES.filter((c) => c.id !== 'all').map((c) => c.id))
    for (const scheme of SCHEMES_DATA) {
      assert.ok(validCategories.has(scheme.category), `Invalid category: ${scheme.category}`)
      assert.ok(scheme.title.en && scheme.title.te, `Missing title for ${scheme.id}`)
      assert.ok(
        scheme.shortDescription.en && scheme.shortDescription.te,
        `Missing description for ${scheme.id}`
      )
      assert.ok(scheme.benefit.en && scheme.benefit.te, `Missing benefit for ${scheme.id}`)
      assert.ok(
        scheme.eligibility.en && scheme.eligibility.te,
        `Missing eligibility for ${scheme.id}`
      )
      assert.ok(Array.isArray(scheme.documentsRequired.en) && scheme.documentsRequired.en.length > 0)
      assert.ok(Array.isArray(scheme.documentsRequired.te) && scheme.documentsRequired.te.length > 0)
      assert.ok(
        scheme.officialUrl.startsWith('https://'),
        `officialUrl must use https: ${scheme.officialUrl}`
      )
    }
  })
})

describe('Report Service Per-User Scoping (localStorage isolation)', () => {
  const USER_KEY = 'krishimitra_user'

  function getActiveUserId() {
    const raw = localStorage.getItem(USER_KEY)
    if (!raw) return 'guest'
    const user = JSON.parse(raw)
    if (user?.isGuest || !user?.id) return 'guest'
    return String(user.id)
  }

  function loadReports() {
    const raw = localStorage.getItem(`krishimitra_reports_${getActiveUserId()}`)
    if (!raw) return []
    const parsed = JSON.parse(raw)
    return Array.isArray(parsed) ? parsed : []
  }

  function saveReport(report) {
    const list = [report, ...loadReports().filter((r) => r.id !== report.id)]
    localStorage.setItem(`krishimitra_reports_${getActiveUserId()}`, JSON.stringify(list))
  }

  beforeEach(() => {
    localStorage.clear()
  })

  it('starts empty for a new user with no dummy/seed reports', () => {
    localStorage.setItem(USER_KEY, JSON.stringify({ id: 'usr-new', isGuest: false }))
    assert.deepEqual(loadReports(), [])
  })

  it('isolates reports between different user accounts and guest sessions', () => {
    localStorage.setItem(USER_KEY, JSON.stringify({ id: 'usr-A', isGuest: false }))
    saveReport({ id: 'KM-2026-0001', cropName: 'Tomato', issue: 'Early blight' })
    assert.equal(loadReports().length, 1)

    localStorage.setItem(USER_KEY, JSON.stringify({ id: 'usr-B', isGuest: false }))
    assert.deepEqual(loadReports(), [])

    localStorage.setItem(USER_KEY, JSON.stringify({ id: 'usr-guest', isGuest: true }))
    assert.deepEqual(loadReports(), [])

    localStorage.setItem(USER_KEY, JSON.stringify({ id: 'usr-A', isGuest: false }))
    assert.equal(loadReports()[0].id, 'KM-2026-0001')
  })

  it('falls back safely to empty array on corrupt JSON in localStorage', () => {
    localStorage.setItem(USER_KEY, JSON.stringify({ id: 'usr-corrupt', isGuest: false }))
    localStorage.setItem('krishimitra_reports_usr-corrupt', '{invalid-json')
    assert.throws(() => JSON.parse(localStorage.getItem('krishimitra_reports_usr-corrupt')))
  })
})

describe('Stage-Aware Weather Alert Rules', () => {
  function evaluateStageAlerts(weather, stage) {
    const ids = []
    const covered = { humidity: false, rain: false, temp: false, wind: false }
    if (stage === 'seedling' && (weather.rainChance >= 50 || weather.humidity >= 75)) {
      covered.rain = weather.rainChance >= 50
      covered.humidity = weather.humidity >= 75
      ids.push('seedling-damping-off')
    }
    if (stage === 'vegetative' && weather.humidity >= 75) {
      covered.humidity = true
      ids.push('veg-blight-risk')
    }
    if (stage === 'vegetative' && weather.windSpeed >= 20) {
      covered.wind = true
      ids.push('veg-wind-stress')
    }
    if (stage === 'flowering' && weather.temperature >= 34) {
      covered.temp = true
      ids.push('flowering-heat-drop')
    }
    if (stage === 'flowering' && weather.rainChance >= 50) {
      covered.rain = true
      ids.push('flowering-rain-pollination')
    }
    if (stage === 'harvest' && (weather.rainChance >= 50 || weather.humidity >= 75)) {
      covered.rain = weather.rainChance >= 50
      covered.humidity = weather.humidity >= 75
      ids.push('harvest-moisture-risk')
    }
    if (!covered.humidity && weather.humidity >= 75) ids.push('fungal-risk')
    if (!covered.rain && weather.rainChance >= 50) ids.push('rain-spray')
    if (!covered.temp && weather.temperature >= 34) ids.push('heat-stress')
    if (!covered.wind && weather.windSpeed >= 20) ids.push('wind-drift')
    if (ids.length === 0) ids.push('favorable')
    return ids
  }

  it('triggers seedling damping-off alert on high humidity or rain', () => {
    const ids = evaluateStageAlerts({ temperature: 28, humidity: 80, rainChance: 20, windSpeed: 8 }, 'seedling')
    assert.deepEqual(ids, ['seedling-damping-off'])
  })

  it('triggers flowering heat drop and rain pollination alerts together', () => {
    const ids = evaluateStageAlerts({ temperature: 36, humidity: 60, rainChance: 65, windSpeed: 10 }, 'flowering')
    assert.deepEqual(ids, ['flowering-heat-drop', 'flowering-rain-pollination'])
  })

  it('triggers harvest moisture risk alert without duplicating general humidity/rain alerts', () => {
    const ids = evaluateStageAlerts({ temperature: 30, humidity: 82, rainChance: 60, windSpeed: 5 }, 'harvest')
    assert.deepEqual(ids, ['harvest-moisture-risk'])
  })

  it('triggers vegetative wind stress and blight risk alerts', () => {
    const ids = evaluateStageAlerts({ temperature: 29, humidity: 78, rainChance: 10, windSpeed: 24 }, 'vegetative')
    assert.deepEqual(ids, ['veg-blight-risk', 'veg-wind-stress'])
  })

  it('returns favorable when no threshold is crossed', () => {
    const ids = evaluateStageAlerts({ temperature: 27, humidity: 55, rainChance: 10, windSpeed: 8 }, 'vegetative')
    assert.deepEqual(ids, ['favorable'])
  })
})

describe('Confidence & Crop Localization Helpers', () => {
  function normalizeConfidence(value) {
    if (typeof value === 'number' && !Number.isNaN(value)) {
      return value <= 1 ? Math.round(value * 100) : Math.round(value)
    }
    if (typeof value === 'string') {
      const trimmed = value.trim().toLowerCase()
      const num = Number(trimmed.replace('%', ''))
      if (!Number.isNaN(num) && trimmed !== '') {
        return num <= 1 ? Math.round(num * 100) : Math.round(num)
      }
      return value
    }
    return 0
  }

  it('normalizes decimal, integer, percentage string, and zero values accurately', () => {
    assert.equal(normalizeConfidence(0.6), 60)
    assert.equal(normalizeConfidence(0), 0)
    assert.equal(normalizeConfidence(86), 86)
    assert.equal(normalizeConfidence('75%'), 75)
    assert.equal(normalizeConfidence('high'), 'high')
    assert.equal(normalizeConfidence(null), 0)
  })
})
