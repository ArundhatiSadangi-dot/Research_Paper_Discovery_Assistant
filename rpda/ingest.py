"""Load permitted PDFs with PyMuPDF and split them into section-aware paragraph chunks."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import fitz  # PyMuPDF

import logging

logger = logging.getLogger(__name__)
MIN_CHARS = 120  # shorter paragraphs are merged into the previous one in the same section


@dataclass
class Chunk:
    chunk_id: int
    paper_id: str
    title: str
    authors: str
    year: int
    section: str
    page: int
    text: str

    @property
    def embed_text(self) -> str:
        return f"{self.title}. {self.section}. {self.text}"


@dataclass
class Paper:
    paper_id: str
    title: str
    authors: str
    year: int
    references: list[str] = field(default_factory=list)


class IngestError(Exception):
    pass


def _clean(text: str) -> str:
    text = re.sub(r"-\n(\w)", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()


def _blocks(page: "fitz.Page"):
    """Yield (text, is_heading) for each text block on a page."""
    for block in page.get_text("dict")["blocks"]:
        if block.get("type") != 0:
            continue
        spans = [s for line in block["lines"] for s in line["spans"]]
        if not spans:
            continue
        text = _clean(" ".join(s["text"] for s in spans))
        if not text:
            continue
        size = max(s["size"] for s in spans)
        bold = all("Bold" in s["font"] or s["flags"] & 16 for s in spans)
        yield text, (bold and size >= 12 and len(text) < 80), size


def load_manifest(manifest_path: Path) -> list[dict]:
    try:
        data = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise IngestError(f"Permitted-articles manifest not found: {manifest_path}") from exc
    except json.JSONDecodeError as exc:
        raise IngestError(f"Manifest is not valid JSON: {exc}") from exc
    if not isinstance(data, list) or not data:
        raise IngestError("Manifest must be a non-empty list of permitted articles.")
    return data


def ingest(manifest_path: Path, papers_dir: Path) -> tuple[list[Paper], list[Chunk], list[str]]:
    """Index only PDFs listed in the manifest. Returns papers, chunks and warnings."""
    papers: list[Paper] = []
    chunks: list[Chunk] = []
    warnings: list[str] = []
    listed = set()
    for entry in load_manifest(manifest_path):
        pdf = Path(papers_dir) / entry["file"]
        listed.add(pdf.name)
        if not pdf.exists():
            logger.warning("Skipped %s: file missing.", entry['file'])
            warnings.append(f"Skipped {entry['file']}: file missing.")
            continue
        try:
            doc = fitz.open(pdf)
        except Exception as exc:  # corrupt PDF
            warnings.append(f"Skipped {entry['file']}: cannot open ({exc}).")
            continue
        paper = Paper(entry["id"], entry["title"], entry["authors"], int(entry["year"]))
        section, in_refs, pieces = "Front matter", False, []  # pieces: (section, page, text)
        for page_no, page in enumerate(doc, 1):
            for text, is_heading, size in _blocks(page):
                if size >= 16:  # document title / byline block
                    continue
                if is_heading:
                    in_refs = text.lower().startswith("references")
                    section = text
                    continue
                if in_refs:
                    paper.references.append(re.sub(r"^\[\d+\]\s*", "", text).rstrip("."))
                elif section == "Front matter":
                    continue  # author line
                elif pieces and pieces[-1][0] == section and len(pieces[-1][2]) < MIN_CHARS:
                    pieces[-1] = (section, pieces[-1][1], pieces[-1][2] + " " + text)
                else:
                    pieces.append((section, page_no, text))
        doc.close()
        if not pieces:
            warnings.append(f"Skipped {entry['file']}: no extractable text.")
            continue
        papers.append(paper)
        for sec, pg, text in pieces:
            chunks.append(Chunk(len(chunks), paper.paper_id, paper.title, paper.authors,
                                paper.year, sec, pg, text))
    skipped = sorted(p.name for p in Path(papers_dir).glob("*.pdf") if p.name not in listed)
    if skipped:
        warnings.append(f"Ignored {len(skipped)} PDF(s) not on the permitted list: {', '.join(skipped)}")
    if not chunks:
        raise IngestError("No permitted articles could be indexed.")
    return papers, chunks, warnings

"""Load permitted PDFs with PyMuPDF and split them into section-aware paragraph chunks."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import fitz  # PyMuPDF

