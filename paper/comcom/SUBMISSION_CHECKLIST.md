# Computer Communications (Elsevier) — submission checklist (2026-12-23)

- **Journal:** *Computer Communications* (Elsevier), ISSN 0140-3664 (print), 1873-703X (online).
- **Editor-in-Chief (journal page, 2026-12-23):** Damla Turgut, University of Central Florida, USA.
- **Journal metrics (ScienceDirect journal page, 2026-12-23):** Impact Factor 4.2; CiteScore 12.1.
- **Article type:** **Original research article** (the Guide lists Original research articles and Review articles).
- **Publishing model:** Hybrid. The journal page states for **Subscription**: "No publication fee charged to authors, and published articles are immediately available to subscribers" → select **Subscription** in Editorial Manager ($0 APC). Open access APC is USD 2,490 (excluding taxes) if OA is chosen instead.
- **Peer review:** Single anonymized review; author information stays on the title page (no anonymization).
- **Manuscript title:** *Post-Quantum Signatures in the x402 HTTP Payment Protocol: Transport-Layer Limits, Latency, and On-Chain Verification Cost*.
- **Author:** Jongjae Lee (sole author and corresponding author), Independent Researcher, Naebalsan-dong, Gangseo-gu, Seoul 07645, Republic of Korea; privat@naver.com; ORCID 0009-0001-2693-1482.
- **Guide for Authors checked:** live ScienceDirect page, 2026-12-23 (KST). Aims & Scope checked on the same page: "publishes high-quality scientific articles (both theory and practice) and survey papers covering all aspects of future computer communication networks (on all layers, except the physical layer), with a special attention to the evolution of the Internet architecture, protocols, services, and applications." Listed topics include *Future Internet architecture, protocols and services*; *Modeling, measurement, and simulation of computer communication networks*; *Emerging technologies for next generation network*; *Experimental test-beds and research platforms*.

## Scope fit (why Computer Communications)

- The paper studies an **HTTP application-layer payment protocol** (x402, HTTP `402 Payment Required`) as a network protocol: the size of its authorization field, the HTTP header/body transport boundary, HTTP round-trip latency, and the settlement-layer verification cost that follows the HTTP exchange.
- It is a **measurement and reproducibility study** of a protocol on the Internet's application/transport path — matching the journal's "protocols, services and applications" and "modeling, measurement, and simulation of computer communication networks" scope.
- It engages 8 articles published in *Computer Communications* (6 added here + 2 already in the reference set), each with an explicit difference sentence: Rubio García et al. (2024, quantum-resistant TLS), Chamola et al. (2021, post-quantum security for 5G and beyond), Perna et al. (2022, HTTP/3 adoption and performance), Kempf et al. (2024, QUIC on high-rate links), Mercan et al. (2021, cryptocurrency payment channel networks), Aumayr et al. (2025, virtual payment channel establishment), Benedetti et al. (2025, payment channel networks for CBDC), Hwerbi et al. (2025, BFT consensus delay).
- The cover letter frames the contribution around transport-layer limits and on-chain verification cost (no mention of any previous journal or decision).
- **Distinctness from companion manuscripts:** the cover letter's "Independent contribution" paragraph identifies the two other manuscripts under review (JNSM v2 on retention-aware post-quantum key re-wrapping and on-chain crypto-shredding; Telecommunication Systems on business-state validation for x402 AI-agent insurance payments) and states the shared x402 v1 local flow, local Anvil chain, MockUSDC token, and 107,194-gas settlement baseline, with non-overlapping data, figures, and results.

## Guide-for-Authors requirements checked

