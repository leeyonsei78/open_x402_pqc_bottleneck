# Computer Networks (Elsevier) submission checklist — 2026-12-18

- **Journal:** *Computer Networks* (The International Journal of Computer and
  Telecommunications Networking), Elsevier; Print ISSN 1389-1286, Online ISSN
  1872-7069.
- **Journal page (accessed 2026-12-18):** CiteScore 8.9, Impact Factor 4.7.
- **Publishing options (accessed 2026-12-18):**
  - Subscription: "No publication fee charged to authors, and published
    articles are immediately available to subscribers." — **select this option.**
  - Open Access: APC USD 2,330 (excluding taxes).
- **Publishing timeline (journal page, 2026-12-18):** submission to first
  decision 5 days; submission to decision after review 78 days; submission to
  acceptance 154 days; acceptance to online publication 10 days.
- **Peer review (Guide for Authors, 2026-12-18):** "This journal follows a
  single anonymized review process." Typically at least two reviewers after
  editorial screening. The manuscript is therefore not anonymized; author
  name, affiliation, email and ORCID are on the title page.
- **Source:** https://www.sciencedirect.com/journal/computer-networks/publish/guide-for-authors
  and https://www.sciencedirect.com/journal/computer-networks/about/insights

## Guide-for-Authors requirements checked

| Item | Requirement | This package |
|---|---|---|
| File format | Editable `.doc`/`.docx` (or LaTeX); Word files single-column; no strikethrough/underline | `manuscript_comnet.docx` (single column, no strikethrough/underline) |
| Title page | Title, author names, affiliation with country, corresponding author and email, ORCID iD | Title, "Jongjae Lee (corresponding author)", "Independent Researcher, Seoul, Republic of Korea", `privat@naver.com`, ORCID `0009-0001-2693-1482` |
| Abstract | Concise and factual, **not exceeding 250 words** | 238 words |
| Keywords | 1 to 7 keywords | 7: x402, post-quantum cryptography, ML-DSA, Falcon, micropayments, EVM gas, fee-to-value ratio |
| Highlights | Separate editable file with "highlights" in the file name; 3–5 bullet points, max 85 characters including spaces | `highlights.docx` (5 bullets, 69–81 characters) |
| Graphical abstract | Encouraged (optional) | Not included |
| Figures | Cite in text, number in order, caption each; separate files recommended; text graphics may be embedded | Figure 1 and Figure 2 cited and embedded with captions; `Figure_1.png`, `Figure_2.png` also provided as separate 300 dpi files |
| Tables | Editable text, cited, numbered, captions; avoid vertical rules and shading in cells | 16 tables; horizontal rules only, 9 pt text |
| Article structure | Numbered sections and subsections; abstract not in section numbering | Numbered §1–§10, Appendix A |
| Acknowledgements | Directly before reference list | None (no individuals to acknowledge) |
| CRediT | Author contribution roles | Included before References |
| Competing interests | Declaration required | "The author declares no known competing financial interests or personal relationships..." |
| Funding | Standard sentence if no funding | "This research did not receive any specific grant..." |
| Generative AI | Statement as a new section before the reference list | Included ("Declaration of generative AI and AI-assisted technologies in the manuscript preparation process") |
| Data availability | Research data Option C: deposit in a relevant repository and link; otherwise a statement explaining why | Data availability statement included; points to the public GitHub repository `https://github.com/leeyonsei78/open_x402_pqc_bottleneck` (branch `paper/comnet-submission`), where all code, artifacts, and verification scripts are immediately available |
| References | Number in order of appearance with square brackets in text; consistent style at submission | 40 numbered references, cited as [n] |
| Vitae | Short biography (max 100 words) + passport-type photograph as a separate figure | `vitae_comnet.docx` (87-word biography with embedded passport-type photograph) and separate `author_photo.jpg` (1326 × 1824 px JPEG) |
| Supplementary material | Optional | None |

## Files in this package

- `paper/comnet/manuscript_comnet.docx` — main manuscript (331 KB)
- `paper/comnet/highlights.docx` — Highlights (10 KB)
- `paper/comnet/cover_letter_comnet.docx` — Cover Letter (12 KB)
- `paper/comnet/vitae_comnet.docx` — Author biography with passport-type
  photograph (87 words; photograph 3.5 cm wide)
- `paper/comnet/author_photo.jpg` — separate passport-type photograph
  (1326 × 1824 px JPEG)
- `paper/comnet/manuscript_comnet.md` — Markdown source derived from
  `paper/draft_en.md`
- `paper/comnet/vitae_comnet.md` — Markdown source of the author biography
- `paper/comnet/Figure_1.png`, `paper/comnet/Figure_2.png` — 300 dpi PNG
  renderings of `paper/artifacts/fig_latency.svg` and
  `paper/artifacts/fig_fee_to_value.svg`
- `paper/comnet/build_docx.py` — deterministic build script
- Copies of the four `.docx` files, the two `.png` figures, and
  `author_photo.jpg` are also in `documents/comnet-upload-20261218/`.

## Pre-submission actions (author)

- [ ] In Editorial Manager select **Subscription** (no Article Publishing
      Charge).
- [x] Repository made public (2026-12-18):
      `leeyonsei78/open_x402_pqc_bottleneck` is public on GitHub; the Data
      availability statement and cover letter point to
      `https://github.com/leeyonsei78/open_x402_pqc_bottleneck` (branch
      `paper/comnet-submission`).
- [x] Author biography and passport-type photo provided (journal asks for a
      vitae): `vitae_comnet.docx` (87 words, photograph embedded) and
      `author_photo.jpg`.
- [ ] Open `manuscript_comnet.docx` in Word once to check pagination of the 16
      tables and the two figures; the build was validated programmatically
      (fonts, margins, line numbers, table borders, image widths), but Word
      was not available in the build container.
- [ ] Complete the Elsevier declarations tool in the submission system.
- [ ] Check that the Conflict of Interest / Funding / GenAI statements entered
      in the system match the manuscript.
- [ ] The committed `fig_fee_to_value.svg` has a minor label overlap ("N=10"
      over the main title) inherited from the artifact's SVG coordinates; the
      figure is reproduced unchanged from the hash-pinned artifact.
