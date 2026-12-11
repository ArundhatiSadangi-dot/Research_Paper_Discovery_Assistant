"""Conversation state: topic tracking, follow-up resolution, last results and a reading list."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field, asdict
from pathlib import Path

ANAPHORA = {"it", "its", "that", "this", "those", "these", "them", "they", "their", "there",
            "also", "more", "another", "same", "such"}
STOP = {"the", "a", "an", "of", "in", "on", "for", "and", "to", "is", "are", "what", "how",
        "why", "which", "do", "does", "can", "about", "me", "you", "tell", "show", "give"}


@dataclass
class Turn:
    user: str
    resolved_query: str
    intent: str
    reply: str


@dataclass
class ConversationState:
    topic: str = ""                                            # last standalone query
    last_sources: list[dict] = field(default_factory=list)     # [{n, paper_id, title}] of last reply
    reading_list: list[dict] = field(default_factory=list)     # [{paper_id, title}]
    turns: list[Turn] = field(default_factory=list)

    def content_words(self, text: str) -> list[str]:
        return [w for w in re.findall(r"[a-z][a-z\-]+", text.lower()) if w not in STOP]

    def is_follow_up(self, text: str) -> bool:
        low = text.lower().strip()
        words = set(re.findall(r"[a-z]+", low))
        return bool(self.topic) and (bool(words & ANAPHORA)
                                     or low.startswith(("what about", "how about", "and ", "also ")))

    def resolve(self, text: str) -> str:
        """Rewrite an elliptical follow-up into a standalone query using the stored topic.

        The new wording is repeated so it outweighs the carried-over topic during retrieval.
        """
        if self.is_follow_up(text):
            return f"{text} {text} {self.topic}".strip()
        return text

    def focus_papers(self) -> set[str]:
        """Papers cited in the previous reply; follow-ups are retrieved from these first."""
        return {s["paper_id"] for s in self.last_sources}

    def source(self, n: int) -> dict | None:
        return next((s for s in self.last_sources if s["n"] == n), None)

    def add_to_reading_list(self, src: dict) -> bool:
        if any(r["paper_id"] == src["paper_id"] for r in self.reading_list):
            return False
        self.reading_list.append({"paper_id": src["paper_id"], "title": src["title"]})
        return True

    def record(self, turn: Turn, *, topic: str | None = None) -> None:
        self.turns.append(turn)
        if topic is not None:
            self.topic = topic

    def save(self, path: Path) -> None:
        Path(path).write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "ConversationState":
        try:
            raw = json.loads(Path(path).read_text(encoding="utf-8"))
            raw["turns"] = [Turn(**t) for t in raw.get("turns", [])]
            return cls(**raw)
        except (FileNotFoundError, json.JSONDecodeError, TypeError):
            return cls()
