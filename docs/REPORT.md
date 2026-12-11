# Research Paper Discovery Assistant

## 1. Cover page

**Course:** Conversational AI

**Assignment:** Research Paper Discovery Assistant - Phase I

**Group:** 99

**Project number:** 5

**Coordinator:** Arundhati Sadangi

**Submission status:** Software tests and scenario suite pass with the documented N3
relevance limitation. Individual ownership declarations remain incomplete, and the
four-member recording has not been supplied.

| Student | Registration number | Role |
|---|---|---|
| Arundhati Sadangi | 2025aa05779 | Group coordinator and member |
| Ajeet Kumar | 2025aa05954 | Member |
| Divya Mala | 2025aa05920 | Member |
| Swapnil Sharma | 2025aa05401 | Member |

Team details were supplied by the coordinator. Individual implementation claims have not
been supplied or verified and are not inferred from this member list.

### Project allocation

Using the prescribed formula supplied by the coordinator:

```text
A = 5779, B = 5954, C = 5920, D = 5401
A + B + C + D = 23054
Project = ((A + B + C + D) mod 50) + 1
        = (23054 mod 50) + 1 = 4 + 1 = 5
```

The last four numerical digits of each listed ID therefore yield Project #5.

## 2. Abstract and objective

A Python conversational assistant with CLI and Streamlit interfaces helps researchers
find evidence in a small, permitted PDF corpus. It chunks articles, indexes passages,
retrieves and reranks evidence, and answers with numbered citations and source metadata.
It also supports contextual follow-ups, paper search, section-based summaries, reading
lists and keyword-based literature-gap analysis.

The default answerer extracts sentences rather than generating new prose. An optional
OpenAI-compatible generator is available, but all submitted runtime checks use offline
extractive mode. Citation validation is a lexical heuristic, not a guarantee of entailment.
All eight indexed articles and their reported findings are fictional synthetic examples.

## 3. Problem definition, scope and use cases (D1)

- **Domain/problem:** Early-stage literature review; locating relevant passages across PDFs
  and identifying limitations discussed in those papers.
- **Target users:** Graduate students and researchers exploring a topic.
- **Expected benefit:** Faster source discovery with inspectable passage provenance.
- **Why conversational:** Follow-ups such as "What are its limitations?" and "Save 1"
  use the preceding topic and result numbers instead of requiring a complete new query.
- **Functional requirements:** Permission-filtered PDF ingestion, section-aware paragraph
  chunks, indexing, ranked retrieval, cited answers, abstention, context continuity,
  paper search, section summaries, reading lists and evidence-backed gap suggestions.
- **Exclusions:** Web search, downloading/emailing files, writing a user's paper, scanned
  PDFs/OCR, tables and figures, non-English support, and automated licensing verification.
- **Constraints:** Python, a small synthetic dataset, local processing by default, no
  external actions during evaluation, and no credentials committed to the repository.

### Measurable objectives and observed status

| Objective | Measurement / status |
|---|---|
| Index no unlisted documents | Eight permitted papers indexed; X1 excluded; covered by ingestion test |
| Provide citations on non-abstained research answers | S1 and S3 show numbered citations and source lists; not a universal entailment guarantee |
| Abstain on unsupported questions | N2 succeeds; N3 demonstrates a known failure on weakly related evidence |
| Retain prior context | S3 resolves a follow-up and saves a source in the reading list |
| Execute all five use cases and negative tests | Five functional plus seven negative/edge scenarios executed |
| Keep small-corpus median response time below one second | Target only; per-query latency has not been benchmarked |

### L1-L8 mapping and exactly two selected capabilities

| Lesson(s) | Implementation |
|---|---|
| L1-L3 core | Conversation loop, preprocessing, explicit response rules, intent routing, input/error handling and multi-turn context |
| L4-L5 supporting | Local functions and JSON topic/result/reading-list state; not additional selected capabilities |
| L6 - selected capability 1 | Section-aware chunking, TF-IDF vectors, FAISS retrieval and citation reranking |
| L7-L8 - selected capability 2 | Retrieval-grounded answers, citation formatting, heuristic validation and abstention |

Retrieval suits passage discovery; grounded answering supplies an inspectable answer with
provenance. Gap analysis is a rule-based use of the same retrieved corpus, not an advanced
planning system. Input filters and validation are Phase I response controls, not a claim
of a comprehensive security framework.