| Item | Computer Communications requirement (checked 2026-12-23) | This package |
|---|---|---|
| Article type | Original research articles / Review articles | Original research article (select at EM) |
| Length / layout | No page or word limit stated in the Guide. Word files must be single-column; double-column formatting is permitted only for LaTeX submissions | Word `.docx`, single column (A4, 2.5 cm margins, TNR 12 pt, continuous line numbers). 9,049 words before the References; 10,539 words including References |
| File format | `.doc/.docx` for Word or `.tex` for LaTeX; PDF is not an acceptable source file; remove strikethrough and underline | `.docx`; programmatic check: 0 strikethrough runs, 0 underline runs (format_document has no underline/strikethrough) |
| Anonymization | Single anonymized review | Author, affiliation, email, ORCID on the title page |
| Abstract | ≤ 250 words; standalone; avoid references | **250 words** |
| Keywords | 1–7 keywords; avoid multi-word keywords using "and"/"of" | **7**: x402, post-quantum cryptography, HTTP 402, HTTP transport, ML-DSA, EVM gas, fee-to-value ratio |
| Highlights | Encouraged; separate editable file with "highlights" in the file name; 3–5 bullet points, each ≤ 85 characters including spaces | `Highlights_comcom.docx` (also `.md`); 5 bullets: **78 / 74 / 75 / 69 / 81** characters |
| Graphical abstract | Encouraged, optional; ≥ 1328 px wide, longest side horizontal; TIFF/EPS/PDF/MS Office preferred | Not prepared (optional; see Remaining actions) |
| Research data | **Option C**: deposit research data in a relevant repository and provide a link; if not possible, a statement | Data availability statement + standalone `declarations_comcom.docx`; GitHub repository, branch `main`, commit `516065d` (`paper/artifacts/`) |
| Declaration of competing interests | The Elsevier declarations tool should always be completed; authors with no competing interests select "I have nothing to declare" and upload the resulting Word document | Wording in the manuscript and `declarations_comcom.docx`; the EM declarations tool is completed at submission |
| Funding | If no funding, include the exact sentence | Exact sentence present in `## Funding` |
| Generative AI | Add a statement at the end of the manuscript, in a new section before the reference list | `## Declaration of generative AI and AI-assisted technologies in the manuscript preparation process` |
| CRediT | Author contribution statement required | `## CRediT authorship contribution statement` (Jongjae Lee, sole author) |
| Tables | Editable text; cite in text; captions; avoid vertical rules and cell shading | 16 tables; horizontal rules only, 9 pt table text; all cited in text |
| Figures | Separate files with captions; cite in text; photographs/charts ≥ 300 dpi (min width 1063 px single column, 2244 px full page) | `Figure_1.png` (5334 × 2709 px, 300 dpi), `Figure_2.png` (5334 × 3584 px, 300 dpi), separate files with captions; source SVGs are in `paper/artifacts/` |
| References | No strict formatting requirement at submission ("any style or format as long as the style is consistent"); numbered in square brackets in text; DOIs where available; journal style applied at proof. The Guide's list sentence says "arranged alphabetically and then numbered", while its in-text examples and the in-text numbering convention are by first appearance; the consistent order-of-first-appearance numbering is kept (see note below) | **57 references**; numbered by order of first appearance 1…57 (verified); every reference cited; DOI included where available |
| Word file hygiene | Single column; remove strikethrough and underline | Programmatically checked |

## Counts and checks (2026-12-23)

`python paper/comcom/verify_submission.py` → **ALL CHECKS PASSED**

- Abstract: **250 words** (limit 250).
- Keywords: **7** (limit 1–7).
- Highlights: **5 bullets**, characters (spaces included): **78, 74, 75, 69, 81** (limit 85).
- Manuscript: **10,539 words** (9,049 before the References), **16 tables**, **2 figures**, **57 references**.
- Citation audit (prose only; bracketed numeric artifact intervals in tables excluded): **77 citation groups**, **97 reference mentions**; every reference 1–57 cited, no citation out of range, first appearances follow 1…57, reference list numbered 1…57.
- Table invariance: **169 table lines are byte-identical** to the verified measurement baseline manuscript (baseline path is in `verify_submission.py`); no measured value in any table was altered.
- Headline abstract values present unchanged: 577; 7,033; 9,745; 3,157; 9,917; 8,192; 0/1,000; 1,000/1,000; 26,993; 107,194; 8,330,558; 31,050,059; 3,896,364; 28,537,768; 46,097; 81,983; 819.83.
- No strikethrough or underline formatting in the generated Word files (build script sets neither).
- Forbidden-trace check (list held in `verify_submission.py`): no prior-journal name, prior-submission branch/file token, or prior institutional affiliation string remains in the ComCom manuscript, highlights, cover letter, declarations, or this checklist.
- PDF page count: **not measured** — no LibreOffice/Word converter is installed in this environment. Open `manuscript_comcom.docx` once in Word to check pagination and table widths.
- **Reference ordering note:** the Guide says "The list of references should be arranged alphabetically and then numbered", but its in-text examples (`[3,6]`, `Barnaby and Jones [8]`) and the "Reference style" section use in-text square-bracket numbering; the Guide also states that the journal "does not set strict requirements on reference formatting at submission" and applies its own reference style at proof stage. This package keeps the consistent order-of-first-appearance numbering used by all verified versions so the citation audit remains exact; the publisher will re-style at proof.

