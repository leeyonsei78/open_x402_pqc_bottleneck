# Future Generation Computer Systems (Elsevier) — submission checklist (2026-12-22)

- **Journal:** *Future Generation Computer Systems* (Elsevier), ISSN 0167-739X.
- **Article type:** **Full Length Article**.
- **Publishing model:** Subscription (no Article Publishing Charge) — select
  **Subscription** in Editorial Manager.
- **Peer review:** Single anonymized review; author information stays on the
  title page (no anonymization).
- **Manuscript title:** *Post-Quantum Signatures in the x402 HTTP Payment
  Protocol: Transport, Gas, and Latency Bottlenecks*.
- **Author:** Jongjae Lee (sole author and corresponding author), Independent
  Researcher, Naebalsan-dong, Gangseo-gu, Seoul 07645, Republic of Korea;
  privat@naver.com; ORCID 0009-0001-2693-1482.
- **Guide for Authors checked:** live page, 2026-12-22.

## Guide-for-Authors requirements checked

| Item | FGCS requirement (checked 2026-12-22) | This package |
|---|---|---|
| Article type | Full Length Article | Selected in EM at submission |
| Length / layout | "strictly double column, single spaced and limited to 18 pages; including all figures, tables, references." Word files must be single-column; the double-column layout is for LaTeX only | Word `.docx`, single column (A4, 2.5 cm margins, TNR 12 pt, continuous line numbers). Page count in Word not verified here (no Word/LibreOffice); the 18-page double-column limit is not directly comparable to the Word single-column file |
| Anonymization | Single anonymized review | Author, affiliation, email, ORCID on the title page |
| Abstract | ≤ 250 words | **249 words** |
| Keywords | 6–10 keywords; avoid multi-word keywords containing "and"/"of" | **7**: x402, post-quantum cryptography, ML-DSA, Falcon, micropayments, EVM gas, fee-to-value ratio |
| Highlights | Separate editable file with "highlights" in the file name; 3–5 bullets; **≤ 85 characters including spaces** each | `Highlights_fgcs.docx` (also `.md`); 5 bullets: **78 / 74 / 75 / 69 / 81** characters |
| Research data | Option C: deposit in a repository and link it in the submission, otherwise a statement | Data availability statement and §9.1 point to the public GitHub repository, branch `main`, commit `0f69cfd` |
| Declaration of competing interests | Submitted through the Elsevier declarations tool at submission; wording also supplied | Declaration in manuscript ("The author declares no known competing financial interests or personal relationships…") |
| Funding | If no funding, use the exact sentence | Exact sentence present in `## Funding` |
| Generative AI | Separate section before the references | `## Declaration of generative AI and AI-assisted technologies in the manuscript preparation process` |
| CRediT | Author contribution statement required | `## CRediT authorship contribution statement` (Jongjae Lee, sole author) |
| Vitae | Biography ≤ 100 words per author, editable (Word), plus a passport-type photograph as a separate figure file | `vitae_fgcs.docx` (**85 words**, photo embedded at 3.5 cm) + `author_photo.jpg` (1326 × 1824 px) |
| References | Numbered `[n]` in the text, numbered in order of appearance, DOI included | **51 references**; all cited; order of first appearance = 1…51 (verified by `verify_submission.py`) |
| Word file hygiene | Single column; remove strikethrough and underline | Programmatically checked: 0 strikethrough runs, 0 underline runs; horizontal table rules only, 9 pt table text |
| ORCID | FGCS requires author identity verification; a corresponding-author ORCID restricted to "Trusted parties" / "Only me" is rejected | ORCID on the title page; **visibility in the ORCID account to be confirmed by the author before submission** (memo only) |

## Counts and checks

- Abstract: **249 words** (limit 250).
- Keywords: **7** (limit 6–10).
- Highlights: **5 bullets**, characters (spaces included): **78, 74, 75, 69, 81** (limit 85).
- Manuscript: **9,983 words** (8,635 before the References), 16 tables, 2
  figures, 51 references.
- Vitae: **85 words** (limit 100).
- Citation audit: 71 citation groups, 115 reference mentions; every reference
  1–51 is cited, no citation is out of range, and first appearances follow
  1…51; the reference list is numbered 1…51.
