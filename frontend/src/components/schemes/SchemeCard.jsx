import { ExternalLink, Landmark, ShieldCheck } from 'lucide-react'
import { useLanguage } from '../../contexts/languageUtils'
import { isVerifiedOfficialUrl } from '../../data/schemesCatalogue'

export default function SchemeCard({ scheme }) {
  const { language, t } = useLanguage()
  const isTe = language === 'te'

  const description = isTe ? scheme.description_te : scheme.description_en
  const eligibility = isTe ? scheme.eligibility_te : scheme.eligibility_en
  const benefits = isTe ? scheme.benefits_te : scheme.benefits_en
  const portalNote = isTe ? scheme.portal_note_te : scheme.portal_note_en

  const infoValid = isVerifiedOfficialUrl(scheme.official_info_url)
  const applyValid = isVerifiedOfficialUrl(scheme.official_application_url)
  const sameUrl =
    infoValid &&
    applyValid &&
    scheme.official_info_url.trim() === scheme.official_application_url.trim()

  const badgeLabel =
    scheme.category === 'central'
      ? t.schemes.badgeCentral
      : scheme.state === 'andhra_pradesh'
        ? t.schemes.badgeAP
        : t.schemes.badgeTG

  return (
    <article className="flex flex-col justify-between rounded-2xl border border-[#E6E2D3] bg-white p-5 sm:p-6 shadow-xs hover:border-[#C5BEA5] transition-colors">
      <div>
        <div className="flex flex-wrap items-start justify-between gap-2">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-[#E9F2EC] px-3 py-1 text-xs font-semibold text-[#1B4332]">
            <Landmark className="h-3.5 w-3.5" />
            {badgeLabel}
          </span>
          <span className="inline-flex items-center gap-1 text-xs text-gray-500">
            <ShieldCheck className="h-3.5 w-3.5 text-[#2D6A4F]" />
            {t.schemes.verifiedOn}: {scheme.last_verified_date}
          </span>
        </div>

        <h2 className="mt-3 text-lg font-bold text-[#1C241E] leading-snug">
          {scheme.scheme_name}
        </h2>

        <p className="mt-2 text-sm text-gray-700 leading-relaxed">{description}</p>

        <dl className="mt-4 space-y-2.5 text-sm">
          <div className="rounded-xl bg-[#F8F6EE] px-3.5 py-2.5 border border-[#E6E2D3]/70">
            <dt className="text-xs font-semibold uppercase tracking-wide text-[#1B4332]">
              {t.schemes.eligibilityLabel}
            </dt>
            <dd className="mt-0.5 text-gray-700 leading-relaxed">{eligibility}</dd>
          </div>
          <div className="rounded-xl bg-[#F8F6EE] px-3.5 py-2.5 border border-[#E6E2D3]/70">
            <dt className="text-xs font-semibold uppercase tracking-wide text-[#1B4332]">
              {t.schemes.benefitsLabel}
            </dt>
            <dd className="mt-0.5 text-gray-700 leading-relaxed">{benefits}</dd>
          </div>
        </dl>

        <p className="mt-3 text-xs text-gray-500">
          <span className="font-medium text-gray-600">{t.schemes.authorityLabel}:</span>{' '}
          {scheme.source_authority}
        </p>
      </div>

      <div className="mt-5 pt-4 border-t border-[#E6E2D3]/70 flex flex-wrap gap-2.5">
        {sameUrl && (
          <a
            href={scheme.official_application_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#1B4332] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#143326] transition-colors"
          >
            <span>{t.schemes.visitOfficial}</span>
            <ExternalLink className="h-4 w-4" />
          </a>
        )}

        {!sameUrl && applyValid && (
          <a
            href={scheme.official_application_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#1B4332] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#143326] transition-colors"
          >
            <span>{t.schemes.applyOfficial}</span>
            <ExternalLink className="h-4 w-4" />
          </a>
        )}

        {!sameUrl && infoValid && (
          <a
            href={scheme.official_info_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center justify-center gap-2 rounded-xl border border-[#1B4332] bg-white px-4 py-2.5 text-sm font-semibold text-[#1B4332] hover:bg-[#E9F2EC] transition-colors"
          >
            <span>{t.schemes.officialInfo}</span>
            <ExternalLink className="h-4 w-4" />
          </a>
        )}

        {!infoValid && !applyValid && (
          <div className="w-full rounded-xl bg-[#FEF6E0] border border-[#D97706]/40 px-3.5 py-2.5 text-xs text-amber-900">
            {portalNote || t.schemes.unverifiedNote}
          </div>
        )}
      </div>
    </article>
  )
}
