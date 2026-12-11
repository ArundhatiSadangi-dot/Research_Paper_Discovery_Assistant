"""L7-L8: grounded answer generation with mandatory citations and output validation."""
from __future__ import annotations

import json
import os
import re
import urllib.request
from dataclasses import dataclass

import numpy as np

from .index import VectorIndex
from .rerank import Ranked

MIN_RELEVANCE = 0.12      # below this top retrieval score the system abstains
MIN_SENTENCE_SCORE = 0.06
MAX_SENTENCES = 3

SYSTEM_PROMPT = (
    "You are a research assistant. Answer ONLY from the numbered evidence passages. "
    "Every sentence must end with a citation marker like [1]. Quote or closely paraphrase "
    "the evidence; do not add outside facts. If the evidence is insufficient, reply exactly: INSUFFICIENT"
)


@dataclass
class Answer:
    text: str
    sources: list[Ranked]
    abstained: bool
    generator: str


def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if len(s.strip()) > 20]


def format_source(n: int, r: Ranked) -> str:
    c = r.chunk
    return (f"[{n}] {c.title} ({c.authors}, {c.year}) - {c.section}, p.{c.page}"
            f" | relevance {r.relevance:.2f}, cited by {r.cited_by}")


def _extractive(query: str, evidence: list[Ranked], index: VectorIndex) -> list[tuple[str, int]]:
    """Pick the evidence sentences closest to the query. Returns (sentence, evidence number)."""
    qv = index.embed([query])[0]
    cands = []
    for n, r in enumerate(evidence, 1):
        sents = split_sentences(r.chunk.text)
        if not sents:
            continue
        sims = index.embed([f"{r.chunk.title}. {s}" for s in sents]) @ qv
        for s, sc in zip(sents, sims):
            cands.append((float(sc), n, s))
    cands.sort(key=lambda t: -t[0])
    picked, per_source = [], {}
    for sc, n, s in cands:
        if sc < MIN_SENTENCE_SCORE or len(picked) >= MAX_SENTENCES:
            break
        if per_source.get(n, 0) >= 2:
            continue
        picked.append((n, s))
        per_source[n] = per_source.get(n, 0) + 1
    picked.sort(key=lambda t: t[0])
    return [(s, n) for n, s in picked]


def _llm(query: str, evidence: list[Ranked]) -> list[tuple[str, int]] | None:
    """Optional OpenAI-compatible LLM. Returns None when not configured or on any failure."""
    key = os.environ.get("RPDA_LLM_API_KEY")
    if not key:
        return None
    base = os.environ.get("RPDA_LLM_BASE_URL", "https://api.openai.com/v1")
    model = os.environ.get("RPDA_LLM_MODEL", "gpt-4o-mini")
    ctx = "\n".join(f"[{n}] {r.chunk.text}" for n, r in enumerate(evidence, 1))
    body = json.dumps({"model": model, "temperature": 0, "messages": [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Evidence:\n{ctx}\n\nQuestion: {query}"}]}).encode()
    req = urllib.request.Request(f"{base}/chat/completions", data=body, headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            out = json.load(resp)["choices"][0]["message"]["content"].strip()
    except Exception:
        return None
    if out.upper().startswith("INSUFFICIENT"):
        return []
    pairs = []
    for s in split_sentences(out):
        m = re.search(r"\[(\d+)\]\s*[.!?]?$", s)
        if not m:
            return None  # uncited sentence -> reject whole LLM output
        pairs.append((re.sub(r"\s*\[\d+\]\s*([.!?])?$", "", s) + ".", int(m.group(1))))
    return pairs


def validate(pairs: list[tuple[str, int]], evidence: list[Ranked]) -> bool:
    """Output validation: every sentence has a valid citation and is supported by that passage."""
    if not pairs:
        return False
    for sent, n in pairs:
        if not 1 <= n <= len(evidence):
            return False
        words = {w for w in re.findall(r"[a-z]{4,}", sent.lower())}
        support = set(re.findall(r"[a-z]{4,}", evidence[n - 1].chunk.text.lower()))
        if words and len(words & support) / len(words) < 0.6:
            return False
    return True


def answer(query: str, ranked: list[Ranked], index: VectorIndex) -> Answer:
    if not ranked or max(r.relevance for r in ranked) < MIN_RELEVANCE:
        return Answer("I could not find enough evidence in the permitted articles to answer that. "
                      "Try rephrasing, or ask about topics covered by the indexed papers.",
                      [], True, "abstain")
    generator = "extractive"
    pairs = _llm(query, ranked)
    if pairs is not None and validate(pairs, ranked):
        generator = "llm"
    else:
        pairs = _extractive(query, ranked, index)
    if not validate(pairs, ranked):
        return Answer("I found related passages but none directly answers the question, "
                      "so I will not guess.", [], True, "abstain")
    used = sorted({n for _, n in pairs})
    remap = {old: new for new, old in enumerate(used, 1)}
    lines = [f"- {s} [{remap[n]}]" for s, n in pairs]
    sources = [ranked[n - 1] for n in used]
    return Answer("\n".join(lines), sources, False, generator)
