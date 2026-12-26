import re
from pathlib import Path

from fpdf import FPDF

from app.schemas.phase1 import ReportRequest

_TELUGU_CHAR_RE = re.compile(r"[\u0c00-\u0c7f]")
_FONTS_DIR = Path(__file__).resolve().parents[2] / "assets" / "fonts"
_BUNDLED_LATIN_FONT = _FONTS_DIR / "NotoSans-Regular.ttf"
_BUNDLED_TELUGU_FONT = _FONTS_DIR / "NotoSansTelugu-Regular.ttf"
_WINDOWS_GAUTAMI_FONT = Path(r"C:\Windows\Fonts\gautami.ttf")


def _configure_unicode_font(pdf: FPDF) -> tuple[str, bool]:
    """Register Unicode Latin + Telugu fonts when available; return (font_family, unicode_enabled)."""
    if _BUNDLED_LATIN_FONT.exists() and _BUNDLED_TELUGU_FONT.exists():
        pdf.add_font("NotoSans", "", str(_BUNDLED_LATIN_FONT))
        pdf.add_font("NotoSansTelugu", "", str(_BUNDLED_TELUGU_FONT))
        pdf.set_fallback_fonts(["NotoSansTelugu"])
        return "NotoSans", True
    if _WINDOWS_GAUTAMI_FONT.exists():
        pdf.add_font("Gautami", "", str(_WINDOWS_GAUTAMI_FONT))
        return "Gautami", True
    return "Helvetica", False


def _normalize_punctuation(value: str) -> str:
    replacements = {
        "\u2013": "-",
        "\u2014": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2022": "-",
        "\u00a0": " ",
    }
    normalized = value
    for src, target in replacements.items():
        normalized = normalized.replace(src, target)
    return normalized


def _prepare_text(value: str, *, unicode_enabled: bool) -> str:
    """Preserve Unicode Telugu characters when a Telugu font is registered; else Latin-1 safe."""
    normalized = _normalize_punctuation(value)
    if unicode_enabled:
        return normalized
    return normalized.encode("latin-1", errors="replace").decode("latin-1")


def _contains_telugu(data: ReportRequest) -> bool:
    fields = [
        data.crop,
        data.growth_stage or "",
        *data.visible_symptoms,
        *data.possible_diseases,
        *data.preventive_advice,
        *data.sources,
    ]
    return any(_TELUGU_CHAR_RE.search(item) for item in fields if item)


