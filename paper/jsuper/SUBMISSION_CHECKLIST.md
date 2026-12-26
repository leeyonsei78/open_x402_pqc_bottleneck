# Submission checklist — The Journal of Supercomputing (Springer Nature)

**Manuscript:** Measuring the Post-Quantum Bottleneck in x402 Payments: HTTP Transport Limits, Transaction-Level EVM Gas Decomposition, and Commitment-Based Batching
**Author:** Jongjae Lee (sole and corresponding author), Independent Researcher, Naebalsan-dong, Gangseo-gu, Seoul, Republic of Korea, privat@naver.com, ORCID 0009-0001-2693-1482
**Prepared:** 26 December 2026 · **Status:** upload package ready (P1 performance matrix integrated); SNAPP submission NOT done

> Sources: repository branch `paper/jsuper-submission` (cut from the strengthened
> baseline commit `130f7c283dc7f21f67999c035cb6138ed3178cb8`, with the P1
> performance matrix from `exp/p1-performance-matrix` commit
> `cb210d5fea5be67cc61c2ab95cc19e9824a91ea6` merged in), the manuscript source
> `paper/jsuper/manuscript_jsuper.md`, and journal guidance checked through
> public mirrors on 2026-12-26. `link.springer.com` returned HTTP 503 that
> morning, so re-check the live submission-guidelines page and the journal's
> aim and scope before submitting.

## 1. Files in `documents/jsuper-upload-20261226/`

| # | File | SNAPP item | Ready? | Notes |
|---|---|---|---|---|
| 1 | `manuscript_jsuper.docx` | Manuscript (main document, editable Word) | ✅ ready | Single-column A4, 29 numbered tables, 2 embedded figures, 57 references, 395 paragraphs, 19,717 words (15,935 text + 3,782 tables) |
| 2 | `cover_letter_jsuper.docx` / `cover_letter_jsuper.md` | Cover Letter | ✅ ready | 26 December 2026; performance-measurement framing for The Journal of Supercomputing |
| 3 | `Figure_1.png`, `Figure_2.png` | Figures (separate files) | ✅ ready | 300 dpi; byte-identical to the figures embedded in the manuscript (SHA-256 checked) |
| 4 | `declarations_jsuper.md` | Reference copy for the SNAPP declaration fields | ✅ ready | Funding, competing interests, ethics, consent, data/code availability, author contributions, AI declaration |
| 5 | `jsuper_traces_check.txt` | (internal check record) | ✅ | Automated XML trace scan, 2026-12-26 (P1-integrated package) |

## 2. Measured numbers (from the built DOCX, 2026-12-26)

| Item | Requirement (The Journal of Supercomputing) | This package | Result |
|---|---|---|---|
| Abstract | 100–150 words | **149 words** | ✅ |
| Keywords | 4–6 | **6**: x402 payment protocol; post-quantum cryptography; HTTP transport; EVM gas; transaction gas decomposition; commitment batching | ✅ |
| Title | — | "Measuring the Post-Quantum Bottleneck in x402 Payments: HTTP Transport Limits, Transaction-Level EVM Gas Decomposition, and Commitment-Based Batching" | ✅ |
| Figures | captions + separate files | 2 embedded figures (`Figure 1.`, `Figure 2.`), separate PNGs identical (SHA-256) | ✅ |
| Tables | numbered | 29 tables, captions `Table 1.`–`Table 29.`, every table referenced in the text | ✅ |
| References | numeric, in order of citation | 57 entries `[1]`–`[57]`; all 57 cited; no citation outside 1–57 | ✅ |
| Statements and Declarations | before the reference list | Funding, Competing interests, Ethics approval, Consent to participate, Consent for publication, Data availability, Code availability, Author contributions, Acknowledgements, Generative-AI declaration | ✅ |
| Author identity | name, affiliation, e-mail, ORCID | "Jongjae Lee"; "Independent Researcher, Naebalsan-dong, Gangseo-gu, Seoul 07645, Republic of Korea"; privat@naver.com; ORCID https://orcid.org/0009-0001-2693-1482 | ✅ |
| Word count | no stated limit | 19,717 words (15,935 text + 3,782 tables) | ✅ |
| Page count | — | not measured in this environment (no Word/LibreOffice); open `manuscript_jsuper.docx` in Word once | ⚠ |
| Trace scan | prior-submission trace = 0 | all forbidden strings **0**; reference-list journal-name citations classified separately (see `jsuper_traces_check.txt`) | ✅ with note |

## 3. SNAPP portal fields (copy-ready)

- **Journal:** The Journal of Supercomputing (Springer Nature; ISSN 0920-8542 / 1573-0484)
- **Article type:** Original Paper — pick the research-article type the portal lists for The Journal of Supercomputing
- **Title:** Measuring the Post-Quantum Bottleneck in x402 Payments: HTTP Transport Limits, Transaction-Level EVM Gas Decomposition, and Commitment-Based Batching
- **Abstract (149 words):** copy paragraph 1 after the "Abstract" heading of `manuscript_jsuper.docx` (verbatim below)