## New Computer Communications references added (6), Crossref-verified on 2026-12-23

| New [n] | Reference | DOI |
|---:|---|---|
| 3 | Rubio García, Rommel, Takarabt, Vegas Olmos, Guilley, Nguyen & Tafur Monroy (2024), *Computer Communications* 213, 345–358 | 10.1016/j.comcom.2023.11.010 |
| 4 | Chamola, Jolfaei, Chanana, Parashari & Hassija (2021), *Computer Communications* 176, 99–118 | 10.1016/j.comcom.2021.05.019 |
| 10 | Perna, Trevisan, Giordano & Drago (2022), *Computer Communications* 187, 115–124 | 10.1016/j.comcom.2022.02.005 |
| 11 | Kempf, Jaeger, Zirngibl, Ploch & Carle (2024), *Computer Communications* 223, 90–100 | 10.1016/j.comcom.2024.04.038 |
| 12 | Mercan, Erdin & Akkaya (2021), *Computer Communications* 166, 196–207 | 10.1016/j.comcom.2020.12.009 |
| 13 | Aumayr, Ceylan, Kopyciok, Maffei, Moreno-Sanchez, Salem & Schmid (2025), *Computer Communications* 238, 108155 | 10.1016/j.comcom.2025.108155 |

Already cited in the verified 51-reference set (unchanged):

| [n] | Reference | DOI |
|---:|---|---|
| 34 | Benedetti et al. (2025), *Computer Communications* 240, 108199 | 10.1016/j.comcom.2025.108199 |
| 35 | Hwerbi et al. (2025), *Computer Communications* 242, 108278 | 10.1016/j.comcom.2025.108278 |

All six new entries were checked against Crossref metadata on 2026-12-23 (title, authors, volume, pages/article number, year, DOI). In-text claims about them follow their abstracts: Rubio García et al. report a PQC-only TLS handshake at approximately 9 % better performance than classical methods and a hybrid PQC–QKD handshake at approximately 117 % cost during key establishment; Chamola et al. survey post-quantum threats and approaches for 5G-and-beyond; Perna et al. measure HTTP/3 adoption and performance; Kempf et al. evaluate QUIC over high-rate links; Mercan et al. improve transaction success rates in cryptocurrency payment-channel networks; Aumayr et al. optimize virtual payment-channel establishment against on-path adversaries. These external performance percentages are labelled as the cited authors' results, not as this repository's measurements.

## What changed relative to the verified measurement baseline