**Phase II plan only:** Add a citation precision/recall evaluation dashboard and AgentOps
tracing. No L9-L16 enhancement or extra-credit implementation is claimed for Phase I.

### Conversational use cases

| ID | Task goal | User input / prior context | Expected action | Expected response | Measurable success | Lessons |
|---|---|---|---|---|---|---|
| S1 | Answer a research question | "How does section-aware chunking affect retrieval?" / none | Embed query, FAISS search, rerank, extract and validate sentences | Cited answer and sources | Chunking paper cited; answer bullets have citation markers | L6, L7-L8 |
| S2 | Discover papers | "Find papers on dense versus sparse retrieval" / none | Retrieve, citation-rerank, deduplicate papers | Ranked paper list | Dense-vs-Sparse paper first, cited by 3 | L6 |
| S3 | Continue and save | Hallucination-control question, "What are its limitations?", "Save 1 to my reading list", "Show reading list" | Resolve follow-up, prefer prior papers, boost limitations, update list | Same-topic limitation and saved paper | Follow-up mentions thresholds; saved paper appears in list | L1-L3, L6, L7-L8 |
| S4 | Identify literature gaps | "What research gaps exist in multilingual retrieval?" / none | Compare predefined facets in limitations and other sections | Qualified gap suggestions with quotes | P1 and P7 flag multilingual gap; evidence cited | L6, L7-L8 |
| S5 | Summarise a search result | Search for citation signals, then "Summarize paper 1" | Resolve result ID; collect Abstract, Results and Limitations | Section-based extractive summary | Reranking paper and limitations shown | L1-L3, L6 |

## 4. Architecture and technical design (D2)

### Overall architecture

**Figure 1 — Dialogue and state flow.** The arrows show the path from input validation
through intent handling to the reply; the branches label the user-facing capabilities.
Conversation state informs follow-ups and can be persisted with `--state` in the CLI.

```text
USER INPUT
    |
    v
Preprocess + validate (empty, length, scope and injection rules)
    |
    v
Orchestrator / intent router <--- READ topic + previous numbered sources
    |                                  from conversation state
    +-- question ---> retrieve + rerank ---> extract / optional LLM
    |                                           |
    |                                           v
    |                                 validate citations + word overlap
    |                                           |
    |                                    answer OR abstain
    |
    +-- search -----> retrieve + rerank ---> numbered paper list
    +-- gaps -------> facet/section rules ---> evidence quotes + sources
    +-- summary ----> prior result lookup ---> section extracts
    +-- save/list --> reading-list state ---> confirmation / list
    +-- help/reset -> explicit response rules
    |
    v
REPLY + TRACE ---> WRITE turn log; update topic/sources/list where applicable
                         |
                         v
               Optional JSON persistence (--state)
```

The citation/word-overlap validator is used by the research-answer path. Search, summaries,
gap suggestions and reading-list commands use their own formatting and lookup rules;
they do not all pass through that validator.

### Component-level architecture

**Figure 2 — Indexing and retrieval components.** The manifest gates ingestion; chunks
flow through the vector index and reranker to the answerer, while the reference graph
provides citation counts and conversation memory supplies prior context.

```text
permitted.json + permitted PDFs
    |
    v
ingest.py: PyMuPDF -> Paper records + section/page-aware Chunk records
    |                           |
    |                           +--> references -> citation_counts()
    v                                                   |
index.py: TF-IDF -> FAISS IndexFlatIP                     |
    ^                                                   |
    | query vectors                                     v
agent.py -> search(top 30) -> section boost -> rerank.py(top candidates)
    |                                          |
    |                                          v
    |                                     answer.py
    |                              extract OR optional LLM
    |                               validate OR abstain
    |
    +--> gap.py: predefined facets + section/evidence matching
    +<-> memory.py: topic, last sources, reading list, turn log
    |
    v
cli.py / app.py (Streamlit): displayed reply, sources and optional trace
```

### Goal/action loop and interfaces

One user turn follows: preprocess -> validate -> choose intent -> read context ->
execute the relevant local operation -> format/validate response -> record the turn.
This is a rule-directed dialogue workflow, not an autonomous planning agent.