> x402 agentic payments authorize an HTTP 402 request with an ECDSA signature that is later settled on-chain. This paper measures the system bottlenecks when that signature is replaced by ML-DSA-44, ML-DSA-65, Falcon-512, a hybrid, or extended ML-DSA-87 and SLH-DSA schemes. In a reproducible local testbed the x402 v1 header grows from 577 B to 9,745 B; at an 8,192-B limit all 1,000 ML-DSA-65 header requests fail while body transport succeeds 1,000/1,000. The v2 envelope moves ML-DSA-44 over the boundary (7,289 B to 8,394 B), leaving Falcon-512 within it (4,520 B). Measured Prague-receipt transaction gas is 26,993 for ECDSA, 3,935,714 for Falcon-512, 8,384,643 for ML-DSA-44 and 31,319,143 for ML-DSA-65, which exceeds the 30-million gas block limit and the 16,777,216 EIP-7825 cap. Optimistic commitment batching with a single-leaf PQC dispute resolves this through a challengeable-pool restriction, costing 819.83 gas per payment at N=100 and meeting a 1% target at $0.01 payments.

- **Keywords (6):** x402 payment protocol; post-quantum cryptography; HTTP transport; EVM gas; transaction gas decomposition; commitment batching
- **Authors:** Jongjae Lee — Independent Researcher, Naebalsan-dong, Gangseo-gu, Seoul 07645, Republic of Korea; corresponding author; privat@naver.com; ORCID 0009-0001-2693-1482. Co-authors: none.
- **Funding:** "This research did not receive any specific grant from funding agencies in the public, commercial, or not-for-profit sectors."
- **Competing interests:** "The author declares no known competing financial interests or personal relationships that could have appeared to influence the work reported in this paper. The author has no financial or non-financial interests directly or indirectly related to the work submitted for publication."
- **Ethics approval:** "Not applicable. This study did not involve human participants, human data, or animals; all measurements ran on a local synthetic testbed and public development keys."
- **Consent to participate / Consent for publication:** "Not applicable."
- **Data availability:** "All synthetic testbed code, benchmark scripts, raw measurement artifacts, probe records and run manifests are publicly available in the GitHub repository https://github.com/leeyonsei78/open_x402_pqc_bottleneck (branch paper/jsuper-submission, artifacts baseline commit 130f7c2 and P1 measurement commit cb210d5; artifacts under paper/artifacts/). All code, artifacts and verification scripts can be used immediately."
- **Code availability:** "The Solidity contracts, verifier harness (contracts/src/TxGasHarness.sol), benchmark and simulator scripts, audit scripts and verification scripts are available in the same repository (https://github.com/leeyonsei78/open_x402_pqc_bottleneck, branch paper/jsuper-submission). The analysis uses only synthetic payment requests, a local Anvil chain, a local mock token and public development keys."
- **Author contributions:** "**Jongjae Lee:** Conceptualization, Methodology, Software, Validation, Formal analysis, Investigation, Data curation, Writing – original draft, Writing – review & editing, Visualization."
- **Generative AI declaration:** confirm "Yes" and paste the Declaration of generative AI and AI-assisted technologies text (Anthropic Claude Opus 5.5 via Claude Code; OpenAI Codex for pre-submission review); it is in the manuscript inside Statements and Declarations.
- **Open access:** choose **Subscription — no article publishing charge ($0)**. Do **not** select the open-access (APC) option; confirm the amount shown by the portal.
- **Suggested reviewers:** optional; none prepared.
- **Data/code availability URL (commit SHA):** https://github.com/leeyonsei78/open_x402_pqc_bottleneck/tree/paper/jsuper-submission — P1-integrated package commit `ff663a659cbc0bc4217df811b3a554e0231f278e` (pushed 2026-12-26; branch HEAD after this checklist SHA record is the commit that contains this line); artifacts baseline commit `130f7c283dc7f21f67999c035cb6138ed3178cb8` and P1 measurement commit `cb210d5fea5be67cc61c2ab95cc19e9824a91ea6` (both contained in the branch).
- **Figures:** upload `Figure_1.png`, `Figure_2.png` at the Figure items (already embedded in the manuscript).

## 4. Items the user must confirm / do before Submit

