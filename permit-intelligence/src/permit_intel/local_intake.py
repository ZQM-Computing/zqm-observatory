"""One-shot analysis of explicitly selected, user-supplied text files."""
from __future__ import annotations

from pathlib import Path

from .classify import classify_document
from .db import add_document, connect, init_db, now_iso, upsert_permit
from .rai import extract_rai_items, reconcile, store_rai_items

SUPPORTED_SUFFIXES = {".md", ".pdf", ".txt"}


def _read_local_document(
        path: Path) -> tuple[str, str, list[str] | None]:
    """Return extracted text, method, and PDF page text when available."""
    if path.suffix.lower() != ".pdf":
        return path.read_text(encoding="utf-8-sig"), "utf-8", None

    try:
        from pypdf import PdfReader
        from pypdf.errors import PdfReadError
    except ImportError as exc:
        raise ImportError(
            "PDF intake requires pypdf; install "
            "permit-intelligence/requirements.txt") from exc

    try:
        with path.open("rb") as source:
            reader = PdfReader(source, strict=False)
            if reader.is_encrypted:
                raise ValueError(
                    f"encrypted PDF is not supported: {path.name}")
            page_texts = [page.extract_text() or "" for page in reader.pages]
    except PdfReadError as exc:
        raise ValueError(
            f"could not read PDF {path.name}: {exc}") from exc

    text = "\n".join(page_texts).strip()
    if not text:
        raise ValueError(
            f"PDF contains no extractable text: {path.name}; "
            "scanned PDFs require OCR, which is not implemented")
    return text, "pypdf text layer", page_texts


def _matching_pages(item_text: str, page_texts: list[str] | None) -> list[int]:
    """Return only pages containing the full item after whitespace folding."""
    if not page_texts:
        return []
    needle = " ".join(item_text.split()).casefold()
    if not needle:
        return []
    return [
        page_number
        for page_number, text in enumerate(page_texts, start=1)
        if needle in " ".join(text.split()).casefold()
    ]


def analyze_local_files(files: list[str | Path], permit_id: str) -> dict:
    """Analyze local text files without network access or persistent storage.

    The returned data is heuristic and user-supplied; source accuracy and
    redistribution rights are not verified.
    """
    if not permit_id or not permit_id.strip():
        raise ValueError("permit_id must not be empty")
    if not files:
        raise ValueError(
            "select at least one .txt, .md, or text-based .pdf file")

    paths = [Path(file).expanduser().resolve(strict=True) for file in files]
    for path in paths:
        if not path.is_file():
            raise ValueError(f"not a file: {path}")
        if path.suffix.lower() not in SUPPORTED_SUFFIXES:
            raise ValueError(
                f"unsupported file type {path.suffix or '(none)'}: {path}; "
                "supported types are UTF-8 .txt/.md and text-based .pdf")
    names = [path.name for path in paths]
    if len(set(names)) != len(names):
        raise ValueError("selected files must have unique file names")

    conn = connect(":memory:")
    try:
        init_db(conn)
        upsert_permit(
            conn, id=permit_id.strip(), agency="LOCAL",
            title="User-supplied local analysis")

        documents = []
        doc_ids = {}
        pages_by_doc_id = {}
        for path in paths:
            text, extraction_method, page_texts = _read_local_document(path)
            classification, confidence, reasons = classify_document(
                path.name, text)
            doc_id = add_document(
                conn, permit_id=permit_id.strip(), title=path.name,
                local_path=str(path), text=text,
                retrieved_at=now_iso(), classification=classification,
                classification_confidence=confidence, is_demo=0)
            doc_ids[doc_id] = path.name
            if page_texts is not None:
                pages_by_doc_id[doc_id] = page_texts
            items = []
            if classification == "rai_letter":
                items = extract_rai_items(doc_id, permit_id.strip(), text)
                store_rai_items(conn, items)
            documents.append({
                "file": path.name,
                "sha256": conn.execute(
                    "SELECT sha256 FROM documents WHERE id = ?",
                    (doc_id,)).fetchone()["sha256"],
                "classification": classification,
                "classification_confidence": confidence,
                "classification_reasons": reasons,
                "rai_items_extracted": len(items),
                "text_extraction_method": extraction_method,
                "page_count": (len(page_texts)
                               if page_texts is not None else None),
            })

        reconciliations = reconcile(conn, permit_id.strip())
        rai_items = []
        for row in conn.execute(
                "SELECT * FROM rai_items WHERE permit_id = ? "
                "ORDER BY document_id, CAST(item_no AS INTEGER), item_no, id",
                (permit_id.strip(),)).fetchall():
            item = dict(row)
            item["source_file"] = doc_ids.get(item["document_id"])
            item["source_pages"] = _matching_pages(
                item["text"],
                pages_by_doc_id.get(item["document_id"]))
            item.pop("document_id", None)
            item.pop("permit_id", None)
            item_reconciliations = []
            for rec in reconciliations:
                if rec["rai_item_id"] != row["id"]:
                    continue
                response_file = doc_ids.get(rec["document_id"])
                item_reconciliations.append({
                    "verdict": rec["verdict"],
                    "confidence": rec["confidence"],
                    "rationale": rec["rationale"],
                    "response_file": response_file,
                })
            item["reconciliations"] = item_reconciliations
            rai_items.append(item)

        return {
            "permit_id": permit_id.strip(),
            "source_status": (
                "User-supplied local files; source accuracy and "
                "redistribution rights are not independently verified."),
            "analysis_method": (
                "Heuristic classification, extraction, and reconciliation; "
                "not human-verified."),
            "page_citation_note": (
                "PDF source pages are included only when the full extracted "
                "item text matches normalized page text; otherwise no page "
                "is inferred."),
            "collection": "No external source requests were made.",
            "limitations": (
                "PDF text layers are extracted with pypdf; scanned PDFs "
                "require OCR, which is not implemented. Encrypted PDFs are "
                "not supported."),
            "documents": documents,
            "rai_items": rai_items,
        }
    finally:
        conn.close()
