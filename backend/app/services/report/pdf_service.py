from fpdf import FPDF

from app.schemas.phase1 import ReportRequest


def _safe_text(value: str) -> str:
    """Normalize text for core Latin-1 PDF fonts to prevent encoding errors."""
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
    return normalized.encode("latin-1", errors="replace").decode("latin-1")


def _write_section_heading(pdf: FPDF, title: str) -> None:
    pdf.ln(3)
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(28, 94, 52)
    pdf.cell(0, 8, _safe_text(title), new_x="LMARGIN", new_y="NEXT")
    pdf.set_draw_color(200, 220, 205)
    pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
    pdf.ln(2)
    pdf.set_text_color(30, 30, 30)
    pdf.set_font("Helvetica", "", 11)


def _write_bullet_list(pdf: FPDF, items: list[str], empty_message: str) -> None:
    if not items:
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(0, 6, _safe_text(empty_message), new_x="LMARGIN", new_y="NEXT")
        return

    for item in items:
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(0, 6, _safe_text(f"- {item}"), new_x="LMARGIN", new_y="NEXT")


def generate_crop_report_pdf(data: ReportRequest) -> bytes:
    """Generate a downloadable crop advisory PDF report as raw bytes."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Title
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(28, 94, 52)
    pdf.cell(
        0,
        12,
        _safe_text("KrishiMitra - Crop Advisory Report"),
        new_x="LMARGIN",
        new_y="NEXT",
        align="C",
    )
    pdf.ln(2)

    # Crop Info
    _write_section_heading(pdf, "Crop Information")
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(0, 6, _safe_text(f"Crop: {data.crop}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(
        0,
        6,
        _safe_text(f"Growth Stage: {data.growth_stage or 'Not specified'}"),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(
        0,
        6,
        _safe_text(f"Language: {data.language}"),
        new_x="LMARGIN",
        new_y="NEXT",
    )

    # Visible Symptoms
    _write_section_heading(pdf, "Visible Symptoms")
    _write_bullet_list(pdf, data.visible_symptoms, "No visible symptoms recorded.")

    # Possible Diseases
    _write_section_heading(pdf, "Possible Diseases")
    _write_bullet_list(pdf, data.possible_diseases, "No possible diseases identified.")

    # Preventive Advice
    _write_section_heading(pdf, "Preventive Advice")
    _write_bullet_list(pdf, data.preventive_advice, "No preventive advice provided.")

    # Source References
    _write_section_heading(pdf, "Source References")
    _write_bullet_list(pdf, data.sources, "No source references provided.")

    # Disclaimer
    pdf.ln(6)
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", "I", 9)
    pdf.set_text_color(100, 100, 100)
    pdf.multi_cell(
        0,
        5,
        _safe_text(
            "Disclaimer: This advisory report is for informational guidance only. "
            "Please consult a local agricultural officer or agronomist before applying "
            "chemical treatments."
        ),
        new_x="LMARGIN",
        new_y="NEXT",
    )

    return bytes(pdf.output())
