"""Citation reranking: blend semantic relevance with in-corpus citation counts and recency."""
from __future__ import annotations

import re
from dataclasses import dataclass

from .ingest import Chunk, Paper


def _norm(title: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", title.lower()).strip()


def citation_counts(papers: list[Paper]) -> dict[str, int]:
    """How many other corpus papers cite each paper (matched by reference title)."""
    by_title = {_norm(p.title): p.paper_id for p in papers}
    counts = {p.paper_id: 0 for p in papers}
    for p in papers:
        for ref in set(_norm(r) for r in p.references):
            target = by_title.get(ref)
            if target and target != p.paper_id:
                counts[target] += 1
    return counts


@dataclass
class Ranked:
    chunk: Chunk
    relevance: float
    cited_by: int
    final: float


def rerank(hits: list[tuple[Chunk, float]], counts: dict[str, int], *,
           citation_weight: float = 0.25, recency_weight: float = 0.05,
           diversity_penalty: float = 0.08, top_k: int = 5) -> list[Ranked]:
    if not hits:
        return []
    max_cite = max(counts.values()) or 1
    max_rel = max(s for _, s in hits) or 1.0
    years = [c.year for c, _ in hits]
    span = (max(years) - min(years)) or 1
    scored = []
    for chunk, rel in hits:
        cite = counts.get(chunk.paper_id, 0)
        score = ((1 - citation_weight) * (rel / max_rel)
                 + citation_weight * (cite / max_cite)
                 + recency_weight * ((chunk.year - min(years)) / span))
        scored.append(Ranked(chunk, rel, cite, score))
    # Greedy selection with a penalty for repeating a paper, so one paper cannot fill the list.
    chosen: list[Ranked] = []
    pool = scored[:]
    seen: dict[str, int] = {}
    while pool and len(chosen) < top_k:
        best = max(pool, key=lambda r: r.final - diversity_penalty * seen.get(r.chunk.paper_id, 0))
        pool.remove(best)
        best.final -= diversity_penalty * seen.get(best.chunk.paper_id, 0)
        seen[best.chunk.paper_id] = seen.get(best.chunk.paper_id, 0) + 1
        chosen.append(best)
    return sorted(chosen, key=lambda r: -r.final)