def _write_section_heading(
    pdf: FPDF,
    title: str,
    *,
    font_family: str,
    unicode_enabled: bool,
) -> None:
    pdf.ln(3)
    pdf.set_x(pdf.l_margin)
    heading_style = "" if unicode_enabled else "B"
    pdf.set_font(font_family, heading_style, 13 if unicode_enabled else 12)
    pdf.set_text_color(28, 94, 52)
    pdf.cell(
        0,
        8,
        _prepare_text(title, unicode_enabled=unicode_enabled),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.set_draw_color(200, 220, 205)
    pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
    pdf.ln(2)
    pdf.set_text_color(30, 30, 30)
    pdf.set_font(font_family, "", 11)


def _write_bullet_list(
    pdf: FPDF,
    items: list[str],
    empty_message: str,
    *,
    unicode_enabled: bool,
) -> None:
    if not items:
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(
            0,
            6,
            _prepare_text(empty_message, unicode_enabled=unicode_enabled),
            new_x="LMARGIN",
            new_y="NEXT",
        )
        return

    for item in items:
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(
            0,
            6,
            _prepare_text(f"- {item}", unicode_enabled=unicode_enabled),
            new_x="LMARGIN",
            new_y="NEXT",
        )


def generate_crop_report_pdf(data: ReportRequest) -> bytes:
    """Generate a downloadable crop advisory PDF report as raw bytes."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)

    is_te = data.language.strip().lower().startswith("te")
    needs_telugu = is_te or _contains_telugu(data)
    font_family, unicode_enabled = (
        _configure_unicode_font(pdf) if needs_telugu else ("Helvetica", False)
    )
    use_te_labels = is_te and unicode_enabled

    pdf.add_page()

    # Title
    pdf.set_font(font_family, "" if unicode_enabled else "B", 18)
    pdf.set_text_color(28, 94, 52)
    title = (
        "KrishiMitra - పంట సలహా నివేదిక"
        if use_te_labels
        else "KrishiMitra - Crop Advisory Report"
    )
    pdf.cell(
        0,
        12,
        _prepare_text(title, unicode_enabled=unicode_enabled),
        new_x="LMARGIN",
        new_y="NEXT",
        align="C",
    )
    pdf.ln(2)

    # Crop Info
    crop_info_heading = "పంట వివరాలు" if use_te_labels else "Crop Information"
    crop_label = "పంట" if use_te_labels else "Crop"
    stage_label = "పెరుగుదల దశ" if use_te_labels else "Growth Stage"
    lang_label = "భాష" if use_te_labels else "Language"
    not_specified = "పేర్కొనబడలేదు" if use_te_labels else "Not specified"

    _write_section_heading(
        pdf,
        crop_info_heading,
        font_family=font_family,
        unicode_enabled=unicode_enabled,
    )
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(
        0,
        6,
        _prepare_text(f"{crop_label}: {data.crop}", unicode_enabled=unicode_enabled),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(
        0,
        6,
        _prepare_text(
            f"{stage_label}: {data.growth_stage or not_specified}",
            unicode_enabled=unicode_enabled,
        ),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(
        0,
        6,
        _prepare_text(f"{lang_label}: {data.language}", unicode_enabled=unicode_enabled),
        new_x="LMARGIN",
        new_y="NEXT",
    )

    # Visible Symptoms
    _write_section_heading(
        pdf,
        "కనిపించే లక్షణాలు" if use_te_labels else "Visible Symptoms",
        font_family=font_family,
        unicode_enabled=unicode_enabled,
    )
    _write_bullet_list(
        pdf,
        data.visible_symptoms,
        "లక్షణాలు నమోదు చేయబడలేదు." if use_te_labels else "No visible symptoms recorded.",
        unicode_enabled=unicode_enabled,
    )

    # Possible Diseases
    _write_section_heading(
        pdf,
        "అనుమానిత వ్యాధులు" if use_te_labels else "Possible Diseases",
        font_family=font_family,
        unicode_enabled=unicode_enabled,
    )
    _write_bullet_list(
        pdf,
        data.possible_diseases,
        "వ్యాధులు గుర్తించబడలేదు." if use_te_labels else "No possible diseases identified.",
        unicode_enabled=unicode_enabled,
    )

    # Preventive Advice
    _write_section_heading(
        pdf,
        "నివారణ సలహాలు మరియు విశ్లేషణ" if use_te_labels else "Preventive Advice",
        font_family=font_family,
        unicode_enabled=unicode_enabled,
    )
    _write_bullet_list(
        pdf,
        data.preventive_advice,
        "నివారణ సలహాలు ఇవ్వబడలేదు." if use_te_labels else "No preventive advice provided.",
        unicode_enabled=unicode_enabled,
    )

    # Source References
    _write_section_heading(
        pdf,
        "ఆధార పత్రాలు" if use_te_labels else "Source References",
        font_family=font_family,
        unicode_enabled=unicode_enabled,
    )
    _write_bullet_list(
        pdf,
        data.sources,
        "ఆధార పత్రాలు ఇవ్వబడలేదు." if use_te_labels else "No source references provided.",
        unicode_enabled=unicode_enabled,
    )

    # Disclaimer
    pdf.ln(6)
    pdf.set_x(pdf.l_margin)
    pdf.set_font(font_family, "" if unicode_enabled else "I", 9)
    pdf.set_text_color(100, 100, 100)
    disclaimer_text = (
        "గమనిక: ఈ సలహా నివేదిక ప్రాథమిక సమాచారం కోసం మాత్రమే. రసాయన మందులు వాడే ముందు "
        "దయచేసి స్థానిక వ్యవసాయ అధికారిని లేదా KVK నిపుణులను సంప్రదించండి."
        if use_te_labels
        else (
            "Disclaimer: This advisory report is for informational guidance only. "
            "Please consult a local agricultural officer or agronomist before applying "
            "chemical treatments."
        )
    )
    pdf.multi_cell(
        0,
        5,
        _prepare_text(disclaimer_text, unicode_enabled=unicode_enabled),
        new_x="LMARGIN",
        new_y="NEXT",
    )

    return bytes(pdf.output())
