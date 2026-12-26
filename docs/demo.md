# Recruitment workbench demo

Run `python -m streamlit run dashboard.py` from the repository root. No API key is required.

1. Select **Guided demo**. The fictional candidate has AI, data, vision and backend evidence.
2. Show the rank table. Compare BM25 and weighted skill matching; raw scores are not probabilities.
3. Inspect AI Engineer. The recognized skills and exact resume lines show why it matches.
4. Inspect Backend Engineer: PostgreSQL is a required gap; general SQL does not prove PostgreSQL.
5. Inspect Mobile App Developer: Swift, Kotlin, Flutter and React Native are correctly marked required gaps. The workflow abstains because no relevant experience is evidenced.
6. Inspect AI Engineer again. Review the grounded draft, approve the exact synthetic address and message, and record mock delivery. No real message is sent. A second identical delivery is blocked.
7. Optional: use My profile to paste a resume or upload a text-based PDF (10 MB, 20 pages), manually review exact excerpts, and enter up to ten jobs using structured form fields. Do not show actual personal information in a public recording.

The deterministic selector runs by default, rather than a live LLM. Optional local MiniLM uses a hash-checked model; the CLI also supports opt-in LLM planning. Skill inference is conservative and limited to a vocabulary. Unknown requirements, experience and qualifications remain manual review items; recognized skill coverage is not job eligibility or a hiring probability.
