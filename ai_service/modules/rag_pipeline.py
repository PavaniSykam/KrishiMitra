"""Module 3: Document-Grounded RAG Pipeline (Phase 1 — Agriculture Knowledge Base).

Pipeline stages:
1. PDF text extraction (`pypdf`) from `ai_service/knowledge_base/agriculture/`
2. Paragraph- & sentence-aware overlapping chunking
3. Lightweight TF-IDF vectorization (word + char_wb union with Telugu↔English query bridge)
4. FAISS `IndexFlatIP` indexing, persistence to `ai_service/index_store/`, and top-k retrieval
5. Strictly grounded advisory generation using Groq `openai/gpt-oss-20b` with verified citations
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

import faiss  # type: ignore[import-not-found]  # Imported early to avoid Windows DLL init conflicts after Pillow/NumPy
import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion

from ..config import (
    DEFAULT_ASSESSMENT_DISCLAIMER_EN,
    DEFAULT_ASSESSMENT_DISCLAIMER_TE,
    DEFAULT_EXPERT_NOTE_EN,
    DEFAULT_EXPERT_NOTE_TE,
    Settings,
    get_settings,
)
from ..groq_client import GroqClientWrapper, extract_json_object
from ..language import (
    detect_crop,
    detect_language,
    expand_bilingual_query,
    language_display_name,
    normalize_crop,
    normalize_language,
)
from ..observability import ObservabilityClient
from ..schemas import Citation, DocumentChunk, RAGAdvisoryResponse, RetrievedChunk

logger = logging.getLogger(__name__)

_MULTI_SPACE_RE = re.compile(r"[ \t]+")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?।])\s+")
_UNICODE_TOKEN_PATTERN = r"(?u)\b\w[\w\u0C00-\u0C7F]*\b|[\u0C00-\u0C7F]+"

_RAG_MAX_COMPLETION_TOKENS = 4096

_RAG_SYSTEM_PROMPT = """You are KrishiMitra's strictly document-grounded agricultural advisory assistant.
You must answer the farmer's question using ONLY the provided reference excerpts labeled [S1], [S2], etc.