MIN_CHARS = 120  # shorter paragraphs are merged into the previous one in the same section


@dataclass
class Chunk:
    chunk_id: int
    paper_id: str
    title: str
    authors: str
    year: int
    section: str
    page: int
    text: str

    @property
    def embed_text(self) -> str:
        return f"{self.title}. {self.section}. {self.text}"


@dataclass
class Paper:
    paper_id: str
    title: str
    authors: str
    year: int
    references: list[str] = field(default_factory=list)


class IngestError(Exception):
    pass


def _clean(text: str) -> str:
    text = re.sub(r"-\n(\w)", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()


def _blocks(page: "fitz.Page"):
    """Yield (text, is_heading) for each text block on a page."""
    for block in page.get_text("dict")["blocks"]:
        if block.get("type") != 0:
            continue
        spans = [s for line in block["lines"] for s in line["spans"]]
        if not spans:
            continue
        text = _clean(" ".join(s["text"] for s in spans))
        if not text:
            continue
        size = max(s["size"] for s in spans)
        bold = all("Bold" in s["font"] or s["flags"] & 16 for s in spans)
        yield text, (bold and size >= 12 and len(text) < 80), size


def load_manifest(manifest_path: Path) -> list[dict]:
    try:
        data = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise IngestError(f"Permitted-articles manifest not found: {manifest_path}") from exc
    except json.JSONDecodeError as exc:
        raise IngestError(f"Manifest is not valid JSON: {exc}") from exc
    if not isinstance(data, list) or not data:
        raise IngestError("Manifest must be a non-empty list of permitted articles.")
    return data


def ingest(manifest_path: Path, papers_dir: Path) -> tuple[list[Paper], list[Chunk], list[str]]:
    """Index only PDFs listed in the manifest. Returns papers, chunks and warnings."""
    papers: list[Paper] = []
    chunks: list[Chunk] = []
    warnings: list[str] = []
    listed = set()
    for entry in load_manifest(manifest_path):
        pdf = Path(papers_dir) / entry["file"]
        listed.add(pdf.name)
        if not pdf.exists():
            logger.warning("Skipped %s: file missing.", entry['file'])
            warnings.append(f"Skipped {entry['file']}: file missing.")
            continue
        try:
            doc = fitz.open(pdf)
        except Exception as exc:  # corrupt PDF
            warnings.append(f"Skipped {entry['file']}: cannot open ({exc}).")
            continue
        paper = Paper(entry["id"], entry["title"], entry["authors"], int(entry["year"]))
        section, in_refs, pieces = "Front matter", False, []  # pieces: (section, page, text)
        for page_no, page in enumerate(doc, 1):
            for text, is_heading, size in _blocks(page):
                if size >= 16:  # document title / byline block
                    continue
                if is_heading:
                    in_refs = text.lower().startswith("references")
                    section = text
                    continue
                if in_refs:
                    paper.references.append(re.sub(r"^\[\d+\]\s*", "", text).rstrip("."))
                elif section == "Front matter":
                    continue  # author line
                elif pieces and pieces[-1][0] == section and len(pieces[-1][2]) < MIN_CHARS:
                    pieces[-1] = (section, pieces[-1][1], pieces[-1][2] + " " + text)
                else:
                    pieces.append((section, page_no, text))
        doc.close()
        if not pieces:
            warnings.append(f"Skipped {entry['file']}: no extractable text.")
            continue
        papers.append(paper)
        for sec, pg, text in pieces:
            chunks.append(Chunk(len(chunks), paper.paper_id, paper.title, paper.authors,
                                paper.year, sec, pg, text))
    skipped = sorted(p.name for p in Path(papers_dir).glob("*.pdf") if p.name not in listed)
    if skipped:
        warnings.append(f"Ignored {len(skipped)} PDF(s) not on the permitted list: {', '.join(skipped)}")
    if not chunks:
        raise IngestError("No permitted articles could be indexed.")
    return papers, chunks, warnings
