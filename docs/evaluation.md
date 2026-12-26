# Evaluation report

## Protocol
Eight fictional candidate profiles, 24 fictional vacancies, 192 manually assigned graded relevance pairs (0 unrelated, 1 partial, 2 strong). Four development and four held-out candidate queries share a fixed job corpus. Labels were authored with the fixture; not external reviewer labels or a blind benchmark. Binary relevance is grade 2. No ranking labels enter index fitting; fixed parameters, dev-only default selection. Metrics macro-average queries: precision/recall@5, MRR over all 24, nDCG@5 with gain 2^rel-1.

Fixture SHA-256: `400cea770ddc481858092d8e63b642af91a8a51d123578094f3705f894811e72`. Linux Python 3.12.16; one numerical thread; MiniLM ONNX pinned revision and hashes in dense JSON.

## Held-out comparison

| Method | P@5 | R@5 | MRR | nDCG@5 |
|---|---:|---:|---:|---:|
| bm25 | 0.650 | 0.875 | 1.000 | 0.895 |
| dense | 0.700 | 1.000 | 1.000 | 0.983 |
| hybrid | 0.700 | 1.000 | 1.000 | 0.961 |
| hybrid_dense | 0.700 | 1.000 | 1.000 | 0.979 |
| hybrid_no_lexical | 0.700 | 1.000 | 1.000 | 0.988 |
| hybrid_no_lsa | 0.700 | 1.000 | 1.000 | 0.968 |
| hybrid_no_skill | 0.650 | 0.875 | 1.000 | 0.900 |
| lsa | 0.650 | 0.950 | 0.875 | 0.895 |
| overlap | 0.700 | 1.000 | 1.000 | 0.977 |
| tfidf | 0.600 | 0.812 | 1.000 | 0.836 |
| weighted | 0.700 | 1.000 | 1.000 | 0.980 |

Refreshed for the recruitment-dashboard upgrade (expanded skills and inline priority parsing).
Dev still selects BM25 (offline nDCG 0.957) and MiniLM dense (0.964).
On the small held-out set, dense, weighted, overlap and several hybrid methods retrieve all strong matches at five.
The no-lexical ablation reaches 0.988 nDCG@5, but this is a held-out observation, not a new tuned default.
Median total ranking pass across all methods after model load: 9.05 ms offline versus 259.86 ms including dense; machine-specific, n=8.
The committed `windows_*.json` files are historical pre-upgrade reports; the current CI compares against the refreshed Linux reports.

## Draft and fault evaluation
25 strong-match pairs. Naive selector takes first two reviewed excerpts irrespective of role: 11 of 50 were not skill-aligned. Constrained selection: 0 of 48 were not skill-aligned; 25/25 reach awaiting_approval. This is a deterministic role alignment proxy (the same canonical vocabulary determines alignment); not human-rated quality, factual accuracy, unsupported experience rate, or a comparison against the historical LLM. Original LLM, live Groq, token consumption, cost and subjective tone not measured. No emails sent.

Six fault scenarios paired once: normal, transient timeout, transient unsupported ID, transient malformed output, permanent timeout and permanent unsupported ID. Single-attempt baseline ready in 1/6; bounded graph 4/6, with expected abstention in 2 permanent failures. See faults.json. This measures simulated control-flow behavior, not provider reliability.

## Independent review rubric (not scored)
Human reviewer rates each category 0–2: factual accuracy (all claims directly supported), role alignment (evidence relevant), personalization (role/company accurately named), brevity (no repetitive content), tone (professional and clear). Annotate unsupported claims and evidence IDs; use two blinded reviewers and report agreement before drawing conclusions. No subjective scores fabricated.

## Limitations
Synthetic labels, few candidates, shared job corpus; no job-side held-out corpus, no independent annotations, no external deployment. Seniority/degree constraints are flagged unassessed, not used to infer eligibility. Exact quote validation is not independent factual verification. Unseen skill aliases, negation, PDF reading-order issues, model truncation and domain shift remain. No trained reranker or preference learning.

Cross-platform reproduction compares complete rankings, fixture/model hashes, rounded aggregate metrics and draft outcomes exactly. Per-query metric scalars allow only 1e-12 absolute roundoff for platform math-library differences.