STRICT GROUNDING RULES (ZERO HALLUCINATION):
1. Do NOT invent, assume, extrapolate, or add ANY fungicide, pesticide, chemical name, dosage, concentration, application quantity, water volume, interval, spray schedule, variety, or treatment that is NOT verbatim present in a directly relevant cited excerpt.
2. Ignore unrelated pest sections inside an excerpt (for example, do NOT cite or apply fruit-borer sprays to an early-blight question). Never complete a truncated sentence from memory or invent the purpose/mechanism of a practice not stated in the excerpts.
3. If the excerpts do not contain clear, directly relevant treatment instructions for the farmer's specific disease/question, explicitly state that the available official documents do not provide sufficient treatment evidence, leave unsupported advice lists empty, and recommend consulting a KVK or Agricultural Officer.
4. Cite ONLY valid, directly relevant source IDs from the provided excerpts (e.g., ["S1", "S2"]). Never invent new IDs. Never cite a generic table header or unrelated pest chunk as proof of a treatment.
5. Set `expert_consultation_needed` to `true` whenever evidence is incomplete OR whenever any chemical/pesticide/fungicide treatment is mentioned.
6. Keep responses concise and farmer-friendly (2-4 short sentences in `explanation`; up to 4 brief bullets each in `preventive_advice` and `management_advice`) so the complete JSON fits cleanly.
7. Output ONLY a valid JSON object matching this exact schema:
{
  "explanation": "Simple farmer-friendly explanation grounded ONLY in the excerpts",
  "preventive_advice": ["Preventive step explicitly present in cited excerpts"],
  "management_advice": ["Management step explicitly present in cited excerpts"],
  "cited_source_ids": ["S1"],
  "expert_consultation_needed": true,
  "expert_consultation_note": "When to consult KVK / local Agricultural Officer"
}
8. Write ALL user-facing JSON values (`explanation`, `preventive_advice`, `management_advice`, `expert_consultation_note`) strictly in the requested output language. When the requested language is Telugu, write naturally in **Telugu script (తెలుగు)**, NOT English (keep JSON keys and source IDs exact).
"""

# Disease / pest focus phrases (with Telugu synonyms) used for on-topic relevance checks.
_FOCUS_TOPICS: dict[str, tuple[str, ...]] = {
    "early blight": ("early blight", "target leaf spot", "alternaria solani", "ముందస్తు ఎండు తెగులు"),
    "late blight": ("late blight", "phytophthora infestans", "ఆలస్యపు ఎండు తెగులు"),
    "leaf curl": ("leaf curl", "leaf-curl", "tolcv", "ylcv", "ఆకు ముడత"),
    "leaf mold": ("leaf mold", "leaf mould"),
    "bacterial wilt": ("bacterial wilt",),
    "fusarium wilt": ("fusarium wilt",),
    "anthracnose": ("anthracnose", "die-back", "dieback", "fruit rot", "కాయ కుళ్ళు"),
    "powdery mildew": ("powdery mildew", "బూడిద తెగులు"),
    "grey mildew": ("grey mildew", "gray mildew", "areolate mildew"),
    "bacterial blight": ("bacterial blight",),
    "pink bollworm": ("pink bollworm", "pectinophora gossypiella", "గులాబీ రంగు పురుగు"),
    "fruit borer": ("fruit borer", "helicoverpa armigera"),
    "thrips": ("thrips", "thrip", "scirtothrips dorsalis", "తామర పురుగులు"),
    "whitefly": ("whitefly", "white fly", "bemisia tabaci", "తెల్లదోమ"),
    "aphids": ("aphid", "aphids", "పేనుబంక"),
    "mite": ("mite", "mites", "polyphagotarsonemus latus"),
    "leaf miner": ("leaf miner", "serpentine leaf miner", "liriomyza trifolii"),
}

_CHEMICAL_NAMES = (
    "endosulfan", "spinosad", "chlorothalonil", "mancozeb", "captan",
    "carbendazim", "azoxystrobin", "tebuconazole", "hexaconazole",
    "copper oxychloride", "imidacloprid", "monocrotophos", "acephate",
    "profenofos", "cypermethrin", "lambda-cyhalothrin", "thiamethoxam",
    "propiconazole", "metalaxyl", "dimethomorph", "ramon",
    "azadirachtin", "potassium nitrate", "dap", "neem",
)

_CHEMICAL_DOSAGE_RE = re.compile(
    r"(?:\b\d+(?:\.\d+)?\s*(?:%|ppm|lakhs?|kg|g|gm|ml|l|litre|liter|litres|liters)\s*(?:a\.?i\.?)?\s*(?:/\s*(?:ha|l|litre|liter|acre)|\bha\^?-?1\b|\bha⁻¹\b)?)"
    r"|(?:\b\d+(?:\.\d+)?\s*(?:/\s*ha\b|ha\^?-?1\b|ha⁻¹\b))"
    r"|(?:\brepeat\s+after\s+\d+\s+days?\b)"
    r"|(?:\bevery\s+\d+\s+days?\b)"
    r"|(?:\b\d+\s*(?:-\s*\d+)?\s*l(?:itres?|iters?)?\s+of\s+water\b)",
    re.IGNORECASE,
)


def _normalize_whitespace(text: str) -> str:
    normalized = (text or "").replace("\u202f", " ").replace("\xa0", " ")
    return re.sub(r"\s+", " ", normalized).strip().lower()


def _canonicalize_rate(text: str) -> str:
    """Normalize equivalent rate notations (e.g. '40 ha⁻¹' == '40/ha') for evidence matching."""
    norm = _normalize_whitespace(text)
    norm = norm.replace("ha⁻¹", "/ha").replace("ha^-1", "/ha").replace("ha-1", "/ha")
    return re.sub(r"\s*/\s*", "/", norm).replace(" ", "")


def _extract_query_focus_topics(query: str) -> list[str]:
    """Identify specific disease/pest topics named in an English or Telugu query."""
    lowered = _normalize_whitespace(query)
    matched: list[str] = []
    for canonical, aliases in _FOCUS_TOPICS.items():
        if any(alias in lowered for alias in aliases):
            matched.append(canonical)
    return matched


def _is_table_header_stub(text: str) -> bool:
    """Detect chunks that are primarily registration/table headers without actionable guidance."""
    norm = _normalize_whitespace(text)
    if "table 3:" in norm and "publisher:" in norm:
        return True
    if "list of label claim pesticides" in norm and "against" in norm and len(norm) < 1200:
        return True
    return False


def _is_chunk_on_topic(text: str, focus_topics: list[str]) -> bool:
    """Return True when a chunk meaningfully supports the query's specific disease/pest topic."""
    if not focus_topics:
        return True
    norm = _normalize_whitespace(text)
    if _is_table_header_stub(norm):
        return False

    # Check whether any requested focus topic is present in the chunk.
    focus_hits = 0
    for topic in focus_topics:
        for alias in _FOCUS_TOPICS.get(topic, (topic,)):
            if alias in norm:
                focus_hits += norm.count(alias)
    if focus_hits == 0:
        return False

    # Reject chunks dominated by unrelated pest spray/management instructions
    # (e.g., tomato fruit-borer ETL sprays mentioning blight only at the end).
    # Note: sucking-pest vectors (whitefly, thrips, mite) are legitimate causes of leaf curl.
    associated_vectors: dict[str, set[str]] = {
        "leaf curl": {"thrips", "whitefly", "mite"},
    }
    allowed_related = set(focus_topics)
    for topic in focus_topics:
        allowed_related.update(associated_vectors.get(topic, set()))
    unrelated_pest_topics = [
        t
        for t in ("fruit borer", "pink bollworm", "leaf miner", "thrips", "whitefly", "mite")
        if t not in allowed_related
    ]
    unrelated_hits = 0
    for topic in unrelated_pest_topics:
        for alias in _FOCUS_TOPICS.get(topic, (topic,)):
            unrelated_hits += norm.count(alias)
    if "borer" in norm and "fruit borer" not in focus_topics and "pink bollworm" not in focus_topics:
        unrelated_hits += norm.count("borer")

    # If unrelated pest terms heavily outweigh focus topic mentions and the chunk prescribes
    # unrelated chemical/ETL sprays, exclude it from being treated as on-topic evidence.
    if unrelated_hits >= 2 and unrelated_hits >= focus_hits * 2:
        return False
    if "etl" in norm and "borer" in norm and "fruit borer" not in focus_topics:
        return False
    return True


def _extract_chemical_terms(text: str) -> set[str]:
    norm = _normalize_whitespace(text)
    return {chem for chem in _CHEMICAL_NAMES if re.search(rf"\b{re.escape(chem)}\b", norm)}


def _extract_dosage_tokens(text: str) -> set[str]:
    return {re.sub(r"\s+", " ", m.group(0).strip().lower()) for m in _CHEMICAL_DOSAGE_RE.finditer(text or "")}


def _contains_chemical_or_dosage(texts: Iterable[str]) -> bool:
    for item in texts:
        if _extract_chemical_terms(item) or _extract_dosage_tokens(item):
            return True
    return False


_TE_INSUFFICIENT_RE = re.compile(
    r"(?:సూచనలు|సమాచారం|ఆధారాలు|వివరాలు)"
    r"(?:\s+(?:ఇందులో|అందులో|పత్రాలలో|పత్రాల్లో|అందుబాటులో|లభ్యం|స్పష్టంగా))?"
    r"\s*(?:లేవు|లేదు|కనుగొనబడలేదు)"
)


def _is_insufficient_evidence_explanation(text: str) -> bool:
    """Detect when the model explicitly states official excerpts do not answer the query."""
    norm = _normalize_whitespace(text)
    if not norm:
        return False
    markers = (
        "do not provide sufficient",
        "do not contain",
        "not covered in the",
        "insufficient information",
        "insufficient evidence",
        "no specific treatment",
        "no clear instructions",
        "చికిత్సా సూచనలు అధికారిక పత్రాల్లో లేవు",
        "స్పష్టమైన సూచనలు లేవు",
        "ప్రత్యేక చికిత్స సూచనలు లేవు",
        "చికిత్స సూచనలు లేవు",
        "చికిత్సా సూచనలు లేవు",
        "అధికారిక పత్రాల్లో లేవు",
        "సమాచారం అందుబాటులో లేదు",
        "తగిన ఆధారాలు లేవు",
        "సహాయం చేయలేము",
        "నిర్ధారిత సమాచారం కనుగొనబడలేదు",
    )
    return any(marker in norm for marker in markers) or bool(_TE_INSUFFICIENT_RE.search(norm))