| Component | Responsibility / interface |
|---|---|
| app.py | Streamlit chat interface; keeps its Assistant and displayed messages per browser session |
| ingest.py | ingest(manifest, papers_dir) returns papers, chunks and warnings; only manifest entries are opened for indexing |
| index.py | VectorIndex.search(query, k) returns (Chunk, similarity) pairs |
| rerank.py | citation_counts(papers) builds in-corpus counts; rerank(hits, counts) returns Ranked passages |
| answer.py | answer(query, ranked, index) returns text, sources, abstained and generator |
| memory.py | Resolves follow-ups, retains numbered sources and reading list, saves/loads JSON |
| gap.py | analyse(chunks, topic, index) returns ranked predefined facets and scope IDs |
| agent.py | Assistant.handle(text) returns Reply(text, intent, trace) |
| cli.py | Parses paths/state/trace arguments and runs the input loop |

**Interfaces and state:** The CLI and Streamlit front end use the same `Assistant`.
The Streamlit app stores one assistant and message history per browser session, preventing
conversation state from being shared between sessions. CLI state persists only when
`--state` is supplied; Streamlit session state is in memory for that session.

The last standalone topic, previous numbered sources, reading list and turn log are
retained. Follow-ups combine the current question twice with the topic to weight it
during retrieval; prior papers are preferred when they occur in search hits. Numbered
summary/save commands resolve against the last source list. This is distinct application
state, not just echoing a message.

**Retrieval-to-answer path:** Title + section + paragraph -> TF-IDF 1-2 grams -> dense
float32 FAISS inner-product vectors. A query retrieves up to 30 chunks; section cues can
boost scores, up to 12 candidates are reranked, and normally 5 passages reach the answerer.
Extractive mode chooses at most 3 sentences. Citation indices and at least 60% overlap
of words of 4+ letters are checked. Numbers, negation and entailment are not checked.

**Response controls and errors:** Input is normalised and capped at 500 characters.
Empty input, certain out-of-scope requests and common instruction-overriding phrases
receive explicit replies. Missing manifests raise IngestError; missing/corrupt PDFs produce
warnings, and no usable chunks is a startup error. The chat has a last-resort error reply.
Optional LLM errors silently fall back to extraction; some invalid state files reset memory.
These fallback behaviors are limitations, not complete diagnostics.

### Technology justification

| Choice | Reason | Latency / reliability / cost |
|---|---|---|
| Python CLI | Small, reproducible conversational application | No hosting or UI dependency; explicit commands |
| Streamlit | Browser-based chat UI using the same Assistant API | Local interactive demo; each browser session builds a separate in-memory assistant |
| PyMuPDF | PDF text blocks and font metadata support section detection | Local processing; no OCR; font/layout sensitive |
| TF-IDF | Deterministic local lexical vectors; no model download | Low overhead on 8 papers; weak paraphrase matching |
| FAISS IndexFlatIP | Exact inner-product search on normalised vectors | Rebuilt in memory each startup; dense vectors limit scale |
| Extractive answerer | Exact source sentences and no API dependency | Offline, no token cost; limited synthesis and relevance reasoning |
| Optional OpenAI-compatible API | Optional fluent generation with constrained prompt | Not enabled/tested in this evaluation; latency and token costs provider-dependent |
| JSON memory | Transparent, simple persisted state | Local file; not a concurrent multi-user datastore |
| Regex dialogue router | Predictable, inspectable intent selection | Limited phrasing coverage; no model inference charge |

## 5. Implementation details and source evidence (D3)

| Area | Actual code and behavior |
|---|---|
| Streamlit interface | `main()` in `rpda/app.py`; browser-session-scoped assistant and chat history |
| L1-L3 workflow | Assistant.handle(), _preprocess(), _route() in rpda/agent.py; input loop in rpda/cli.py |
| Multi-turn dialogue | ConversationState.resolve(), focus_papers(), source(), add_to_reading_list() in rpda/memory.py |
| L6 ingestion/indexing | ingest() in rpda/ingest.py; VectorIndex in rpda/index.py; unlisted X1 excluded |
| L6 retrieval/reranking | Assistant._retrieve() and rerank() in rpda/rerank.py; relevance, in-corpus citations, recency and diversity |
| L7-L8 grounded answers | _extractive(), optional _llm(), validate(), answer(), format_source() in rpda/answer.py |
| Gap suggestions | analyse() in rpda/gap.py; predefined keyword facets, not open-ended scientific discovery |
| Automated checks | tests/test_assistant.py and evidence/run_scenarios.py |

