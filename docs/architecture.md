# Research Paper Discovery Assistant - Architecture

## System overview

The Research Paper Discovery Assistant is a conversational assistant that answers research
questions using only a curated, permitted set of papers, and cites the passage behind every
statement. It runs offline and deterministically by default; an OpenAI-compatible LLM can be
enabled optionally.

The code is organised in two packages:

| Package | Role | Entry point |
|---|---|---|
| `rpda/` | **The engine.** Ingestion, indexing, reranking, answering, gap analysis and conversation memory. Every response is produced here. | `python -m rpda`, `python -m streamlit run rpda\app.py` |
| `src/` | **A wrapper layer** around the engine (`src/orchestrator.py` delegates to `rpda.agent.Assistant`) that adds input validation, a typed error hierarchy and logging. It also contains standalone modular components that are unit-tested but **not called** on the live request path (see [Standalone `src/` modules](#standalone-src-modules)). | `python -m src.main` |

## End-to-end flow: from question to response

```mermaid
flowchart TD
    U([User]) --> UI

    subgraph UI[Interface layer]
        MAIN["src/main.py → src/app_interface.py<br/>python -m src.main"]
        CLI["rpda/__main__.py → rpda/cli.py<br/>python -m rpda"]
        WEB["rpda/app.py<br/>Streamlit web chat"]
    end

    MAIN --> ORCH
    CLI --> AGENT
    WEB --> AGENT

    subgraph WRAP[src/ wrapper layer]
        ORCH["src/orchestrator.py<br/>Orchestrator.process_query"]
        IP["src/input_processor.py<br/>validate_input"]
        EH["src/error_handler.py<br/>RPDAError hierarchy"]
        LG["src/logging_utils.py<br/>logs/rpda.log"]
        ORCH --> IP
        ORCH -.-> EH
        ORCH -.-> LG
    end

    ORCH -->|validated query| AGENT

    subgraph ENGINE[rpda/ engine]
        AGENT["rpda/agent.py<br/>Assistant.handle: guards + intent routing"]
        MEM["rpda/memory.py<br/>topic, follow-ups, reading list, JSON state"]
        ING["rpda/ingest.py<br/>permitted PDFs, section chunks, references"]
        IDX["rpda/index.py<br/>TF-IDF + FAISS IndexFlatIP"]
        RR["rpda/rerank.py<br/>citation graph, recency, diversity"]
        ANS["rpda/answer.py<br/>grounded answer, validation, abstention"]
        GAP["rpda/gap.py<br/>literature-gap analysis"]

        AGENT <--> MEM
        AGENT -->|startup| ING
        ING --> IDX
        ING -->|references| RR
        AGENT -->|search| IDX
        IDX -->|top-30 chunks| RR
        RR -->|top-k ranked chunks| ANS
        AGENT -->|gap intent| GAP
        GAP --> IDX
    end

    DATA[("data/permitted.json<br/>data/papers/*.pdf")] --> ING
    ANS -->|cited answer or abstention| AGENT
    GAP -->|gap report| AGENT
    AGENT -->|Reply| UI
    UI --> R([Response with citations])
```

The same flow as numbered steps:

```
 USER
  │ 1. types a question
  ▼
┌──────────────────────────────────────────────────────────────┐
│ INTERFACE   src/main.py → src/app_interface.py               │
│             rpda/cli.py   |   rpda/app.py (Streamlit)        │
└───────────────┬──────────────────────────────────────────────┘
                │ 2. raw text
                ▼
┌──────────────────────────────────────────────────────────────┐
│ WRAPPER     src/orchestrator.py   (src entry point only)     │
│   3. src/input_processor.py → validate_input                 │
│      errors → src/error_handler.py, logs → logging_utils.py  │
└───────────────┬──────────────────────────────────────────────┘
                │ 4. validated query
                ▼
┌──────────────────────────────────────────────────────────────┐
│ ENGINE      rpda/agent.py  (Assistant.handle)                │
│   5. clean text; reject empty / too long / prompt injection  │
│      / out-of-scope requests                                 │
│   6. route intent: help, reset, reading list, gaps,          │
│      summarize N, list papers, find papers, or question      │
│   7. rpda/memory.py → resolve follow-ups ("its limitations") │
└───┬───────────────┬───────────────────┬──────────────────────┘
    │ question/find │ gap intent        │ list / save / reset / summarize
    ▼               ▼                   ▼
 rpda/index.py   rpda/gap.py        rpda/memory.py + paper metadata
 8. TF-IDF+FAISS  facet coverage
    top-30 chunks across chunks
    │
    ▼
 rpda/rerank.py   9. relevance + citation count + recency,
                     diversity penalty → top-k
    │
    ▼
 rpda/answer.py  10. abstain if top relevance < 0.12
                 11. optional LLM, else extractive sentences + [n] citations
                 12. validate: citation index valid and ≥60% word overlap
                     with the cited passage (LLM fail → extractive;
                     extractive fail → abstain)
    │
    ▼
 rpda/agent.py   13. record turn in memory; save state if --state is set
    │
    ▼
 back to the interface → 14. RESPONSE WITH CITATIONS

STARTUP (once, when Assistant is created)
 data/permitted.json + data/papers/*.pdf
    → rpda/ingest.py  (only permitted PDFs; section-aware paragraph chunks;
                       reference lists parsed)
    → rpda/index.py   (TF-IDF vectors in a FAISS inner-product index)
    → rpda/rerank.py  citation_counts (in-corpus citation graph)
```

## Live modules (on the request path)

### Interface layer

| File | Responsibility |
|---|---|
| `src/main.py` | Entry point for `python -m src.main`; calls `app_interface.main`. |
| `src/app_interface.py` | Interactive CLI around `Orchestrator`; handles startup, the chat loop and shutdown. |
| `rpda/__main__.py`, `rpda/cli.py` | Entry point for `python -m rpda` (`--trace`, `--state`). Talks to `Assistant` directly. |
| `rpda/app.py` | Streamlit browser chat. Each browser session gets its own `Assistant` state. |

### `src/` wrapper layer

| File | Responsibility |
|---|---|
| `src/orchestrator.py` | `Orchestrator` builds an `rpda.agent.Assistant`, runs `validate_input`, calls `Assistant.handle`, converts `IngestError` to `DocumentLoadError`, and logs warnings and traces. |
| `src/input_processor.py` | `validate_input` checks the query before it reaches the engine. Also provides intent and entity helpers used by tests. |
| `src/error_handler.py` | `RPDAError` hierarchy: `DocumentLoadError`, `PreprocessingError`, `RetrievalError`, `ValidationError`, `ResponseGenerationError`, `MemoryError`, `ContextError`. |
| `src/logging_utils.py` | Shared logger that writes to `logs/rpda.log`. |

### `rpda/` engine

| File | Responsibility |
|---|---|
| `rpda/agent.py` | `Assistant`: input cleaning, guards (length, prompt injection, out-of-scope), intent routing, follow-up scoping, section cues (for example "limitations" boosts limitation sections), and recording each turn. |
| `rpda/ingest.py` | Loads only PDFs listed in `data/permitted.json` (PyMuPDF), creates section-aware paragraph chunks (short paragraphs under 120 characters are merged), and parses reference lists. Raises `IngestError` on manifest problems. |
| `rpda/index.py` | `VectorIndex`: TF-IDF embeddings (scikit-learn), L2-normalised and stored in a FAISS `IndexFlatIP`, so inner product equals cosine similarity. |
| `rpda/rerank.py` | `citation_counts` builds the in-corpus citation graph. `rerank` combines normalised relevance (0.75), citation count (0.25) and recency (0.05), then selects greedily with a per-paper diversity penalty (0.08). |
| `rpda/answer.py` | Abstains below a relevance threshold. Tries the optional LLM (`RPDA_LLM_API_KEY`), otherwise builds an extractive answer. `validate` checks each sentence's citation index and lexical overlap with the cited passage. Citations are renumbered for display. |
| `rpda/gap.py` | Literature-gap analysis: reports which facets of a topic are covered or missing across the chunks, and draws on limitation and future-work sections. |
| `rpda/memory.py` | `ConversationState`: turns, current topic, follow-up detection and resolution, last sources (for "paper N"), reading list, and JSON save and load. |

## Standalone `src/` modules

These modules are modular reference implementations of the same concepts. Unit tests
cover them (`tests/test_conversation.py`, `test_edge_cases.py`, `test_memory.py`,
`test_retrieval.py`), but **`src/orchestrator.py` does not call them**. Live responses
come from the `rpda/` counterpart shown.

| `src/` module | Concept | Live counterpart |
|---|---|---|
| `document_loader.py` | Load PDF and TXT files | `rpda/ingest.py` |
| `preprocessing.py` | Chunking and text cleaning | `rpda/ingest.py` |
| `retrieval.py` | TF-IDF cosine retrieval (NumPy) | `rpda/index.py` |
| `ranking.py` | Multi-signal reranking | `rpda/rerank.py` |
| `conversation_memory.py` | History, reading list, persistence | `rpda/memory.py` |
| `context_manager.py` | Context stack and follow-up tracking | `rpda/memory.py`, `rpda/agent.py` |
| `response_generator.py`, `prompts.py` | Answer, summary and gap generation; LLM prompt templates | `rpda/answer.py`, `rpda/gap.py` |
| `response_validator.py` | Citation and overlap checks | `rpda/answer.py` (`validate`) |

## Intents handled by `rpda/agent.py`

| User input (examples) | Intent | Modules used |
|---|---|---|
| `help` | help | agent |
| `reset` | reset | memory |
| `Save 1 to my reading list`, `Show reading list` | reading list | memory |
| `What research gaps exist in ...?` | gaps | gap, index |
| `Summarize paper 1` | summarize | memory (last sources) → that paper's Abstract, Results and Limitations chunks |
| `List papers` | list | ingest metadata, rerank citation counts |
| `Find papers on ...` | search | index → rerank |
| Any other question, including follow-ups | ask | memory → index → rerank → answer |

## Safety and validation

1. **Permission filtering:** `rpda/ingest.py` indexes only files listed in `data/permitted.json`.
   `data/papers/X1.pdf` is intentionally excluded and never reaches the index.
2. **Input guards:** `src/input_processor.py` (src entry point) and `rpda/agent.py` reject empty,
   overlong, prompt-injection and out-of-scope requests.
3. **Abstention:** `rpda/answer.py` abstains when the best relevance is below 0.12, or when no
   candidate answer passes validation.
4. **Output validation:** every sentence must cite a valid passage and share at least 60% of its
   content words with that passage. This is a lexical check, not an entailment guarantee.
5. **LLM fallback:** LLM output that fails validation is discarded and the extractive answer is used.
6. **Crash guard:** unexpected exceptions in routing return a polite error reply, so the chat loop
   never terminates.

Known limitation (scenario N3, see `evidence/test_results.md`): a query about the restricted
preprint correctly excludes X1, but returns an unrelated permitted passage instead of abstaining.

## Key technologies

- **Python 3**
- **PyMuPDF (`fitz`)**: PDF parsing
- **scikit-learn**: TF-IDF vectorisation
- **FAISS**: `IndexFlatIP` vector search (used in `rpda/index.py`)
- **NumPy**: vector operations
- **Streamlit**: browser interface
- **pytest**: tests

## Configuration

| Setting | Where | Effect |
|---|---|---|
| `RPDA_LLM_API_KEY` | environment | Enables optional LLM generation (off when unset or empty). |
| `RPDA_LLM_BASE_URL` | environment | OpenAI-compatible endpoint (default `https://api.openai.com/v1`). |
| `RPDA_LLM_MODEL` | environment | Model name (default `gpt-4o-mini`). |
| `--state <file>` | CLI flag | Persist conversation memory to a JSON file. |
| `--trace` | CLI flag | Print routing and retrieval trace information. |
| `MIN_RELEVANCE`, `MIN_SENTENCE_SCORE` | `rpda/answer.py` | Abstention and sentence-selection thresholds. |
| `citation_weight`, `recency_weight`, `diversity_penalty`, `top_k` | `rpda/rerank.py` | Reranking weights. |
| `MIN_CHARS` | `rpda/ingest.py` | Minimum paragraph length before merging. |

## Extension points

1. **Retrieval:** replace TF-IDF in `rpda/index.py` with dense embeddings while keeping the FAISS interface.
2. **Ranking:** add signals in `rpda/rerank.py`.
3. **Generation:** use another LLM provider through the `RPDA_LLM_*` settings in `rpda/answer.py`.
4. **Intents:** add a branch in `Assistant._route` in `rpda/agent.py`.
5. **Storage:** replace JSON persistence in `rpda/memory.py` with a database.
6. **Consolidation:** wire the standalone `src/` modules into `src/orchestrator.py`, or retire them in favour of `rpda/`.

## Future enhancements

1. Semantic (dense) retrieval to fix TF-IDF's vocabulary mismatch and the N3 relevance failure.
2. Cross-document relationship tracking and a graph database for citation networks.
3. Advanced query expansion.
4. Multi-language support.
5. Incremental, real-time document indexing.