def _is_statement_supported(statement: str, evidence_text: str) -> bool:
    """Reject statements containing chemical names or dosages absent from cited excerpts."""
    ev_norm = _normalize_whitespace(evidence_text)
    ev_compact = _canonicalize_rate(ev_norm)
    cited_chems = _extract_chemical_terms(ev_norm)
    stmt_chems = _extract_chemical_terms(statement)
    if stmt_chems and not stmt_chems.issubset(cited_chems):
        return False

    stmt_dosages = _extract_dosage_tokens(statement)
    for token in stmt_dosages:
        token_compact = _canonicalize_rate(token)
        # Require numeric boundary so e.g. '5 lakhs/ha' never matches '1.5 lakhs/ha'
        pattern = rf"(?<![\d.]){re.escape(token_compact)}(?!\d)"
        if not re.search(pattern, ev_compact):
            return False
    return True


# ---------------------------------------------------------------------------
# 1. PDF Extraction
# ---------------------------------------------------------------------------


@dataclass
class ExtractedPage:
    """Text extracted from a single PDF page with provenance metadata."""

    text: str
    source_file: str
    source_title: str
    page_number: int
    knowledge_base: str = "agriculture"
    metadata: dict[str, Any] = field(default_factory=dict)


def clean_extracted_text(text: str) -> str:
    """Normalize whitespace and line breaks while preserving paragraph boundaries."""
    if not text:
        return ""
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
    lines = [_MULTI_SPACE_RE.sub(" ", line).strip() for line in text.split("\n")]
    normalized = "\n".join(lines)
    return _MULTI_NEWLINE_RE.sub("\n\n", normalized).strip()


def _humanize_filename(path: Path) -> str:
    return path.stem.replace("_", " ").replace("-", " ").strip().title()


def _load_sources_manifest(root: Path) -> dict[str, dict[str, Any]]:
    """Load optional verified `sources.json` provenance manifest keyed by rel path & filename."""
    manifest_path = root / "sources.json"
    if not manifest_path.exists():
        return {}
    raw = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        return {}
    lookup: dict[str, dict[str, Any]] = {}
    for entry in raw:
        if not isinstance(entry, dict) or not entry.get("filename"):
            continue
        rel_key = str(entry["filename"]).replace("\\", "/").strip().lower()
        lookup[rel_key] = entry
        lookup[Path(rel_key).name] = entry
    return lookup


def extract_pages_from_pdf(
    pdf_path: str | Path,
    *,
    knowledge_base: str = "agriculture",
    crop: str | None = None,
    source_meta: dict[str, Any] | None = None,
) -> list[ExtractedPage]:
    """Extract cleaned text page-by-page from a single PDF document."""
    from pypdf import PdfReader  # type: ignore[import-not-found]

    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF file not found: {path}")

    meta_crop = source_meta.get("crop") if source_meta else None
    resolved_crop = normalize_crop(crop or (str(meta_crop) if meta_crop else None)) or "general"
    reader = PdfReader(str(path))
    pdf_meta_title = ""
    if reader.metadata and getattr(reader.metadata, "title", None):
        pdf_meta_title = str(reader.metadata.title).strip()
    verified_title = str(source_meta.get("title") or "").strip() if source_meta else ""
    source_title = verified_title or pdf_meta_title or _humanize_filename(path)

    page_meta: dict[str, Any] = {"source_path": str(path), "crop": resolved_crop}
    if source_meta:
        for field_name in ("institution", "publication_date", "source_url", "index_page"):
            value = source_meta.get(field_name)
            if value:
                page_meta[field_name] = str(value).strip()

    pages: list[ExtractedPage] = []
    for idx, page in enumerate(reader.pages, start=1):
        try:
            raw_text = page.extract_text() or ""
        except Exception as exc:
            logger.warning("Failed to extract page %d of %s: %s", idx, path.name, exc)
            continue
        cleaned = clean_extracted_text(raw_text)
        if not cleaned:
            continue
        pages.append(
            ExtractedPage(
                text=cleaned,
                source_file=path.name,
                source_title=source_title,
                page_number=idx,
                knowledge_base=knowledge_base,
                metadata=dict(page_meta),
            )
        )
    return pages


def extract_pages_from_directory(
    directory: str | Path,
    *,
    knowledge_base: str = "agriculture",
    recursive: bool = True,
    exclude_patterns: Iterable[str] | None = None,
) -> list[ExtractedPage]:
    """Extract pages from all PDF files within a knowledge-base directory.

    Infers `metadata["crop"]` from top-level crop subfolders (`tomato/`, `chilli/`,
    `cotton/`); PDFs at the root or in unrecognized subfolders default to `"general"`.
    When `sources.json` is present in `directory`, verified provenance metadata
    (title, institution, publication_date, source_url, crop) is attached.
    """
    from fnmatch import fnmatch

    root = Path(directory)
    if not root.exists():
        raise FileNotFoundError(f"Knowledge base directory not found: {root}")

    sources_lookup = _load_sources_manifest(root)
    excludes = tuple(p.lower() for p in (exclude_patterns or ()))
    pattern = "**/*.pdf" if recursive else "*.pdf"
    pdf_files = sorted(p for p in root.glob(pattern) if p.is_file())
    all_pages: list[ExtractedPage] = []
    for pdf_path in pdf_files:
        if any(fnmatch(pdf_path.name.lower(), pat) for pat in excludes):
            logger.info("Skipping excluded PDF: %s", pdf_path.name)
            continue
        rel_parts = pdf_path.relative_to(root).parts
        rel_key = "/".join(rel_parts).lower()
        source_meta = sources_lookup.get(rel_key) or sources_lookup.get(pdf_path.name.lower())
        inferred_crop = normalize_crop(rel_parts[0]) if len(rel_parts) >= 2 else None
        pages = extract_pages_from_pdf(
            pdf_path,
            knowledge_base=knowledge_base,
            crop=inferred_crop,
            source_meta=source_meta,
        )
        for p in pages:
            p.metadata["relative_path"] = "/".join(rel_parts)
        all_pages.extend(pages)
    return all_pages