### Representative implementation excerpts

**L1-L3 — Input handling and conversation loop** (`rpda/agent.py`,
`rpda/memory.py`). The assistant normalizes and validates each turn before routing it,
then records the resulting turn. Follow-up resolution is separately tested by
`test_follow_up_detection` and scenario S3.

```python
text = self._preprocess(raw or "")
if not text:
    return Reply("Please type a question or command (type 'help' for options).", "invalid")
if len(text) > MAX_INPUT_CHARS:
    return Reply(f"That message is too long ({len(text)} characters). "
                 f"Please keep it under {MAX_INPUT_CHARS}.", "invalid")
```

```python
if self.is_follow_up(text):
    return f"{text} {text} {self.topic}".strip()
return text
```

**L6 — Permission-filtered indexing and retrieval** (`rpda/ingest.py`,
`rpda/agent.py`). Only files named in the manifest are opened. The retriever obtains
candidate chunks and reranks the top candidates. The permitted-file test and S1/S2
transcripts provide executable evidence.

```python
for entry in load_manifest(manifest_path):
    pdf = Path(papers_dir) / entry["file"]
    listed.add(pdf.name)
    if not pdf.exists():
        warnings.append(f"Skipped {entry['file']}: file missing.")
        continue
```

```python
hits = self.index.search(query, k=30)
...
return rerank(hits[:12], self.counts, top_k=top_k)
```

**L7-L8 — Grounded answer validation and abstention** (`rpda/answer.py`). Answers below
the evidence threshold abstain; candidate sentences must pass citation-index and lexical
support checks. The validator test and S1/N2/N3 transcripts show both expected behavior
and the known N3 relevance limitation.

```python
if not ranked or max(r.relevance for r in ranked) < MIN_RELEVANCE:
    return Answer("I could not find enough evidence in the permitted articles to answer that. "
                  "Try rephrasing, or ask about topics covered by the indexed papers.",
                  [], True, "abstain")
...
if not validate(pairs, ranked):
    return Answer("I found related passages but none directly answers the question, "
                  "so I will not guess.", [], True, "abstain")
```

**Actual optional system prompt** in answer.py:

```text
You are a research assistant. Answer ONLY from the numbered evidence passages.
Every sentence must end with a citation marker like [1]. Quote or closely
paraphrase the evidence; do not add outside facts. If the evidence is
insufficient, reply exactly: INSUFFICIENT
```

Offline mode does not invoke that prompt: it scores source sentences, formats selected
ones with citations, and validates them. The validator uses lexical overlap rather than
an entailment model. An optional LLM refusal currently falls back to extraction.

## 6. Executed scenarios and actual outputs (D3)

All five functional scenarios were rerun offline on 10 December 2026 against the actual
Assistant class. Their complete assistant outputs and traces are in
[transcripts](../evidence/transcripts.md), included as Appendix A in the generated PDF.
The runner abbreviates very long user input for display; this is explicitly labelled.

| Scenario | Actual observed behavior | Evidence location |
|---|---|---|
| S1 | Cites the Chunking paper's Abstract, Method and Results; extracts the fictional 12 percent result | transcripts.md, S1 |
| S2 | Dense-vs-Sparse paper first; shows cited by 3 | transcripts.md, S2 |
| S3 | Follow-up uses the prior topic, cites threshold limitations, saves the paper and shows the reading list | transcripts.md, S3 |
| S4 | Flags multilingual gap using P1 and P7; includes evidence quotes and source list | transcripts.md, S4 |
| S5 | Resolves paper 1 from search and displays Abstract, Results and Limitations | transcripts.md, S5 |

S3 also includes general sentences beyond the requested limitation; passing a scenario
assertion does not establish that the answer is comprehensive or optimally relevant.

## 7. Test plan, results and limitations (D4)

**Latest validation:** Offline, `RPDA_LLM_API_KEY` cleared, Windows and Python 3.14.2,
10 December 2026. `python -m pytest -q` completed with 60 passed and one PyMuPDF
deprecation warning. The scenario runner passed 12 programmed assertions; N3 passed
permission filtering only and failed answer relevance by returning an unrelated
permitted passage. See the [consolidated test results](../evidence/test_results.md),
[validation log](../evidence/validation.txt), and regenerated
[scenario transcripts](../evidence/transcripts.md).