1. **Final Submit** — the assistant did not open the portal, create a draft, or click Submit. The author enters SNAPP, uploads the files, selects the subscription route, and submits.
2. **Springer site check** — `link.springer.com` was returning HTTP 503 on the morning of 2026-12-26. Re-check the journal's aim and scope, article types and the subscription option on the live site before uploading (scope keywords: performance measures and methods, quantum computing, architectures, systems and hardware security).
3. **AI declaration wording** — Anthropic Claude Opus 5.5 (via Claude Code) and OpenAI Codex (pre-submission review). Confirm this is how you want the tools named.
4. **Title, abstract and keywords** — confirm the performance-measurement framing and the 149-word abstract.
5. **Cover-letter date** — 26 December 2026; change if you submit on another day.
6. **Page count** — open `manuscript_jsuper.docx` in Word once to check pagination of the 29 tables and 2 figures.
7. **Reference style** — numeric square brackets `[n]` in order of citation, as the journal's guidance states (the 57-entry list is the ordering used in the strengthened baseline).
8. **Journal-name citations in the reference list** — a few references cite works published in journals that were earlier targets; they are normal scholarly citations and are kept (detail in `jsuper_traces_check.txt`).

## 5. What changed for The Journal of Supercomputing (vs the 57-reference baseline)

- **Title / abstract / keywords** reframed around performance measurement, system bottlenecks, transaction-level gas decomposition and commitment-based batching.
- **New Section 2.2**: quantitative comparison with five related studies (Tables 2–3; NR marks unreported metrics).
- **New Sections 2.3–2.12**: three-layer failure and actors (Table 4), adversary model (Table 5), trust assumptions (Table 6), canonical encodings, Algorithm 1 (Optimistic Commitment Batching), Algorithm 2 (Single-Leaf PQC Dispute), the ML-DSA-65 challenge-gas paradox, scenario analysis, 12-row attack–defence matrix (Table 7), scope boundary with the companion repository.
- **New Section 3.2–3.3**: EIP-7623 calldata-floor formula and EIP-7825 transaction cap; evidence labels and L1 / assumed-L2 scenario definitions.
- **New Section 4.5**: transaction-level gas decomposition and block-limit probe method (`benchmarks/pqc_gas_tx_decompose.py`, `contracts/src/TxGasHarness.sol`).
- **New Sections 5.3.2–5.3.3**: measured end-to-end transactions (Table 17), modeled wire rows (Table 18), 30M / 36M / EIP-7825 probes (Table 19).
- **New Section 5.4.1**: L1 (0.001 / 0.01 / 0.1 gwei) and explicitly `_assumed` L2 (Base, Optimism, Arbitrum) sensitivity (Tables 23–24).
- **New Section 7.3**: enforceable commitment design under the block gas limit and EIP-7825 cap; the migration sequence now includes the challengeable-pool step.
- **Limitations** items 11–14 added (single-transaction dispute unavailable for ML-DSA-65; protocol not deployed; measured-transaction scope; assumed L2 rows).
- **Statements and Declarations** section per Springer Nature SNAPP requirements placed before the reference list (Funding, Competing interests, Ethics approval, Consent to participate, Consent for publication, Data availability, Code availability, Author contributions, Acknowledgements, generative-AI declaration).
- **Table captions** `Table 1.`–`Table 29.` added; `Table N` cross-references in the text; the separate Sie table was folded into Table 3.
- **P1 integration (Sections 4.6 and 5.6, Tables 26–28, new Limitations items 15–17, Appendix A, Discussion 7.1/7.4, Conclusion, abstract):** serialized x402 v1/v2 envelope comparison (measured, n=100; ML-DSA-44 7,289 → 8,394 B total, Falcon-512 3,414 → 4,520 B, ML-DSA-65 10,006 → 11,111 B, Hybrid 10,177 → 11,278 B); runtime header-threshold matrix (Node.js v22.15.1 HTTP 431 at 16,351 B, Python http.server HTTP 431 at 65,537 B, FastAPI/Uvicorn no failure to 1,048,576 B; Go, Nginx, Apache, HAProxy, Envoy `not_run`); extended schemes ML-DSA-87 and SLH-DSA-SHA2-128s/128f (measured size/latency, `modeled` calldata-only EIP-7623 lower bounds 321,500 / 348,440 / 716,720 gas with execution gas 0).
- **Appendix A** updated (open items for the protocol, live L2 fees, reference audit wording).

## 6. Build and verification record

- Source: `paper/jsuper/manuscript_jsuper.md` (assembled by `scratch/jsuper_build/assemble_jsuper.py` from the strengthened 57-reference text plus the validated additions).
- Build: `python3 paper/jsuper/build_docx.py` → `paper/jsuper/manuscript_jsuper.docx`, `cover_letter_jsuper.docx`, `declarations_jsuper.docx`; copies in this folder.
- Verification: `python3 paper/jsuper/verify_submission.py` → writes `jsuper_traces_check.txt` (2026-12-26, P1-integrated package: PASS; forbidden strings 0; abstract 149 words; keywords 6; 29 tables; 2 figures; 57 references, all cited; 71 key measured numbers present).
- Repository gate after the P1 merge: `python3 -m paper.scripts.audit_artifacts` → PASS; `python3 -m pytest -q` → 24 passed, 1 failed (Windows-only `tests/test_environment.py::test_supported_python_runtime`, expected on Linux), 1 skipped; sealed artifact SHA-256 mismatches 0 of 23 provenance records.
