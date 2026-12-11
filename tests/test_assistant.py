import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "evidence"))

from rpda.agent import Assistant  # noqa: E402
from rpda.answer import validate  # noqa: E402
from rpda.ingest import IngestError, ingest  # noqa: E402
from rpda.memory import ConversationState  # noqa: E402
from rpda.rerank import Ranked, citation_counts  # noqa: E402
import run_scenarios  # noqa: E402

MANIFEST, PAPERS = ROOT / "data" / "permitted.json", ROOT / "data" / "papers"


@pytest.fixture(scope="module")
def corpus():
    return ingest(MANIFEST, PAPERS)


def test_only_permitted_pdfs_are_indexed(corpus):
    papers, chunks, warnings = corpus
    assert {p.paper_id for p in papers} == {f"P{i}" for i in range(1, 9)}
    assert all(c.paper_id != "X1" for c in chunks)
    assert any("X1.pdf" in w for w in warnings)


def test_chunks_are_section_aware(corpus):
    _, chunks, _ = corpus
    assert {"Abstract", "Results", "Limitations and Future Work"} <= {c.section for c in chunks}


def test_citation_counts(corpus):
    papers, _, _ = corpus
    counts = citation_counts(papers)
    assert counts["P1"] == 7 and counts["P4"] == 0


def test_validator_rejects_bad_citation(corpus):
    _, chunks, _ = corpus
    ev = [Ranked(chunks[0], 0.5, 0, 0.5)]
    good = chunks[0].text.split(". ")[0] + "."
    assert validate([(good, 1)], ev)
    assert not validate([(good, 2)], ev)
    assert not validate([("Completely invented unsupported claim about quantum banana.", 1)], ev)


def test_follow_up_detection():
    st = ConversationState(topic="chunking")
    assert st.is_follow_up("What are its limitations?")
    assert not st.is_follow_up("Define reranking")


def test_state_persistence(tmp_path):
    p = tmp_path / "s.json"
    bot = Assistant(MANIFEST, PAPERS, p)
    bot.handle("Find papers on citation reranking")
    assert Assistant(MANIFEST, PAPERS, p).state.topic


def test_missing_manifest():
    with pytest.raises(IngestError):
        ingest(ROOT / "missing.json", PAPERS)


@pytest.mark.parametrize("result", run_scenarios.run_all(), ids=lambda r: r["id"])
def test_scenarios(result):
    assert result["passed"], result["convo"]