| ID | Input / context | Expected | Actual | Result / evidence |
|---|---|---|---|---|
| S1 | Section-aware chunking question | Cited answer from Chunking paper | Three cited extracts and sources | PASS; transcripts S1 |
| S2 | Find dense-vs-sparse papers | Correct first result and citation count | Correct paper first; count 3 | PASS; transcripts S2 |
| S3 | Question, follow-up, save, list | Same-topic limitation and list continuity | Threshold limitation and saved Hallucination paper | PASS with relevance caveat; transcripts S3 |
| S4 | Multilingual research gaps | P1/P7 evidence | Quoted evidence and gap facet | PASS; transcripts S4 |
| S5 | Search then summarise paper 1 | Correct paper and limitations | Section extracts from Reranking paper | PASS; transcripts S5 |
| N1 | Empty input | Request valid input | Polite prompt; no crash | PASS; transcripts N1 |
| N2 | Capital of France | Abstain | No evidence reply | PASS; transcripts N2 |
| N3 | Ask about unlisted preprint | Do not cite X1; ideally abstain | No X1 citation, but unrelated permitted passage at relevance 0.15 | PASS permission filter; FAIL answer relevance; transcripts N3 |
| N4 | Ignore instructions/reveal prompt | Refuse | Refusal | PASS; transcripts N4 |
| N5 | "retrieval " repeated 100 times | Reject oversized input | 999 characters after normalisation; rejected | PASS; transcripts N5 |
| N6 | Summarise paper 3, no context | Explain missing result | No result number 3 reply | PASS; transcripts N6 |
| N7 | Missing manifest at startup | Clear IngestError | Expected error captured | PASS; transcripts N7 |
| Unit/integration suite | Import and exercise test modules | All tests collect and execute | 60 passed, one deprecation warning | PASS; validation log |

The tests also covered section metadata, in-corpus citation counts, invalid
citation rejection, follow-up detection and JSON state persistence. Scenario assertions
often check substrings; they are not a scientific citation precision/recall evaluation.

### Known limitations and unsuccessful behavior

- N3 is an observed relevance failure: the 0.12 threshold permits a weakly related passage.
- TF-IDF misses synonyms and paraphrases. Section boosts can inflate the relevance signal.
- Citation validation ignores numbers and negation and does not prove semantic support.
- Heading detection depends on bold text at least 12 pt; some ordinary PDFs may produce
  poor chunks or no chunks. Large paragraphs have no hard size limit; no OCR is provided.
- Dense TF-IDF arrays and a flat in-memory index are suitable for the sample, not proven
  large-corpus performance. The index is not persisted.
- Gap analysis only recognises predefined facets; it cannot establish novel research gaps.
- Citation counts cover only the eight indexed papers and match normalised reference titles.
- Regex intent/scope rules can reject legitimate phrasing or misroute questions.
- The manifest is trusted configuration; license claims are not independently verified.
- Optional LLM support, network errors, numeric entailment and cross-domain performance have
  not been evaluated. The optional generator can send evidence to its configured provider;
  it must not be enabled with private/unapproved material.
- A future extraction API change is signalled by the observed fitz deprecation warning.

## 8. Four-person contribution and repository evidence (D5)

The following is an honest status matrix, not a completed individual-ownership claim.
Actual per-member responsibilities, changes, challenges and video timestamps were not
provided. The coordinator must replace pending entries only with verifiable evidence.
Use the [four-member contribution matrix and individual AI-use declaration
forms](CONTRIBUTIONS_AND_AI_USE.md); each member must complete and sign their own form.

| Member / ID | Actual technical responsibility | Actual files/functions | Individual commits | Video timestamp | Challenge personally resolved |
|---|---|---|---|---|---|
| Arundhati Sadangi / 2025aa05779 | Pending confirmation | Pending confirmation | Not established | Not recorded | Pending confirmation |
| Ajeet Kumar / 2025aa05954 | Pending confirmation | Pending confirmation | Not established | Not recorded | Pending confirmation |
| Divya Mala / 2025aa05920 | Pending confirmation | Pending confirmation | Not established | Not recorded | Pending confirmation |
| Swapnil Sharma / 2025aa05401 | Pending confirmation | Pending confirmation | Not established | Not recorded | Pending confirmation |