# ---------------------------------------------------------------------------
# 2. Overlapping Chunking
# ---------------------------------------------------------------------------


def _split_long_block(text: str, chunk_size: int) -> list[str]:
    if len(text) <= chunk_size:
        return [text]
    sentences = _SENTENCE_SPLIT_RE.split(text)
    units: list[str] = []
    current = ""
    for sent in sentences:
        sent = sent.strip()
        if not sent:
            continue
        if len(sent) > chunk_size:
            if current:
                units.append(current)
                current = ""
            for i in range(0, len(sent), chunk_size):
                piece = sent[i : i + chunk_size].strip()
                if piece:
                    units.append(piece)
        elif not current:
            current = sent
        elif len(current) + 1 + len(sent) <= chunk_size:
            current = f"{current} {sent}"
        else:
            units.append(current)
            current = sent
    if current:
        units.append(current)
    return units


def _make_chunk_id(source_file: str, page_number: int, chunk_index: int, text: str) -> str:
    digest = hashlib.sha1(
        f"{source_file}:{page_number}:{chunk_index}:{text[:80]}".encode("utf-8")
    ).hexdigest()[:10]
    safe_stem = (
        re.sub(r"[^a-zA-Z0-9]+", "_", source_file.rsplit(".", 1)[0]).strip("_").lower()[:24]
    )
    return f"{safe_stem}_p{page_number}_c{chunk_index}_{digest}"


def chunk_text(
    text: str,
    *,
    chunk_size: int = 800,
    chunk_overlap: int = 120,
) -> list[str]:
    """Split text into meaningful overlapping chunks respecting paragraphs and sentences."""
    if not text or not text.strip():
        return []
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive.")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must satisfy 0 <= chunk_overlap < chunk_size.")

    paragraphs = [p.strip() for p in re.split(r"\n{2,}", text) if p.strip()]
    units: list[str] = []
    for para in paragraphs:
        units.extend(_split_long_block(para, chunk_size))

    chunks: list[str] = []
    current = ""
    for unit in units:
        if not current:
            current = unit
            continue
        if len(current) + 2 + len(unit) <= chunk_size:
            current = f"{current}\n\n{unit}"
        else:
            chunks.append(current.strip())
            if chunk_overlap > 0:
                tail = current[-chunk_overlap:].lstrip()
                space_idx = tail.find(" ")
                if 0 < space_idx < len(tail) // 2:
                    tail = tail[space_idx + 1 :]
                current = f"{tail}\n\n{unit}" if tail else unit
            else:
                current = unit
    if current.strip():
        chunks.append(current.strip())
    return chunks


