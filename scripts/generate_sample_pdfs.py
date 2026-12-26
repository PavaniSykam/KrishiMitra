"""Generate clearly marked sample agriculture PDFs for local Phase 1 RAG testing.

NOTE: These PDFs are lightweight development/testing samples covering Tomato, Chilli,
and Cotton disease symptoms and general extension management practices. Replace or
supplement them with official ICAR / State Agricultural University (ANGRAU/PJTSAU/TNAU)
PDFs for production deployment.

Usage:
    python scripts/generate_sample_pdfs.py
"""

from __future__ import annotations

import argparse
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

SAMPLE_DOCS: list[dict[str, object]] = [
    {
        "filename": "sample_tomato_disease_guide.pdf",
        "title": "Sample Tomato Disease & Management Guide (Test Fixture)",
        "pages": [
            (
                "Early Blight of Tomato (Alternaria solani)",
                [
                    "SAMPLE TEST DOCUMENT - Replace with official ICAR/SAU publications for production.",
                    "Symptoms: Early blight commonly begins on older lower leaves as small dark brown spots. Spots enlarge into concentric rings resembling a target or bullseye pattern, often surrounded by yellow discoloration (chlorosis). Severely affected leaves turn yellow, dry up, and drop prematurely.",
                    "Growth Stage Risk: Early blight progresses rapidly during humid weather, frequent dew, and during the flowering and fruiting stages when foliage density increases and lower leaves receive less airflow.",
                    "Preventive Measures: Use healthy disease-free seed and seedlings. Follow crop rotation with non-solanaceous crops for 2 to 3 years. Maintain proper plant spacing and stake plants to improve air circulation. Remove and destroy severely infected lower leaves and crop debris after harvest. Avoid overhead sprinkler irrigation late in the day to reduce leaf wetness.",
                    "Management Guidance: Scout plants regularly starting from transplanting. Remove affected lower foliage promptly to limit spore spread. Maintain balanced nutrition and avoid excessive nitrogen. Before applying any fungicide, consult your nearest Krishi Vigyan Kendra (KVK) or local Agricultural Officer for region-approved recommendations and safe waiting periods.",
                ],
            ),
            (
                "Late Blight & Yellow Leaf Curl Overview in Tomato",
                [
                    "Late Blight (Phytophthora infestans): Appears as irregular water-soaked pale green to dark brown lesions on leaves and stems during cool, cloudy, and wet conditions. A delicate white fuzzy growth may appear on the underside of leaves in high humidity.",
                    "Tomato Yellow Leaf Curl Virus (TYLCV): Transmitted by whiteflies (Bemisia tabaci). Symptoms include upward curling of leaf margins, severe yellowing between veins, reduced leaf size, and stunted plant growth with poor fruit set during flowering.",
                    "Preventive Measures for Whitefly-Borne Curl: Raise seedlings under insect-proof nylon net (40-50 mesh). Install yellow sticky traps to monitor whiteflies. Rogue out severely infected young plants early and keep field bunds free of alternate weed hosts.",
                ],
            ),
        ],
    },
    {
        "filename": "sample_chilli_disease_guide.pdf",
        "title": "Sample Chilli Crop Protection Guide (Test Fixture)",
        "pages": [
            (
                "Chilli Leaf Curl Complex & Thrips/Mite Management",
                [
                    "SAMPLE TEST DOCUMENT - Replace with official ICAR/SAU publications for production.",
                    "Symptoms: Leaf curl in chilli causes upward or downward curling, crinkling, puckering, and thickening of young leaves. Upward curling is often associated with thrips (Scirtothrips dorsalis), while downward curling can occur with yellow mites (Polyphagotarsonemus latus) or viral infection.",
                    "Growth Stage Risk: Vegetative and early flowering stages are highly sensitive. Severe curling causes flower drop and reduced fruit size.",
                    "Preventive Measures: Use healthy nursery stock raised under insect-proof nets. Install blue sticky traps for thrips monitoring and yellow sticky traps for whiteflies. Avoid monocropping chilli continuously in the same field. Maintain weed-free borders and balanced fertilization.",
                    "Management Guidance: Monitor tender shoots weekly for sucking pests. Conserve natural predators such as ladybird beetles and lacewings by avoiding unnecessary broad-spectrum sprays. Consult the local Agricultural Officer or KVK specialist for locally recommended integrated pest management options.",
                ],
            ),
            (
                "Chilli Anthracnose / Fruit Rot (Colletotrichum capsici)",
                [
                    "Symptoms: Circular to elongated sunken brown or black lesions appear on ripe and developing chilli fruits, often with concentric rings of dark spore masses during wet weather. Affected pods shrivel and dry prematurely.",
                    "Preventive Measures: Use disease-free seed, ensure good field drainage, and avoid planting too densely. Collect and destroy fallen rotten fruits to reduce inoculum. Rotate chilli with cereals or legumes.",
                ],
            ),
        ],
    },
    {
        "filename": "sample_cotton_disease_guide.pdf",
        "title": "Sample Cotton Pest & Disease Guide (Test Fixture)",
        "pages": [
            (
                "Bacterial Blight & Grey Mildew in Cotton",
                [
                    "SAMPLE TEST DOCUMENT - Replace with official ICAR/SAU publications for production.",
                    "Bacterial Blight (Xanthomonas citri pv. malvacearum): Begins as small water-soaked spots on the underside of leaves that expand into angular brown-to-black lesions bounded by leaf veins. Severe infection causes leaf yellowing and shedding.",
                    "Grey Mildew / Areolate Mildew (Ramularia areola): Produces angular pale translucent spots on the upper leaf surface and a white powdery growth on the lower surface, typically seen in cooler humid spells after flowering.",
                    "Preventive Measures: Select tolerant cotton hybrids recommended for your district. Practice deep summer ploughing and remove old cotton stalks after the final harvest. Avoid excessive nitrogen fertilization and maintain recommended row spacing.",
                    "Management Guidance: Inspect the crop canopy regularly during square formation, flowering, and boll development stages. Remove heavily affected crop residues and consult the local KVK or Agricultural Officer before choosing any chemical treatment.",
                ],
            ),
            (
                "Cotton Pink Bollworm & Whitefly Monitoring",
                [
                    "Pink Bollworm (Pectinophora gossypiella): Larvae bore into flower buds (causing rosette flowers) and developing bolls, damaging lint quality and seeds.",
                    "Preventive Measures: Install pheromone traps starting at flowering to monitor moth activity. Avoid extending the crop duration beyond the recommended season. Destroy leftover stalks and unopened bolls after harvest to break the pest lifecycle.",
                    "Whitefly & Aphid Monitoring: Use yellow sticky traps and inspect the underside of upper and middle leaves for honeydew secretion, yellowing, and sooty mold. Consult extension experts for threshold-based action.",
                ],
            ),
        ],
    },
]


