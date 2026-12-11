# Four-member demonstration and final submission guide

This is a rehearsal plan, not evidence that a recording or individual contribution exists.
Do not treat suggested presentation areas as proof of who implemented the baseline.

## Before recording

1. Each member confirms their real technical contributions, files/functions, commits and
   one challenge they personally resolved. Complete section 8 of REPORT.md truthfully.
2. Install dependencies using the README. Use the synthetic corpus only.
3. In the recording shell, disable optional network generation:
   `$env:RPDA_LLM_API_KEY = ''`. Do not show credentials, Git authentication or private tabs.
4. Run `python -m pytest -q` and `python evidence\run_scenarios.py`. Inspect all outputs,
   including N3's permission PASS / relevance FAIL qualification.
5. Arrange all four participants and recording consent. Record a real screen-and-voice
   session of 12-20 minutes using the institution's supported recording tool.
6. Choose presenters according to actual ownership; the order below is only a suggestion.

## Suggested 16-minute agenda

| Time budget | Content | Evidence to show |
|---|---|---|
| 00:00-01:00 | Coordinator: identify group, four members and Project #5 calculation | Cover and allocation |
| 01:00-02:00 | Startup, repository structure, selected L6 and L7-L8 capabilities | Real terminal, code tree, two architecture diagrams |
| 02:00-05:00 | Ingestion/index owner: identify own files, explain chunking and permission filtering, run a test | ingest(), VectorIndex, permitted.json, test_only_permitted_pdfs_are_indexed |
| 05:00-08:00 | Retrieval owner: identify own files, explain reranking, execute S1/S2 | Citation counts, ranked papers and cited answer |
| 08:00-11:00 | Answer/gap owner: identify own files, explain extraction and lexical validation, execute S4/N2/N3 | Real evidence quotes, abstention and known relevance failure |
| 11:00-14:00 | Dialogue/test owner: identify own files, execute S3/S5 and persistence | Follow-up context, saved paper, summary and test output |
| 14:00-15:00 | All members: briefly state their own challenge and resolution | Actual changes, matching commits |
| 15:00-16:00 | Coordinator: limitations, reproduce tests, show final links and snapshot | N3 caveat, report, repository tag |

Rebalance this agenda so all four members have meaningful personal explanation and
execution time. Replace planned times with actual timestamps after viewing the recording.

## Useful commands

Run these from the repository root. Start a fresh chat for each independent scenario.

```powershell
python -m rpda --trace
```

For the browser interface, run `python -m streamlit run rpda\app.py` from the repository
root and use the local URL printed by Streamlit. Each browser session has its own assistant
state.

Inside the chat:

```text
List papers
How does section-aware chunking affect retrieval?
reset
Find papers on dense versus sparse retrieval
reset
What is hallucination control in grounded answer generation?
What are its limitations?
Save 1 to my reading list
Show reading list
reset
What research gaps exist in multilingual retrieval?
reset
Find papers on reranking with citation signals
Summarize paper 1
reset
What is the capital of France?
reset
What does the restricted publisher preprint on proprietary benchmarks say?
quit
```

N3 should be discussed honestly: it excludes X1 but returns an unrelated permitted
passage. Do not edit the recording to imply successful abstention.

For persistence, use a dedicated demonstration file (not an existing user's state):

```powershell
python -m rpda --trace --state demo-state.json
```

Search, save a paper, type `quit`, restart the same command, and show the reading list.
Only remove the dedicated demo-state.json file afterward, if desired.

## After recording

- Upload to Microsoft Stream using an authorised institutional account.
- Check duration, audio, readable terminal text and all four member introductions.
- Have an authorised institutional viewer test playback; confirm faculty permissions
  without making the recording public or bypassing access controls.
- Add the actual URL and member timestamps to REPORT.md; reconcile names, roles and commits.
- Publish to the intended GitHub repository only after reviewing the report's student data.
- Add its actual URL to REPORT.md and test evaluator access.
- Rebuild the PDF: `python docs\build_report.py`. Review every page and both diagrams.
- Commit the final reviewed changes with truthful authorship and create an annotated
  `assignment-1` tag. Preserve the existing `phase1` tag; do not force-move it.
- Keep the same repository for Phase II. Do not claim Phase II work in this Phase I report.