def chunk_pages(
    pages: Iterable[ExtractedPage],
    *,
    chunk_size: int = 800,
    chunk_overlap: int = 120,
) -> list[DocumentChunk]:
    """Convert extracted PDF pages into DocumentChunk records with full provenance."""
    all_chunks: list[DocumentChunk] = []
    for page in pages:
        pieces = chunk_text(page.text, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        for idx, piece in enumerate(pieces):
            chunk_id = _make_chunk_id(page.source_file, page.page_number, idx, piece)
            all_chunks.append(
                DocumentChunk(
                    chunk_id=chunk_id,
                    text=piece,
                    source_file=page.source_file,
                    source_title=page.source_title,
                    page_number=page.page_number,
                    chunk_index=idx,
                    knowledge_base=page.knowledge_base,
                    metadata=dict(page.metadata),
                )
            )
    return all_chunks


# ---------------------------------------------------------------------------
# 3. TF-IDF + FAISS Index Store
# ---------------------------------------------------------------------------


def _build_vectorizer(max_features: int = 12000) -> FeatureUnion:
    word_vec = TfidfVectorizer(
        ngram_range=(1, 2),
        token_pattern=_UNICODE_TOKEN_PATTERN,
        lowercase=True,
        sublinear_tf=True,
        max_features=max_features,
    )
    char_vec = TfidfVectorizer(
        analyzer="char_wb",
        ngram_range=(3, 5),
        lowercase=True,
        sublinear_tf=True,
        max_features=max_features,
    )
    return FeatureUnion(
        transformer_list=[("word", word_vec), ("char", char_vec)],
        transformer_weights={"word": 1.0, "char": 0.45},
    )


def _l2_normalize_rows(matrix: np.ndarray) -> np.ndarray:
    arr = np.asarray(matrix, dtype=np.float32)
    if arr.ndim == 1:
        arr = arr.reshape(1, -1)
    norms = np.linalg.norm(arr, axis=1, keepdims=True)
    norms = np.where(norms == 0.0, 1.0, norms)
    return arr / norms


class RagIndex:
    """Manages a namespaced TF-IDF + FAISS IndexFlatIP store for agriculture PDFs."""

    def __init__(
        self,
        *,
        knowledge_base: str = "agriculture",
        vectorizer: FeatureUnion | None = None,
        faiss_index: Any = None,
        chunks: list[DocumentChunk] | None = None,
        manifest: dict[str, Any] | None = None,
    ) -> None:
        self.knowledge_base = knowledge_base
        self.vectorizer = vectorizer
        self.faiss_index = faiss_index
        self.chunks: list[DocumentChunk] = chunks or []
        self.manifest: dict[str, Any] = manifest or {}

    @property
    def is_built(self) -> bool:
        return (
            self.vectorizer is not None
            and self.faiss_index is not None
            and len(self.chunks) > 0
        )

    @classmethod
    def from_chunks(
        cls,
        chunks: list[DocumentChunk],
        *,
        knowledge_base: str = "agriculture",
        max_features: int = 12000,
    ) -> "RagIndex":
        """Build an in-memory TF-IDF + FAISS IndexFlatIP index from document chunks."""
        if not chunks:
            raise ValueError("Cannot build a RAG index from an empty chunk list.")

        corpus = [f"{c.source_title}\n{c.text}" for c in chunks]
        vectorizer = _build_vectorizer(max_features=max_features)
        sparse_matrix = vectorizer.fit_transform(corpus)
        dense_vectors = _l2_normalize_rows(sparse_matrix.toarray())

        dimension = dense_vectors.shape[1]
        index = faiss.IndexFlatIP(dimension)
        index.add(np.ascontiguousarray(dense_vectors, dtype=np.float32))

        source_files = sorted({c.source_file for c in chunks})
        crop_counts: dict[str, int] = {}
        for c in chunks:
            crop_key = str(c.metadata.get("crop") or "general")
            crop_counts[crop_key] = crop_counts.get(crop_key, 0) + 1
        manifest = {
            "knowledge_base": knowledge_base,
            "built_at": datetime.now(timezone.utc).isoformat(),
            "chunk_count": len(chunks),
            "vector_dimension": dimension,
            "source_files": source_files,
            "crop_chunk_counts": crop_counts,
            "embedding_type": "tfidf_word_char_union",
            "faiss_index_type": "IndexFlatIP",
        }
        return cls(
            knowledge_base=knowledge_base,
            vectorizer=vectorizer,
            faiss_index=index,
            chunks=list(chunks),
            manifest=manifest,
        )

    @classmethod
    def build_from_directory(
        cls,
        kb_dir: str | Path,
        *,
        knowledge_base: str = "agriculture",
        chunk_size: int = 800,
        chunk_overlap: int = 120,
        max_features: int = 12000,
        exclude_patterns: Iterable[str] | None = None,
    ) -> "RagIndex":
        """Ingest PDFs in `kb_dir`, chunk, vectorize with TF-IDF, and build FAISS index."""
        pages = extract_pages_from_directory(
            kb_dir,
            knowledge_base=knowledge_base,
            exclude_patterns=exclude_patterns,
        )
        if not pages:
            raise ValueError(
                f"No extractable PDF text found in '{kb_dir}'. Add agriculture PDFs first."
            )
        chunks = chunk_pages(pages, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        return cls.from_chunks(
            chunks,
            knowledge_base=knowledge_base,
            max_features=max_features,
        )

    def save(self, index_dir: str | Path) -> Path:
        """Persist FAISS index, TF-IDF vectorizer, chunks metadata, and manifest."""
        if not self.is_built:
            raise RuntimeError("Cannot save an empty or unbuilt RAG index.")
        out_dir = Path(index_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        faiss.write_index(self.faiss_index, str(out_dir / "faiss.index"))
        joblib.dump(self.vectorizer, out_dir / "vectorizer.joblib")
        (out_dir / "chunks.json").write_text(
            json.dumps([c.model_dump(mode="json") for c in self.chunks], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        (out_dir / "manifest.json").write_text(
            json.dumps(self.manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return out_dir

    @classmethod
    def load(cls, index_dir: str | Path) -> "RagIndex":
        """Load a persisted TF-IDF + FAISS index from disk."""
        root = Path(index_dir)
        required = ["faiss.index", "vectorizer.joblib", "chunks.json"]
        missing = [f for f in required if not (root / f).exists()]
        if missing:
            raise FileNotFoundError(
                f"Incomplete RAG index in '{root}'. Missing files: {', '.join(missing)}"
            )

        faiss_index = faiss.read_index(str(root / "faiss.index"))
        vectorizer = joblib.load(root / "vectorizer.joblib")
        raw_chunks = json.loads((root / "chunks.json").read_text(encoding="utf-8"))
        chunks = [DocumentChunk.model_validate(item) for item in raw_chunks]
        manifest_path = root / "manifest.json"
        manifest = (
            json.loads(manifest_path.read_text(encoding="utf-8"))
            if manifest_path.exists()
            else {}
        )
        kb = str(
            manifest.get("knowledge_base") or (chunks[0].knowledge_base if chunks else "agriculture")
        )
        return cls(
            knowledge_base=kb,
            vectorizer=vectorizer,
            faiss_index=faiss_index,
            chunks=chunks,
            manifest=manifest,
        )

    def search(
        self,
        query: str,
        *,
        top_k: int = 4,
        min_score: float = 0.0,
        crop: str | None = None,
    ) -> list[RetrievedChunk]:
        """Retrieve top-k chunks ranked by cosine similarity using FAISS.

        When `crop` is provided (or a single supported crop is detected from the query),
        chunks belonging to other specific crops are filtered out while `"general"` and
        legacy untagged chunks remain eligible.
        """
        if not self.is_built:
            raise RuntimeError("RAG index is not built or loaded.")
        if not query or not query.strip():
            return []

        raw_query = query.strip()
        target_crop = normalize_crop(crop) if crop is not None else detect_crop(raw_query)
        focus_topics = _extract_query_focus_topics(raw_query)

        expanded = expand_bilingual_query(raw_query)
        query_sparse = self.vectorizer.transform([expanded])
        query_vec = _l2_normalize_rows(query_sparse.toarray())
        if float(np.linalg.norm(query_vec)) == 0.0:
            return []

        limit = max(1, min(top_k, len(self.chunks)))
        candidate_k = (
            min(len(self.chunks), max(limit * 6, 24))
            if (target_crop or focus_topics)
            else limit
        )
        scores, indices = self.faiss_index.search(
            np.ascontiguousarray(query_vec, dtype=np.float32), candidate_k
        )

        results: list[RetrievedChunk] = []
        rank = 1
        for raw_score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(self.chunks):
                continue
            score = float(raw_score)
            if score < min_score:
                continue
            chunk = self.chunks[int(idx)]
            if target_crop:
                raw_chunk_crop = chunk.metadata.get("crop")
                chunk_crop = normalize_crop(str(raw_chunk_crop)) if raw_chunk_crop else None
                if chunk_crop is not None and chunk_crop != target_crop:
                    continue
            if focus_topics and not _is_chunk_on_topic(chunk.text, focus_topics):
                continue
            results.append(
                RetrievedChunk(
                    source_id=f"S{rank}",
                    chunk=chunk,
                    score=round(score, 4),
                )
            )
            rank += 1
            if len(results) >= limit:
                break
        return results


# ---------------------------------------------------------------------------
# 4. Grounded RAG Advisory Service
# ---------------------------------------------------------------------------


def _build_context_block(retrieved: list[RetrievedChunk]) -> str:
    blocks: list[str] = []
    for item in retrieved:
        c = item.chunk
        blocks.append(
            f"[{item.source_id}] Source: {c.source_title} ({c.source_file}, p.{c.page_number}, score={item.score})\n"
            f"{c.text}"
        )
    return "\n\n---\n\n".join(blocks)


def _to_citation(item: RetrievedChunk) -> Citation:
    excerpt = re.sub(r"\s+", " ", item.chunk.text.replace("\u202f", " ").replace("\xa0", " ")).strip()
    if len(excerpt) > 700:
        excerpt = excerpt[:697].rstrip() + "..."
    return Citation(
        source_id=item.source_id,
        source_title=item.chunk.source_title,
        source_file=item.chunk.source_file,
        page_number=item.chunk.page_number,
        chunk_id=item.chunk.chunk_id,
        score=item.score,
        excerpt=excerpt,
    )


def verify_citations(
    cited_ids: Any,
    retrieved: list[RetrievedChunk],
    *,
    query_focus_topics: list[str] | None = None,
) -> list[Citation]:
    """Keep ONLY citations whose source_id exists in retrieved chunks and matches query topic."""
    by_id = {item.source_id.upper(): item for item in retrieved}
    if not isinstance(cited_ids, list):
        return []
    seen: set[str] = set()
    verified: list[Citation] = []
    for raw_id in cited_ids:
        key = str(raw_id).strip().strip("[]").upper()
        if key in by_id and key not in seen:
            candidate = by_id[key]
            if query_focus_topics and not _is_chunk_on_topic(candidate.chunk.text, query_focus_topics):
                continue
            seen.add(key)
            verified.append(_to_citation(candidate))
    return verified


_TRANSLATE_TE_PROMPT = (
    "Translate the following Telugu agricultural question into a concise, clear English search query "
    "(5-15 words) preserving crop names, pests, diseases, and symptoms. Output ONLY the English query."
)

_GENERAL_AGRI_FALLBACK_PROMPT = """You are KrishiMitra's agricultural assistant.
No matching official ICAR PDF excerpt was found for this question, so provide general AI agricultural guidance.
Rules:
1. Output ONLY a valid JSON object:
{
  "explanation": "1-2 sentences clearly stating this is general AI agricultural guidance (not from official PDFs) and summarizing the issue.",
  "preventive_advice": ["Concise practical prevention bullet 1 (max 15 words)", "Bullet 2", "Bullet 3"],
  "management_advice": ["Concise practical management bullet 1 (max 15 words)", "Bullet 2", "Bullet 3"],
  "expert_consultation_note": "Reminder to confirm exact treatments/dosages with local KVK or Agricultural Officer."
}
2. Keep advice farmer-friendly, 3-4 short bullets max, no unverified numeric chemical dosages.
3. Write ALL user-facing values in the requested output language (English or Telugu).
"""


class RAGAdvisorService:
    """Document-grounded agriculture RAG chatbot for Telugu and English queries."""

    def __init__(
        self,
        *,
        index: RagIndex | None = None,
        index_dir: str | Path | None = None,
        knowledge_base: str = "agriculture",
        settings: Settings | None = None,
        groq_client: GroqClientWrapper | None = None,
        observability: ObservabilityClient | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.knowledge_base = knowledge_base
        self.groq = groq_client or GroqClientWrapper(self.settings)
        self.obs = observability or ObservabilityClient(self.settings)
        self.index_dir = Path(index_dir) if index_dir else self.settings.agriculture_index_dir
        self._index: RagIndex | None = index

    def get_index(self) -> RagIndex:
        """Return loaded RagIndex, loading lazily from disk if needed."""
        if self._index is None:
            self._index = RagIndex.load(self.index_dir)
        return self._index

    def retrieve(
        self,
        query: str,
        *,
        top_k: int | None = None,
        min_score: float | None = None,
        crop: str | None = None,
    ) -> list[RetrievedChunk]:
        """Retrieve top-k grounded chunks from the FAISS index."""
        idx = self.get_index()
        return idx.search(
            query,
            top_k=top_k if top_k is not None else self.settings.rag_top_k,
            min_score=min_score if min_score is not None else self.settings.rag_min_score,
            crop=crop,
        )

    def _translate_telugu_to_english(self, query: str) -> str:
        """Translate a Telugu query to concise English for TF-IDF/FAISS retrieval."""
        if not query or not isinstance(self.groq, GroqClientWrapper):
            return query
        try:
            translated = self.groq.chat_completion(
                model=self.settings.groq_llm_model,
                messages=[
                    {"role": "system", "content": _TRANSLATE_TE_PROMPT},
                    {"role": "user", "content": query},
                ],
                temperature=0.0,
                max_tokens=128,
                json_mode=False,
            )
            cleaned = (translated or "").strip().strip('"').strip("'")
            return cleaned or query
        except Exception as exc:
            logger.info("Telugu query translation skipped (%s)", type(exc).__name__)
            return query

    def _general_llm_fallback(
        self,
        *,
        cleaned_query: str,
        lang: str,
        lang_name: str,
        context_hint: str | None,
        default_expert: str,
        disclaimer: str,
    ) -> RAGAdvisoryResponse | None:
        """Provide general AI agricultural guidance when no official PDF chunks match."""
        if not isinstance(self.groq, GroqClientWrapper) and not getattr(self.groq, "_chat_responses", None):
            return None

        label_prefix = (
            "సాధారణ AI వ్యవసాయ మార్గదర్శకత్వం (అధికారిక PDF ఆధారం లేకుండా): "
            if lang == "te"
            else "General AI Agricultural Guidance (not from official PDFs): "
        )
        lang_instruction = (
            "IMPORTANT: Write ALL user-facing JSON values strictly in natural Telugu script (తెలుగు)."
            if lang == "te"
            else f"Output language: {lang_name}"
        )
        user_prompt = (
            f"{lang_instruction}\n"
            f"Farmer question: {cleaned_query}\n"
            + (f"Additional context: {context_hint}\n" if context_hint else "")
        )
        try:
            raw = self.groq.chat_completion(
                model=self.settings.groq_llm_model,
                messages=[
                    {"role": "system", "content": _GENERAL_AGRI_FALLBACK_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.2,
                max_tokens=1024,
                json_mode=True,
            )
            parsed = extract_json_object(raw)
        except Exception as exc:
            logger.warning("General RAG fallback failed (%s)", type(exc).__name__)
            return None

        explanation = str(parsed.get("explanation") or "").strip()
        if explanation and not explanation.lower().startswith(("general ai", "సాధారణ ai")):
            explanation = f"{label_prefix}{explanation}"
        elif not explanation:
            explanation = label_prefix.rstrip(": ")

        preventive = [str(x).strip() for x in (parsed.get("preventive_advice") or []) if str(x).strip()][:4]
        management = [str(x).strip() for x in (parsed.get("management_advice") or []) if str(x).strip()][:4]
        expert_note = str(parsed.get("expert_consultation_note") or default_expert).strip()

        return RAGAdvisoryResponse(
            query=cleaned_query,
            language=lang,  # type: ignore[arg-type]
            knowledge_base=self.knowledge_base,
            grounded=False,
            explanation=explanation,
            preventive_advice=preventive,
            management_advice=management,
            citations=[],
            expert_consultation_needed=True,
            expert_consultation_note=expert_note,
            disclaimer=disclaimer,
            model_used=self.settings.groq_llm_model,
            retrieved_count=0,
        )

    def advise(
        self,
        query: str,
        *,
        preferred_language: str | None = None,
        top_k: int | None = None,
        min_score: float | None = None,
        context_hint: str | None = None,
        crop: str | None = None,
    ) -> RAGAdvisoryResponse:
        """Answer a farmer query strictly from retrieved agriculture documents."""
        cleaned_query = (query or "").strip()
        lang = (
            normalize_language(preferred_language)
            if preferred_language and preferred_language.strip().lower() not in {"auto", ""}
            else detect_language(cleaned_query, fallback="en")
        )
        lang_name = language_display_name(lang)
        default_expert = DEFAULT_EXPERT_NOTE_TE if lang == "te" else DEFAULT_EXPERT_NOTE_EN
        disclaimer = (
            DEFAULT_ASSESSMENT_DISCLAIMER_TE if lang == "te" else DEFAULT_ASSESSMENT_DISCLAIMER_EN
        )

        with self.obs.trace(
            "module3_rag_advisory",
            input_data={
                "query": cleaned_query,
                "language": lang,
                "knowledge_base": self.knowledge_base,
            },
            tags=["krishimitra", "phase1", "module3", "rag"],
        ) as trace_ctx:
            if not cleaned_query:
                msg = (
                    "దయచేసి మీ పంట లేదా తెగులు గురించి ప్రశ్న అడగండి."
                    if lang == "te"
                    else "Please enter a question about your crop or observed symptoms."
                )
                return RAGAdvisoryResponse(
                    query=cleaned_query,
                    language=lang,
                    knowledge_base=self.knowledge_base,
                    grounded=False,
                    explanation=msg,
                    expert_consultation_needed=True,
                    expert_consultation_note=default_expert,
                    disclaimer=disclaimer,
                    model_used=None,
                    retrieved_count=0,
                )

            search_text = (
                self._translate_telugu_to_english(cleaned_query)
                if lang == "te"
                else cleaned_query
            )
            retrieval_query = (
                f"{context_hint.strip()} {search_text}"
                if context_hint and context_hint.strip()
                else search_text
            )
            detected_crop = crop or detect_crop(cleaned_query) or detect_crop(search_text)
            retrieved = self.retrieve(
                retrieval_query,
                top_k=top_k,
                min_score=min_score,
                crop=detected_crop,
            )

            if not retrieved:
                llm_fallback = self._general_llm_fallback(
                    cleaned_query=cleaned_query,
                    lang=lang,
                    lang_name=lang_name,
                    context_hint=context_hint,
                    default_expert=default_expert,
                    disclaimer=disclaimer,
                )
                if llm_fallback is not None:
                    trace_ctx["output"] = llm_fallback.model_dump()
                    trace_ctx["metadata"]["grounded"] = False
                    trace_ctx["metadata"]["general_llm_fallback"] = True
                    return llm_fallback
                fallback_msg = (
                    "ప్రస్తుతం ఉన్న నమ్మకమైన వ్యవసాయ పత్రాలలో మీ ప్రశ్నకు తగిన నిర్ధారిత సమాచారం కనుగొనబడలేదు. "
                    "తప్పు సలహాలు లేదా మందుల వివరాలు ఊహించి చెప్పలేము."
                    if lang == "te"
                    else "No sufficiently relevant information was found in the trusted agriculture reference documents for your question. To avoid giving unverified advice, no treatments have been invented."
                )
                response = RAGAdvisoryResponse(
                    query=cleaned_query,
                    language=lang,
                    knowledge_base=self.knowledge_base,
                    grounded=False,
                    explanation=fallback_msg,
                    preventive_advice=[],
                    management_advice=[],
                    citations=[],
                    expert_consultation_needed=True,
                    expert_consultation_note=default_expert,
                    disclaimer=disclaimer,
                    model_used=None,
                    retrieved_count=0,
                )
                trace_ctx["output"] = response.model_dump()
                trace_ctx["metadata"]["grounded"] = False
                return response

            context_block = _build_context_block(retrieved)
            lang_instruction = (
                "IMPORTANT: Write ALL user-facing JSON values (explanation, preventive_advice, management_advice, expert_consultation_note) "
                "strictly in natural, farmer-friendly Telugu script (తెలుగు). Do NOT respond in English (keep JSON keys and source IDs exact)."
                if lang == "te"
                else f"Output language: {lang_name}"
            )
            user_prompt = (
                f"{lang_instruction}\n"
                f"Farmer question: {cleaned_query}\n"
                + (
                    f"Additional context (crop/stage/symptoms): {context_hint}\n"
                    if context_hint
                    else ""
                )
                + f"\nReference excerpts:\n{context_block}"
            )
            messages = [
                {"role": "system", "content": _RAG_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ]

            try:
                raw = self.groq.chat_completion(
                    model=self.settings.groq_llm_model,
                    messages=messages,
                    temperature=0.1,
                    max_tokens=_RAG_MAX_COMPLETION_TOKENS,
                    json_mode=True,
                )
                parsed = extract_json_object(raw)
            except Exception as exc:
                if not _is_json_generation_error(exc):
                    raise
                logger.warning(
                    "RAG JSON generation failed (model=%s, lang=%s, error_type=%s)",
                    self.settings.groq_llm_model,
                    lang,
                    type(exc).__name__,
                )
                fallback_msg = (
                    "సలహా ప్రతిస్పందనను పూర్తిగా రూపొందించడంలో తాత్కాలిక లోపం ఏర్పడింది. "
                    "దయచేసి ప్రశ్నను కొంచెం సంక్షిప్తంగా మళ్లీ అడగండి లేదా నిపుణులను సంప్రదించండి."
                    if lang == "te"
                    else "Unable to generate a complete grounded response right now due to a model formatting issue. Please retry with a shorter question or consult an agricultural expert."
                )
                response = RAGAdvisoryResponse(
                    query=cleaned_query,
                    language=lang,
                    knowledge_base=self.knowledge_base,
                    grounded=False,
                    explanation=fallback_msg,
                    preventive_advice=[],
                    management_advice=[],
                    citations=[],
                    expert_consultation_needed=True,
                    expert_consultation_note=default_expert,
                    disclaimer=disclaimer,
                    model_used=self.settings.groq_llm_model,
                    retrieved_count=len(retrieved),
                )
                trace_ctx["model"] = self.settings.groq_llm_model
                trace_ctx["output"] = response.model_dump()
                trace_ctx["metadata"]["grounded"] = False
                trace_ctx["metadata"]["json_generation_failed"] = True
                return response

            focus_topics = _extract_query_focus_topics(retrieval_query)
            verified_citations = verify_citations(
                parsed.get("cited_source_ids"),
                retrieved,
                query_focus_topics=focus_topics,
            )
            cited_ids = {c.source_id for c in verified_citations}
            cited_evidence_text = "\n".join(
                item.chunk.text for item in retrieved if item.source_id in cited_ids
            )

            raw_preventive = _clean_list(parsed.get("preventive_advice"))
            raw_management = _clean_list(parsed.get("management_advice"))
            explanation = str(parsed.get("explanation") or "").strip()

            # Drop any chemical/dosage advice not verbatim supported by the cited excerpts
            unsupported_removed = False
            preventive: list[str] = []
            for item in raw_preventive:
                if _is_statement_supported(item, cited_evidence_text):
                    preventive.append(item)
                else:
                    unsupported_removed = True
            management: list[str] = []
            for item in raw_management:
                if _is_statement_supported(item, cited_evidence_text):
                    management.append(item)
                else:
                    unsupported_removed = True

            explanation_supported = (
                _is_statement_supported(explanation, cited_evidence_text) if explanation else True
            )
            if not explanation_supported:
                unsupported_removed = True
                explanation = (
                    "అధికారిక పత్రాలలో ఈ నిర్దిష్ట చికిత్స వివరాలకు పూర్తి ఆధారాలు కనుగొనబడలేదు. "
                    "సురక్షితమైన సాధారణ పంట సంరక్షణ పద్ధతులను పాటించి, మందుల వినియోగానికి ముందు నిపుణులను సంప్రదించండి."
                    if lang == "te"
                    else "The cited official excerpts do not clearly verify the specific chemical names, dosages, or application schedules requested. Follow safe cultural practices and consult a KVK or Agricultural Officer before applying treatments."
                )

            expert_needed = bool(parsed.get("expert_consultation_needed", True))
            expert_note = str(parsed.get("expert_consultation_note") or default_expert).strip()

            insufficient_msg = (
                not preventive
                and not management
                and _is_insufficient_evidence_explanation(explanation)
            )
            grounded = (
                len(verified_citations) > 0
                and explanation_supported
                and not insufficient_msg
                and not (unsupported_removed and not preventive and not management)
            )
            if not grounded:
                expert_needed = True
                if retrieved and not explanation:
                    explanation = (
                        "పత్రాల నుండి స్పష్టమైన సూచనలను ధృవీకరించలేకపోయాము. దయచేసి నిపుణులను సంప్రదించండి."
                        if lang == "te"
                        else "Could not verify cited source references for a complete answer. Please consult an agricultural expert."
                    )

            # Force expert review whenever chemical pesticides, dosages, or schedules appear
            if _contains_chemical_or_dosage([explanation, *preventive, *management]) or unsupported_removed:
                expert_needed = True

            response = RAGAdvisoryResponse(
                query=cleaned_query,
                language=lang,
                knowledge_base=self.knowledge_base,
                grounded=grounded,
                explanation=explanation,
                preventive_advice=preventive,
                management_advice=management,
                citations=verified_citations,
                expert_consultation_needed=expert_needed,
                expert_consultation_note=expert_note,
                disclaimer=disclaimer,
                model_used=self.settings.groq_llm_model,
                retrieved_count=len(retrieved),
            )
            trace_ctx["model"] = self.settings.groq_llm_model
            trace_ctx["output"] = response.model_dump()
            trace_ctx["metadata"]["grounded"] = grounded
            trace_ctx["metadata"]["citation_count"] = len(verified_citations)
            return response


def _is_json_generation_error(exc: Exception) -> bool:
    """Return True for Groq JSON validation failures or unparseable JSON output."""
    if isinstance(exc, ValueError):
        return True
    try:
        from groq import BadRequestError  # type: ignore[import-not-found]
    except ImportError:  # pragma: no cover
        BadRequestError = ()  # type: ignore[assignment,misc]
    if BadRequestError and isinstance(exc, BadRequestError):
        body_text = str(getattr(exc, "body", "") or "")
        return "json_validate_failed" in body_text or "json_validate_failed" in str(exc)
    return False


def _clean_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(x).strip() for x in value if str(x).strip()]
