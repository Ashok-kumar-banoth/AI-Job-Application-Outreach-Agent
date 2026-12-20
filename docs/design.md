# Design and interview notes

## Original audit
Upstream commit baea1ec2, one main branch and no notebooks or CI. Original eight-node graph: resume parser → company research → skill match → draft → review → improve loop or Gmail send → log. Actual provider Groq despite README mentioning Gemini; PyPDF2 vs pypdf and ddgs vs duckduckgo-search dependency mismatches; empty email_scorer.py; scripts in tests had no assertions and required real services. Router sent on high score or exhausted retries even when failing; the reviewer did not receive resume evidence. Historical screenshot showed PASS and a placeholder in the sent draft. Screenshots containing contact details and blank PDF removed from latest tree, not history. Legacy auto-send, free-form match percentages, external company search and whole-state logs removed.

## Data and ranking
Pydantic immutable evidence: quote, page, line, ID (SHA-256 prefix over those values), canonical skill aliases. Candidate selects evidence explicitly; re-extraction verifies the original text before approval. Line-level heuristics reject contact details, common non-affirmative language and obvious prompt instructions; not full natural-language entailment. Job segments have priorities, source line, recognized skills, raw qualification constraints and unassessed flags. Unknown skills and constraints remain visible; no representation of candidate seniority/eligibility is inferred. Aliases have boundary rules and are versioned in code.

- Overlap: matched canonical skills / total recognized job skills.
- Weighted: sum of weights of matched skills / total requirement weights; required=3, preferred=1, unspecified=2; duplicate requirements take maximal weight. Empty recognized vocabulary scores zero; not a calibrated probability.
- TF-IDF cosine: sublinear term frequency, smoothed IDF, word unigrams/bigrams; fit on supplied job corpus, not relevance labels. BM25: k1=1.5, b=0.75, positive Robertson IDF, length normalization. Query terms are unique.
- LSA: deterministic seeded rank-8 truncated SVD of job TF-IDF, projected candidate query, cosine (latent lexical, not pretrained embeddings).
- MiniLM: pinned all-MiniLM-L6-v2 ONNX, CPU, 256-token truncation, masked mean pooling and L2 normalization; dense score dot product. Model hash checked, no custom training.
- RRF combines component ranks using sum 1/(60+rank), tied scores share ranks; stable IDs break remaining ties. Hybrid and three leave-one-channel-out ablations, plus dense hybrid. No cross-encoder or learned preferences; small validation set does not justify those complexities.

## Workflow
```mermaid
flowchart TD
  A[Resume pages and job text] --> B[Extract exact spans and requirements]
  B --> C[Human evidence review]
  C --> D[Rank and explain jobs]
  D --> E[Choose one role]
  E --> F[Plan evidence IDs]
  F --> G[Deterministic rendering and validation]
  G -->|invalid and budget remains| F
  G -->|invalid or no evidence| H[Abstain]
  G -->|valid| I[Draft awaiting approval]
  I --> J[Human confirms exact envelope]
  J --> K[SQLite reservation and suppression checks]
  K --> L[Mock or explicit Gmail transport]
  L --> M[Sent or uncertain - never auto retry]
```
Graph has three nodes, bounded up to three selection attempts. It never sends. Model selection may fail, hallucinate references or time out; renderer accepts only role-related reviewed IDs, uses fixed scaffolding and original quotes, validates the exact reconstruction. This is constrained generation, not arbitrary LLM-text fact checking. A candidate can still lie in the original source. User-supplied role/title are not independently verified.

Approval token is random, time-limited, consumed under BEGIN IMMEDIATE; hash includes recipient, subject, body, attachment bytes and binds transport mode. SQLite unique mode+recipient constraint conservatively prevents repeat contact, including different jobs; one-minute minimum spacing for Gmail. Suppression applies to both modes. Minimal HMAC pseudonymous records (not anonymous since local key exists), no subject/body/address/attachment stored. Reserve before sending; unknown result or crash cannot be retried. This is at-most-one attempt in the local ledger, not exactly-once Gmail delivery. Single-user app, not untrusted multi-tenant service. No live Gmail send, no authentication of candidate claims.

## Interview defense
1. Why not ask the LLM for match percentages? They have no stable definition; compare deterministic ranking with ground-truth labels instead.
2. Why TF-IDF and BM25? TF-IDF uses L2-normalized vectors; BM25 saturates term-frequency contribution and adjusts length.
3. Why mean pooling? Token representations must be reduced to a sentence vector; masking excludes padding. Explain cosine with normalized vectors.
4. RRF vs weighted score sum? Rank fusion avoids mixing incomparable raw scores, but may lose score-magnitude information. Fusion is not guaranteed to win.
5. Why not rerank? Eight synthetic candidate queries cannot justify training/selection on more hyperparameters.
6. Why separate validation from approval? A good draft does not authorize communication, and approval of one message cannot authorize edits.
7. Why persist the reservation before transport? Concurrent duplicate attempts need transactional fencing. An unknown remote result cannot be safely retried without remote idempotency support.
8. Why synthetic data? Privacy and reproducibility, but author biases and small sample size limit external validity. Explain graded nDCG vs binary recall, and that averaged precision is not hiring accuracy.