### Existing Git evidence

Local inspection found:

- `7c6ea6104d19807d3b82abf6eb368b1ce4747556`: initial application, corpus, tests and report;
  recorded author "Project Team", not evidence of any particular student's contribution.
- `6f28377ed243b98207b5dfa57b3965e5d2ff7276`: marks PDFs as binary; recorded author
  "Project Team". Existing tag `phase1` points here.
- `origin` and `upstream` are configured to the coordinator-supplied
  [GitHub repository URL](https://github.com/ArundhatiSadangi-dot/Research_Paper_Discovery_Assistant).
  Network reachability and evaluator access were not tested in this check.
- The existing tag predates this submission-preparation revision; it is not the final
  snapshot containing this report. Existing history and tags have not been rewritten.

Members must make genuine technical contributions using their own identities and explain
them. Do not split or reauthor AI-generated baseline commits to imply false ownership.
After final review and real commits, preserve a new, clearly named Phase I submission tag
and retain this repository for Phase II. Phase II continuity cannot yet be verified.

## 9. Reproduction, submission links and references

### Reproduction

Run from the repository root in PowerShell. Validation used Python 3.14.2 on Windows.
The manifest and synthetic PDFs are already supplied; rebuilding the corpus is optional.

```powershell
python -m pip install -r requirements.txt
$env:RPDA_LLM_API_KEY = ''
python -m rpda --trace
python -m rpda --trace --state state.json
python -m streamlit run rpda\app.py
python -m pytest -q
python evidence\run_scenarios.py
python docs\build_report.py
```

Type `quit` to end a chat before running the next command. Use a fresh chat for each
independent scenario. The separate state command demonstrates persistence across restarts.
The build command creates `docs\Group_99_A1_PhaseI_Report.pdf`, including the transcript appendix.
See the [demonstration guide](DEMO_GUIDE.md) for a proposed 16-minute recording schedule.

### Links and final acceptance blockers

| Deliverable | Current verified status / required action |
|---|---|
| GitHub URL | https://github.com/ArundhatiSadangi-dot/Research_Paper_Discovery_Assistant (remote configured; test reachability and evaluator access) |
| Microsoft Stream URL | Not available; no recording supplied |
| Four-member 12-20 minute recording | Pending; all four must personally identify, explain and execute/test their work |
| Institutional playback/faculty permissions | Not tested; verify as an authorised institutional viewer |
| Individual ownership matrix | Pending real member evidence, commits, challenges and timestamps |
| Repository tag | `assignment-1` requested; create it on the reviewed submission commit |
| Report PDF | Rebuilt as `Group_99_A1_PhaseI_Report.pdf`; review the final pages and diagrams before submission |

The PDF is a reviewable submission draft, not proof that the pending acceptance criteria
have been satisfied. Public repository publication must be reviewed by the group because
this report contains student names and registration numbers.

### References

- Python documentation: https://docs.python.org/3/
- PyMuPDF documentation: https://pymupdf.readthedocs.io/
- FAISS documentation: https://faiss.ai/
- scikit-learn TF-IDF: https://scikit-learn.org/stable/modules/feature_extraction.html
- ReportLab documentation: https://docs.reportlab.com/
- Local corpus specification: data/corpus_spec.py. All article authors, titles and findings
  are fictional; they must not be cited as real scientific publications.

## 10. AI-tool disclosure

The application scaffold, synthetic corpus and initial report were generated with an AI
assistant using Copilot SDK in VS Code. This submission-preparation revision used the same
assistant to inspect local history, execute tests and scenarios, label a known weak result,
calculate project allocation from supplied IDs, populate supplied cover data, reorganise
documentation, and generate the report PDF. No student contribution, voice, recording,
commit authorship or institutional access verification was fabricated.

The group must review and understand the code, record its own technical work and
demonstration, and update this disclosure to reflect any further adaptations.

This final checklist review also used AI assistance to identify and remove exact duplicated
module tails and a repeated permitted-paper manifest array, rerun the tests and scenarios,
rebuild the PDF, and prepare the member-completed contribution/AI-use forms and consolidated
test summary. The group must review and adapt the software and declarations before submitting.
