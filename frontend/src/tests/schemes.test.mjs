import assert from 'node:assert/strict'
import test from 'node:test'
import {
  SCHEMES_CATALOGUE,
  VERIFIED_OFFICIAL_HOSTS,
  filterSchemes,
  isVerifiedOfficialUrl,
} from '../data/schemesCatalogue.js'

test('all catalogue entries include required EN/TE metadata and verification dates', () => {
  assert.ok(SCHEMES_CATALOGUE.length >= 6)
  for (const s of SCHEMES_CATALOGUE) {
    assert.ok(s.scheme_id)
    assert.ok(s.scheme_name)
    assert.ok(s.description_en && s.description_te)
    assert.ok(s.benefits_en && s.benefits_te)
    assert.ok(s.eligibility_en && s.eligibility_te)
    assert.ok(s.source_authority)
    assert.match(s.last_verified_date, /^\d{4}-\d{2}-\d{2}$/)
  }
})

test('isVerifiedOfficialUrl enforces explicit HTTPS allowlist and rejects unverified domains', () => {
  for (const host of VERIFIED_OFFICIAL_HOSTS) {
    assert.equal(isVerifiedOfficialUrl(`https://${host}`), true)
    assert.equal(isVerifiedOfficialUrl(`http://${host}`), false)
  }
  assert.equal(isVerifiedOfficialUrl('https://random-fake.gov.in'), false)
  assert.equal(isVerifiedOfficialUrl('https://annadathasukhibhava.ap.gov.in'), false)
  assert.equal(isVerifiedOfficialUrl('https://example.com'), false)
  assert.equal(isVerifiedOfficialUrl(null), false)
  assert.equal(isVerifiedOfficialUrl(''), false)
})

test('each enabled scheme URL passes allowlist verification', () => {
  for (const s of SCHEMES_CATALOGUE) {
    if (s.official_info_url) {
      assert.equal(isVerifiedOfficialUrl(s.official_info_url), true, s.scheme_id)
    }
    if (s.official_application_url) {
      assert.equal(isVerifiedOfficialUrl(s.official_application_url), true, s.scheme_id)
    }
  }
})

test('filterSchemes supports search and Central / AP / Telangana filters', () => {
  assert.equal(filterSchemes(SCHEMES_CATALOGUE, { filter: 'central' }).length, 5)
  assert.equal(filterSchemes(SCHEMES_CATALOGUE, { filter: 'andhra_pradesh' }).length, 1)
  assert.equal(filterSchemes(SCHEMES_CATALOGUE, { filter: 'telangana' }).length, 1)

  const kcc = filterSchemes(SCHEMES_CATALOGUE, { search: 'Kisan Credit' })
  assert.equal(kcc.length, 1)
  assert.equal(kcc[0].scheme_id, 'kcc')
  assert.notEqual(kcc[0].official_info_url, kcc[0].official_application_url)

  const teSearch = filterSchemes(SCHEMES_CATALOGUE, { search: 'పంట బీమా' })
  assert.equal(teSearch.length, 1)
  assert.equal(teSearch[0].scheme_id, 'pmfby')
})
