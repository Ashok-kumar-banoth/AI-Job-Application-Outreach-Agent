# Evidence-Driven Job Matching and Responsible Outreach

A candidate-side job discovery and draft preparation copilot. It ranks user-supplied jobs, explains supported skills and gaps, and creates evidence-constrained drafts. No scraping, automatic applications, bulk sending, or automatic unsolicited outreach. The original eight-node July 2026 prototype remains in Git history at `baea1ec2`; its automatic-send path and PII-rich logs are removed from the current tree.

## Quick start (Windows PowerShell, Python 3.11)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-semantic.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m outreach.benchmark --output results/local_offline.json --compare results/linux_offline.json
.\.venv\Scripts\python.exe -m outreach.download_model --directory models/minilm
.\.venv\Scripts\python.exe -m outreach.benchmark --model-dir models/minilm --output results/local_dense.json --compare results/linux_dense.json
.\.venv\Scripts\python.exe -m outreach.faults --output results/local_faults.json
.\.venv\Scripts\python.exe -m streamlit run dashboard.py
```

For Linux use `python -m venv .venv` and `.venv/bin/python`. The base requirements support fully offline testing; semantic model download is explicit, pinned to an upstream revision and verified against SHA-256. MiniLM uses CPU ONNX Runtime (mask-aware mean pooling). No model bytes are committed. The public upstream model is Apache-2.0; see [model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2).

Run `python app.py` for a synthetic terminal demo; select an ID, review a draft and enter an example.invalid recipient for mock delivery. Use `--resume private/resume.pdf --name "Your Name" --jobs private/jobs.json` for local input. Job JSON is an array of objects with id, company, title, description (see benchmark data for examples). Only selected resume lines become reviewed evidence; unknown qualifications remain unknown. Optional `--model-dir models/minilm` enables dense ranking. The CLI defaults to BM25 offline and dense when available, based on development nDCG@5, not test model selection. The dashboard starts with a fictional guided demo, with separate profile entry (paste or text-based PDF), structured job fields, reviewed evidence, ranking comparison, skill-gap explanations, draft validation and mock-only delivery. Enable MiniLM in the sidebar only after the pinned local model is installed. No automatic transmission. [Recording walkthrough](docs/demo.md).

Optional Groq planning via `--groq-model MODEL` requires a local GROQ_API_KEY env var and explicit consent before sending selected role-related resume excerpts to the provider. It returns evidence IDs and a fixed opening index, not free-form factual claims. No live LLM call is required for evaluation.

Optional Gmail delivery is deliberately outside the graph. Only a user-supplied resume and explicitly permitted recipient are supported; install requirements-gmail.txt and supply a locally provisioned Gmail send-scope OAuth token via `--gmail-token private/token.json`. The user must inspect and approve the exact recipient, subject, body, attachment digest and mode each time. The adapter is mocked in tests; no real send was performed during evaluation. Uncertain results are permanently blocked pending manual reconciliation; no auto retry. Suppress recipients using `python app.py --suppress recipient@example.invalid`. Real and mock ledgers are logically separated.

## Architecture and evaluation

- [Architecture, audit and interview notes](docs/design.md)
- [Benchmark methodology, results, limitations](docs/evaluation.md)
- [Synthetic benchmark](data/benchmark.json)
- [Offline report](results/linux_offline.json), [Dense report](results/linux_dense.json), [Fault injection](results/faults.json)

The system is for the candidate's own voluntary decision-making, not employer screening, hiring probability or eligibility determination. No demographic attributes are used. Resume evidence is reviewed by the candidate; exact provenance does not independently establish truth. Local single-user trust boundary: not hardened against someone with access to the source code/database or a malicious local user. Protect the private folder. Deleting the ledger also deletes duplicate/suppression history. Do not use on unsolicited or non-permitted recipients.