- PDF page count: **not measured** — no LibreOffice or LaTeX PDF converter is
  installed in this environment, and a Word single-column file is not
  comparable to the 18-page double-column limit anyway. A metric-based layout
  estimate (Liberation Serif, A4, 2.5 cm margins, TNR 12 pt body / 9 pt tables)
  gives roughly **23–24 single-column pages** including the 51 references and
  16 tables; this is an approximation, not a Word rendering. Open
  `manuscript_fgcs.docx` once in Word to check pagination and table widths.

### New references (11), Crossref-verified on 2026-12-22

| New [n] | Reference | DOI |
|---:|---|---|
| 3 | Montenegro, Rios & Lopez-Cerezo (2026), *Future Generation Computer Systems* 175 | 10.1016/j.future.2025.108062 |
| 4 | Rios & Montenegro (2026), *International Journal of Information Security* 25(3) | 10.1007/s10207-026-01242-0 |
| 5 | Cruz-Piris et al. (2025), *Internet of Things* 34 | 10.1016/j.iot.2025.101793 |
| 6 | Melo et al. (2026), *Future Generation Computer Systems* 179 | 10.1016/j.future.2025.108316 |
| 7 | Asim et al. (2026), *Future Generation Computer Systems* 180 | 10.1016/j.future.2026.108391 |
| 28 | Benedetti et al. (2025), *Computer Communications* 240 | 10.1016/j.comcom.2025.108199 |
| 29 | Hwerbi et al. (2025), *Computer Communications* 242 | 10.1016/j.comcom.2025.108278 |
| 30 | Ismayilov & Özturan (2025), *Journal of Network and Computer Applications* 233 | 10.1016/j.jnca.2024.104045 |
| 31 | Jithu Vijay et al. (2026), *Journal of Network and Computer Applications* 245 | 10.1016/j.jnca.2025.104398 |
| 32 | Li, Nong & Liu (2025), *Journal of Network and Computer Applications* 244 | 10.1016/j.jnca.2025.104367 |
| 33 | Delgado-von-Eitzen et al. (2025), *Software: Practice and Experience* 55(11) | 10.1002/spe.70008 |

### Reference number mapping (previous numbering → this manuscript)

| old | new | key | | old | new | key | | old | new | key | | old | new | key |
|---:|---:|---|---|---:|---:|---|---|---:|---:|---|---|---:|---:|---|
| 1 | 10 | FIPS 204 | | 11 | 19 | Paquin 2020 | | 21 | 27 | EIP-7976 | | 31 | 2 | Coinbase x402 |
| 2 | 14 | FIPS 205 | | 12 | 20 | Sikeridis 2020 | | 22 | 48 | EIP-8051 | | 32 | 39 | Li 2026 (attacks) |
| 3 | 15 | FIPS 203 | | 13 | 8 | nginx | | 23 | 49 | EIP-8052 | | 33 | 40 | Xiang 2026 |
| 4 | 11 | FIPS 186-5 | | 14 | 21 | Node.js | | 24 | 50 | EIP-8355 | | 34 | 41 | Chen 2026 |
| 5 | 17 | NIST IR 8547 | | 15 | 22 | ERC-3009 | | 25 | 51 | EIP-7619 | | 35 | 42 | x402-spendguard |
| 6 | 13 | FIPS 206 | | 16 | 23 | EIP-712 | | 26 | 34 | Sie 2026 | | 36 | 45 | Odlyzko 2003 |
| 7 | 12 | Falcon spec | | 17 | 24 | ERC-1271 | | 27 | 35 | Virani 2026 | | 37 | 46 | WizardOfMenlo 2024 |
| 8 | 16 | Dilithium | | 18 | 26 | EIP-4844 | | 28 | 36 | Kysil 2025 | | 38 | 47 | asanso 2025 |
| 9 | 1 | RFC 9110 | | 19 | 9 | EIP-7623 | | 29 | 37 | Aguilar-Melchor 2024 | | 39 | 43 | Wang 2026 (USENIX) |
| 10 | 18 | RFC 8446 | | 20 | 25 | EIP-7825 | | 30 | 38 | Seres 2024 | | 40 | 44 | Mikhaiel 2026 |

## Files in this package (`paper/fgcs/`)

