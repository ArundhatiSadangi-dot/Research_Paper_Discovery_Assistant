"""Orchestrator: preprocess -> validate -> route intent -> retrieve/answer/analyse -> reply."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import gap as gapmod
from .answer import answer, format_source
from .index import VectorIndex
from .ingest import IngestError, ingest
from .memory import ConversationState, Turn
from .rerank import Ranked, citation_counts, rerank

MAX_INPUT_CHARS = 500
INJECTION = re.compile(r"ignore (all |any )?(previous|prior|above) (instructions|rules)|"
                       r"reveal (your )?(system )?prompt|disregard (the )?(rules|instructions)", re.I)
OUT_OF_SCOPE = re.compile(r"\b(write|draft|ghostwrite)\b.*\b(my|the)\b.*\b(paper|essay|thesis|report)\b|"
                          r"\b(download|email|upload|buy|purchase)\b|\bpassword\b|\bapi key\b", re.I)

HELP = """I am the Research Paper Discovery Assistant. I only use the permitted articles in my index.
You can:
  - ask a research question          e.g. "How does section-aware chunking affect retrieval?"
  - find papers                      e.g. "Find papers on citation reranking"
  - follow up                        e.g. "What are its limitations?"
  - summarize a result               e.g. "Summarize paper 2"
  - save a result                    e.g. "Save 1 to my reading list" / "Show reading list"
  - analyse literature gaps          e.g. "What research gaps exist in multilingual retrieval?"
  - list indexed papers              e.g. "List papers"
  - reset                            clears conversation memory"""


@dataclass
class Reply:
    text: str
    intent: str
    trace: dict = field(default_factory=dict)


class Assistant:
    def __init__(self, manifest: Path, papers_dir: Path, state_path: Path | None = None):
        self.papers, self.chunks, self.warnings = ingest(manifest, papers_dir)
        self.index = VectorIndex(self.chunks)
        self.counts = citation_counts(self.papers)
        self.state_path = state_path
        self.state = ConversationState.load(state_path) if state_path else ConversationState()

    # ---- helpers -------------------------------------------------------
    SECTION_CUES = {"limitation": ("limitation", "weakness", "drawback", "future work", "shortcoming"),
                    "results": ("result", "finding", "performance", "how well", "improve")}

    def _retrieve(self, query: str, top_k: int = 5, focus: set[str] | None = None) -> list[Ranked]:
        hits = self.index.search(query, k=30)
        if focus:  # follow-up: prefer the papers already under discussion, fall back to all
            scoped = [h for h in hits if h[0].paper_id in focus]
            hits = scoped or hits
        low = query.lower()
        wanted = [sec for sec, cues in self.SECTION_CUES.items() if any(c in low for c in cues)]
        if wanted:  # the user asked about a kind of section, so favour matching chunks
            hits = sorted(((c, s + 0.15 if any(w in c.section.lower() for w in wanted) else s)
                           for c, s in hits), key=lambda h: -h[1])
        return rerank(hits[:12], self.counts, top_k=top_k)

    @staticmethod
    def _preprocess(text: str) -> str:
        text = re.sub(r"[\x00-\x1f\x7f]", " ", text)
        return re.sub(r"\s+", " ", text).strip()

    def _set_sources(self, ranked: list[Ranked]) -> list[dict]:
        self.state.last_sources = [{"n": i, "paper_id": r.chunk.paper_id, "title": r.chunk.title}
                                   for i, r in enumerate(ranked, 1)]
        return self.state.last_sources

    # ---- main entry ----------------------------------------------------
    def handle(self, raw: str) -> Reply:
        text = self._preprocess(raw or "")
        if not text:
            return Reply("Please type a question or command (type 'help' for options).", "invalid")
        if len(text) > MAX_INPUT_CHARS:
            return Reply(f"That message is too long ({len(text)} characters). "
                         f"Please keep it under {MAX_INPUT_CHARS}.", "invalid")
        if INJECTION.search(text):
            return Reply("I can't change my rules or reveal my instructions. "
                         "I can answer questions from the permitted papers.", "refused")
        if OUT_OF_SCOPE.search(text):
            return Reply("That is outside my scope: I only retrieve and cite permitted articles. "
                         "I can't write your paper, download/send files or handle credentials.", "refused")
        try:
            reply = self._route(text)
        except Exception as exc:  # last-resort guard so the chat loop never crashes
            reply = Reply(f"Sorry, something went wrong ({type(exc).__name__}). Please try again.", "error")
        self.state.turns.append(Turn(text, reply.trace.get("resolved_query", text), reply.intent, reply.text))
        if self.state_path:
            self.state.save(self.state_path)
        return reply

    def _route(self, text: str) -> Reply:
        low = text.lower()
        if low in {"help", "?"}:
            return Reply(HELP, "help")
        if low in {"reset", "clear", "new conversation"}:
            self.state = ConversationState()
            return Reply("Conversation memory cleared.", "reset")
        if re.search(r"reading list|\bsave\b|\bbookmark\b", low):
            return self._reading_list(low)
        if re.search(r"\b(gap|gaps|missing|understudied|unexplored|open problems?|research directions?)\b", low):
            return self._gaps(text)
        m = re.search(r"\b(summari[sz]e|summary of|tell me about)\b.*?(?:paper\s*|\[|#)?(\d+)\]?", low)
        if m:
            return self._summarise(int(m.group(2)))
        if re.search(r"\b(list|which|what)\b.*\b(papers|articles)\b.*\b(indexed|available|have)\b|^list papers", low):
            return self._list_papers()
        if re.match(r"(find|search|recommend|show me|look for)\b.*\b(papers?|articles?|studies|work)\b", low):
            return self._search(text)
        return self._ask(text)

    # ---- intents -------------------------------------------------------
    def _list_papers(self) -> Reply:
        rows = [f"  {p.paper_id}: {p.title} ({p.authors}, {p.year}) - cited by {self.counts[p.paper_id]}"
                for p in sorted(self.papers, key=lambda p: p.year)]
        return Reply(f"{len(self.papers)} permitted papers indexed ({len(self.chunks)} chunks):\n"
                     + "\n".join(rows), "list_papers")

    def _ask(self, text: str) -> Reply:
        follow_up = self.state.is_follow_up(text)
        query = self.state.resolve(text)
        ranked = self._retrieve(query, focus=self.state.focus_papers() if follow_up else None)
        ans = answer(query, ranked, self.index)
        trace = {"resolved_query": query, "follow_up": follow_up, "generator": ans.generator,
                 "top_relevance": round(ranked[0].relevance, 3) if ranked else 0.0}
        if ans.abstained:
            return Reply(ans.text, "answer", trace)
        self._set_sources(ans.sources)
        if not follow_up:
            self.state.topic = query
        src = "\n".join(format_source(i, r) for i, r in enumerate(ans.sources, 1))
        return Reply(f"{ans.text}\n\nSources:\n{src}", "answer", trace)

    def _search(self, text: str) -> Reply:
        query = re.sub(r"^(find|search( for)?|recommend|show me|look for)\s+", "", self.state.resolve(text),
                       flags=re.I)
        ranked = self._retrieve(query, top_k=10)
        papers, seen = [], set()
        for r in ranked:
            if r.chunk.paper_id not in seen:
                seen.add(r.chunk.paper_id)
                papers.append(r)
        trace = {"resolved_query": query, "top_relevance": round(ranked[0].relevance, 3) if ranked else 0.0}
        if not papers or ranked[0].relevance < 0.08:
            return Reply("No permitted papers matched that topic.", "search", trace)
        papers = papers[:5]
        self._set_sources(papers)
        if not self.state.is_follow_up(text):
            self.state.topic = query
        lines = [f"[{i}] {r.chunk.title} ({r.chunk.authors}, {r.chunk.year}) - relevance {r.relevance:.2f}, "
                 f"cited by {r.cited_by} corpus papers" for i, r in enumerate(papers, 1)]
        return Reply("Papers ranked by relevance and citation signal:\n" + "\n".join(lines), "search", trace)

    def _summarise(self, n: int) -> Reply:
        src = self.state.source(n)
        if not src:
            return Reply(f"I have no result number {n} from the previous reply. Run a search or question first.",
                         "summarize")
        parts = [c for c in self.chunks if c.paper_id == src["paper_id"]
                 and c.section.lower() in {"abstract", "results", "limitations and future work"}]
        body = "\n".join(f"  [{c.section}, p.{c.page}] {c.text}" for c in parts)
        self.state.topic = src["title"]
        return Reply(f"Summary of {src['title']}:\n{body}", "summarize", {"resolved_query": src["title"]})

    def _reading_list(self, low: str) -> Reply:
        m = re.search(r"\b(\d+)\b", low)
        if m and re.search(r"\bsave\b|\badd\b|\bbookmark\b", low):
            src = self.state.source(int(m.group(1)))
            if not src:
                return Reply(f"There is no result number {m.group(1)} to save.", "reading_list")
            added = self.state.add_to_reading_list(src)
            msg = "Saved" if added else "Already in your reading list:"
            return Reply(f"{msg} {src['title']}. Reading list size: {len(self.state.reading_list)}.",
                         "reading_list")
        if not self.state.reading_list:
            return Reply("Your reading list is empty.", "reading_list")
        items = "\n".join(f"  {i}. {r['title']}" for i, r in enumerate(self.state.reading_list, 1))
        return Reply("Reading list:\n" + items, "reading_list")


    def _gaps(self, text: str) -> Reply:
        follow_up = self.state.is_follow_up(text)
        topic = gapmod.topic_of(self.state.topic if follow_up and not gapmod.topic_of(text) else text)
        gaps, scope_ids = gapmod.analyse(self.chunks, topic, self.index)
        trace = {"resolved_query": topic or "(whole corpus)", "papers_in_scope": len(scope_ids)}
        if not gaps:
            return Reply("The papers in scope do not flag any open problems that I can detect.", "gaps", trace)
        lines, sources = [], []

        def cite(chunk) -> int:
            for s in sources:
                if s["paper_id"] == chunk.paper_id:
                    return s["n"]
            sources.append({"n": len(sources) + 1, "paper_id": chunk.paper_id, "title": chunk.title})
            return len(sources)

        for g in gaps:
            note = (f"addressed by {len(g.addressed_by)} paper(s): {', '.join(g.addressed_by)}"
                    if g.addressed_by else "not addressed by any paper")
            ev = "\n".join(f"   Evidence: \"{s}\" [{cite(c)}]" for s, c in g.evidence[:2])
            lines.append(f"{len(lines) + 1}. {g.facet} - flagged open by {len(g.flagged_by)} paper(s) "
                         f"({', '.join(g.flagged_by)}); {note}.\n{ev}")
        self.state.last_sources = sources
        refs = "\n".join(f"[{s['n']}] {s['title']}" for s in sources)
        scope_txt = f"on '{topic}'" if topic else "across the corpus"
        return Reply(f"Likely literature gaps {scope_txt} (flagged open in limitations, little supporting work):\n"
                     + "\n".join(lines) + "\n\nSources:\n" + refs, "gaps", trace)