def _write_pdf(output_path: Path, title: str, pages: list[tuple[str, list[str]]]) -> None:
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Heading1"],
        fontSize=15,
        spaceAfter=10,
    )
    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=12,
        spaceAfter=8,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["BodyText"],
        fontSize=10.5,
        leading=15,
        spaceAfter=8,
    )

    doc = SimpleDocTemplate(str(output_path), pagesize=A4, title=title)
    story = [Paragraph(title, title_style), Spacer(1, 8)]
    for idx, (heading, paragraphs) in enumerate(pages):
        if idx > 0:
            story.append(Spacer(1, 18))
        story.append(Paragraph(heading, heading_style))
        for para in paragraphs:
            story.append(Paragraph(para, body_style))
    doc.build(story)


def generate_sample_pdfs(output_dir: Path) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    created: list[Path] = []
    for doc_spec in SAMPLE_DOCS:
        path = output_dir / str(doc_spec["filename"])
        _write_pdf(path, str(doc_spec["title"]), doc_spec["pages"])  # type: ignore[arg-type]
        created.append(path)
    return created


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate sample Phase 1 agriculture PDFs.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "ai_service" / "knowledge_base" / "agriculture",
    )
    args = parser.parse_args()
    created = generate_sample_pdfs(args.output_dir)
    for path in created:
        print(f"Created: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