| File | Bytes | Note |
|---|---:|---|
| `manuscript_fgcs.md` | 71,761 | Markdown source of truth (built with `build_docx.py`) |
| `manuscript_fgcs.docx` | 335,458 | Main manuscript, Word single-column |
| `Highlights_fgcs.md` | 408 | Highlights source |
| `Highlights_fgcs.docx` | 10,020 | Highlights, separate editable file ("Highlights" in name) |
| `cover_letter_fgcs.md` | 5,347 | Cover letter source |
| `cover_letter_fgcs.docx` | 12,415 | Cover letter |
| `vitae_fgcs.md` | 762 | Biography source |
| `vitae_fgcs.docx` | 362,697 | Biography (85 words) with passport-type photo |
| `author_photo.jpg` | 363,042 | Separate passport-type photograph (1326 × 1824 px) |
| `Figure_1.png` | 211,012 | Unchanged 300 dpi PNG of `paper/artifacts/fig_latency.svg` |
| `Figure_2.png` | 256,008 | Unchanged 300 dpi PNG of `paper/artifacts/fig_fee_to_value.svg` |
| `build_docx.py` | 8,451 | Deterministic docx build script (pandoc 3.1.3 + python-docx) |
| `verify_submission.py` | 5,683 | Format and citation checks (run from repository root) |
| `SUBMISSION_CHECKLIST.md` | — | This file |

Upload copies are in `documents/fgcs-upload-20261222/`:
`manuscript_fgcs.docx`, `Highlights_fgcs.docx`, `cover_letter_fgcs.docx`,
`vitae_fgcs.docx`, `Figure_1.png`, `Figure_2.png`, `author_photo.jpg`.

## Remaining actions (author / Editorial Manager)

- [ ] Editorial Manager: article type **Full Length Article**; publishing option
      **Subscription** (no Article Publishing Charge).
- [ ] ORCID: confirm that the corresponding author's ORCID
      0009-0001-2693-1482 is visible to the journal (not limited to "Trusted
      parties" / "Only me"); FGCS states that restricted visibility leads to
      rejection.
- [ ] Elsevier declarations tool: complete the competing-interests declaration
      (same wording as the manuscript). Confirm that the Funding and
      generative-AI statements entered in EM match the manuscript.
- [ ] Research data: choose **Option C** and paste the Data availability
      statement (GitHub link, branch `main`, commit `0f69cfd`).
- [ ] Upload: `manuscript_fgcs.docx`, `Highlights_fgcs.docx`,
      `cover_letter_fgcs.docx`, `vitae_fgcs.docx`, `Figure_1.png`,
      `Figure_2.png`, `author_photo.jpg`.
- [ ] Open `manuscript_fgcs.docx` once in Word to check pagination and the 16
      tables (not validated in Word here).
- [ ] **Main branch state:** Data availability (§9.1 and `## Data availability`)
      and the cover letter cite branch `main`, commit `0f69cfd` (current
      `main`, 2026-12-05). Commits after that date (the 2026-12-18 boundary
      test suite and provenance update, and the 2026-12-20 tone polish) exist
      only on the paper branches, not on `main`. If `main` is brought up to
      date before submission, replace the commit hash in both places in
      `manuscript_fgcs.md` and in `cover_letter_fgcs.md`, then rerun
      `python paper/fgcs/build_docx.py` (`verify_submission.py` checks the
      `main` link).
- [ ] Check whether the companion x402 manuscript(s) should add a reciprocal
      cross-reference (the cover letter discloses the shared testbed and
      baseline; neither companion file cites this paper yet).

## Notes on what changed relative to the previous submission

- **Title:** changed to foreground the x402 HTTP payment protocol measurement
  (previous title: *Quantum-Resistant Signatures in x402 Micropayments:
  Signature, Gas, and Latency Bottlenecks*). Cover letter, docx title
  metadata and checklist follow the new title.
- **Framing:** abstract first sentence, introduction opening and a new
  introduction paragraph position the work at the protocol/transport/performance
  layer; related-work and discussion paragraphs were added for the 11 new
  references (each with an explicit difference sentence).
- **Title page:** affiliation now carries the full postal address
  (Naebalsan-dong, Gangseo-gu, Seoul 07645, Republic of Korea) and a separate
  "Corresponding author" line.
- **Data availability:** GitHub link now points to branch `main` (commit
  `0f69cfd`) instead of the earlier submission branch.
- **Unchanged:** all measured numbers, 16 tables (169 table lines identical to
  the previous submission), both figures and their captions, both PNG files,
  abstract after its first sentence, keywords, funding sentence, competing
  interest declaration, CRediT statement, generative-AI declaration, and the
  remaining 40 reference entries (text unchanged; numbers re-assigned by order
  of appearance).
- **Trace check:** the previous journal name, previous submission branch name
  and the old institutional affiliation string occur 0 times in the FGCS
  files (checked by `verify_submission.py`).