- **Title:** *Post-Quantum Signatures in the x402 HTTP Payment Protocol: Transport-Layer Limits, Latency, and On-Chain Verification Cost* (transport-layer/HTTP protocol framing for this journal).
- **Abstract:** opening reframed to "quantifies the transport-layer and settlement-layer performance boundaries"; added "HTTP 402 header and body transport"; all measured numbers unchanged; abstract is exactly 250 words.
- **Keywords:** changed to `x402, post-quantum cryptography, HTTP 402, HTTP transport, ML-DSA, EVM gas, fee-to-value ratio` (7; within the 1–7 limit).
- **Introduction:** added the HTTP-request path sentence, rewrote the post-quantum migration paragraph to start with this journal's quantum-resistant TLS and post-quantum 5G survey work, and added a new paragraph on HTTP/3, QUIC, and payment-channel studies from this journal.
- **§2.1 Related work:** adds difference sentences for the six new *Computer Communications* references (HTTP/TLS layer and payment-channel paragraph).
- **§7.1, §8:** cite the quantum-resistant TLS work alongside the existing post-quantum TLS and IoT references.
- **Reference list:** 57 entries, renumbered by order of first appearance (6 new entries at [3], [4], [10]–[13]); reference preamble and Appendix A counts updated to 57; 40 unchanged verified entries and 11 2026-12-22 Crossref-verified entries preserved.
- **Data availability (§9.1 and `## Data availability`):** repository pointer uses `main`, commit `516065d` (the branch-head artifact tree; identical artifact content to the previously pinned commit).
- **Declarations:** unchanged wording (CRediT, competing interests, funding, generative AI); a standalone `declarations_comcom.docx` was added for the upload step.
- **Cover letter & Highlights:** new ComCom-specific cover letter (scope fit, findings, ComCom literature engagement, independent-contribution disclosure, Subscription model request); Highlights unchanged in text and within 85 characters.

## Files in this package (`paper/comcom/`)

| File | Bytes | Note |
|---|---:|---|
| `manuscript_comcom.md` | 75,916 | Markdown source of truth (built with `build_docx.py`) |
| `manuscript_comcom.docx` | 336,953 | Main manuscript, Word single-column, 16 tables, 2 figures |
| `Highlights_comcom.md` | 408 | Highlights source |
| `Highlights_comcom.docx` | 10,020 | Highlights, separate editable file ("Highlights" in name) |
| `cover_letter_comcom.md` | 5,618 | Cover letter source |
| `cover_letter_comcom.docx` | 12,561 | Cover letter |
| `declarations_comcom.md` | 2,332 | Declarations (CRediT, COI, funding, data availability, research data, AI disclosure) |
| `declarations_comcom.docx` | 11,074 | Declarations, editable for upload |
| `Figure_1.png` | 211,012 | Unchanged 300 dpi PNG of `paper/artifacts/fig_latency.svg` (5334 × 2709 px) |
| `Figure_2.png` | 256,008 | Unchanged 300 dpi PNG of `paper/artifacts/fig_fee_to_value.svg` (5334 × 3584 px) |
| `build_docx.py` | 8,254 | docx build script (pandoc 3.1.3 + python-docx) |
| `verify_submission.py` | 9,381 | Format, citation, declaration, invariance, and trace checks (run from repository root) |
| `SUBMISSION_CHECKLIST.md` | — | This file |

## Remaining actions (author / Editorial Manager)

- [ ] Editorial Manager: article type **Original research article**; publishing option **Subscription** (no APC).
- [ ] Confirm the corresponding author email `privat@naver.com` and ORCID `0009-0001-2693-1482` are entered and visible to the journal.
- [ ] Complete the Elsevier **declarations tool** (select "I have nothing to declare" for competing interests; confirm funding and generative-AI statements match the manuscript) and upload the generated Word document together with `declarations_comcom.docx` wording if required.
- [ ] Research data: choose **Option C** and paste the Data availability statement (GitHub link, branch `main`, commit `516065d`; artifacts under `paper/artifacts/`).
- [ ] Upload: `manuscript_comcom.docx`, `Highlights_comcom.docx`, `cover_letter_comcom.docx`, `declarations_comcom.docx`, `Figure_1.png`, `Figure_2.png`.
- [ ] Open `manuscript_comcom.docx` once in Word to check pagination and the 16 tables (not validated in Word here).
- [ ] (Optional) Prepare a graphical abstract (≥ 1328 px wide) if desired — the Guide encourages but does not require one; not created here.
- [ ] Check whether the companion x402 manuscript(s) should add a reciprocal cross-reference (the cover letter discloses the shared testbed and the 107,194-gas settlement baseline; neither companion file cites this paper yet).
- [ ] Do **not** submit through the journal portal from this task; the portal submission is the author's action.
