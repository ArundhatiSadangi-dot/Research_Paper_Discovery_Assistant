"""Literature-gap analysis: facets that papers flag as open but few papers actually address."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .index import VectorIndex
from .ingest import Chunk

FACETS: dict[str, list[str]] = {
    "multilingual and cross-lingual retrieval": ["multilingual", "cross-lingual", "languages", "low-resource"],
    "efficiency and scaling to large corpora": ["scale", "latency", "efficiency", "energy", "memory"],
    "long-form and cross-document synthesis": ["long-form", "cross-document", "synthesis"],
    "tables, figures and mathematical notation": ["tables", "figures", "notation"],
    "user studies with real researchers": ["user study", "perceive", "annotators"],
    "domain adaptation beyond computer science": ["domain adaptation", "biomedical", "legal", "single domain"],
    "citation context (supportive vs critical)": ["citation context", "supportive or critical"],
    "automatic calibration of abstention": ["calibrat", "thresholds"],
    "incremental index updates": ["incremental", "new papers arrive"],
    "adversarial and unsupported-claim prompts": ["adversarial"],
}
OPEN_SECTION = re.compile(r"limitation|future", re.I)
# Words that carry no topic information in a gap question.
GAP_WORDS = {"gap", "gaps", "literature", "missing", "understudied", "open", "problems", "problem",
             "research", "unexplored", "areas", "area", "directions", "direction", "future", "work",
             "what", "are", "the", "in", "on", "of", "about", "is", "for", "and", "papers", "topic",
             "any", "exist", "exists", "there", "which", "show", "me", "find", "analyse", "analyze",
             "analysis", "still", "remain", "remains"}
# Words too common in this corpus to identify a facet.
GENERIC = {"retrieval", "generation", "scholarly", "corpora", "corpus", "answer", "answers", "papers"}


@dataclass
class Gap:
    facet: str
    score: float
    flagged_by: list[str] = field(default_factory=list)    # paper ids that call it open
    addressed_by: list[str] = field(default_factory=list)  # paper ids reporting work on it
    evidence: list[tuple[str, Chunk]] = field(default_factory=list)  # (sentence, chunk)


def topic_of(query: str) -> str:
    return " ".join(w for w in re.findall(r"[a-z\-]+", query.lower()) if w not in GAP_WORDS)


def _has(text: str, terms: list[str]) -> bool:
    t = text.lower()
    return any(term in t for term in terms)


def _facet_matches(facet: str, terms: list[str], topic_words: list[str]) -> bool:
    haystack = (facet + " " + " ".join(terms)).lower()
    return any(w[:6] in haystack for w in topic_words if w not in GENERIC and len(w) > 3)


def analyse(chunks: list[Chunk], topic: str = "", index: VectorIndex | None = None,
            top_n: int = 4) -> tuple[list[Gap], set[str]]:
    """Return ranked gaps and the paper ids in scope.

    A facet is a gap when papers list it under limitations/future work while few papers
    report results on it. If the topic names a facet directly, only that facet is analysed;
    otherwise the papers most relevant to the topic are analysed (whole corpus if no topic).
    """
    words = topic.split()
    all_ids = {c.paper_id for c in chunks}
    facets = {f: t for f, t in FACETS.items() if _facet_matches(f, t, words)}
    scope = all_ids
    if not facets:
        facets = FACETS
        if words and index is not None:
            scope = {c.paper_id for c, s in index.search(topic, k=12) if s >= 0.08} or all_ids
    gaps = []
    for facet, terms in facets.items():
        flagged, addressed, evidence = set(), set(), []
        for c in chunks:
            if c.paper_id not in scope or not _has(c.text, terms):
                continue
            if OPEN_SECTION.search(c.section):
                flagged.add(c.paper_id)
                for s in re.split(r"(?<=[.!?])\s+", c.text):
                    if _has(s, terms):
                        evidence.append((s, c))
                        break
            else:
                addressed.add(c.paper_id)
        if flagged:
            gaps.append(Gap(facet, len(flagged) - 0.75 * len(addressed), sorted(flagged),
                            sorted(addressed), evidence))
    gaps.sort(key=lambda g: (-g.score, g.facet))
    return gaps[:top_n], scope
