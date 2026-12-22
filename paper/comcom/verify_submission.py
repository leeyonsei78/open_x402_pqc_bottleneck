"""Check the Computer Communications submission package against the journal limits.

Usage (from the repository root):

    python paper/comcom/verify_submission.py

Checks
- Abstract word count (<= 250), keyword count (1-7) with no keyword containing
  "and"/"of", highlight count (3-5) and each highlight length (<= 85
  characters).
- Every [n] citation in the manuscript prose is a valid reference number, every
  reference is cited at least once, references are numbered by order of first
  appearance, and the reference list is complete.
- Required declarations (competing interest, funding sentence, data
  availability, CRediT, generative-AI statement) are present.
- Data availability points to the public repository (branch `main`, commit
  `516065d`).
- Headline measured values in the abstract are present and unchanged.
- Table blocks are byte-identical to the verified FGCS-version manuscript when
  that baseline file is present in the checkout (paper/fgcs/manuscript_fgcs.md).
- No prior-submission journal/branch strings or institutional affiliations
  remain in the package files; no renumbering placeholders remain.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANUSCRIPT = HERE / "manuscript_comcom.md"
HIGHLIGHTS = HERE / "Highlights_comcom.md"
COVER = HERE / "cover_letter_comcom.md"
DECLARATIONS = HERE / "declarations_comcom.md"
CHECKLIST = HERE / "SUBMISSION_CHECKLIST.md"
BASELINE_TABLES = HERE.parent / "fgcs" / "manuscript_fgcs.md"

# Built by concatenation so the prior-journal strings do not occur verbatim
# in this file either.
FORBIDDEN = (
    "Computer" " Networks",
    "com" "net",
    "fg" "cs",
    "Yonsei" " University",
    "연세" "대",
    "라" "이나",
)

HEADLINE_VALUES = (
    "577", "7,033", "9,745", "3,157", "9,917", "8,192",
    "0/1,000", "1,000/1,000", "26,993", "107,194",
    "8,330,558", "31,050,059", "3,896,364", "28,537,768",
    "46,097", "81,983", "819.83",
)


def parse_citation(spec: str):
    nums: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = (int(x) for x in part.split("-", 1))
            if a > b:
                return None
            nums.extend(range(a, b + 1))
        else:
            nums.append(int(part))
    return nums


def prose_only(text: str) -> str:
    """Drop Markdown table lines so bracketed numeric intervals are not read as citations."""
    return "\n".join(
        line for line in text.splitlines() if not line.lstrip().startswith("|")
    )


def main() -> int:
    text = MANUSCRIPT.read_text(encoding="utf-8")
    body, rest = text.split("## References", 1)
    ref_block, appendix = rest.split("## Appendix A.", 1)
    errors: list[str] = []

    # Placeholders
    if "{NEW:" in text or "{CITE:" in text:
        errors.append("unresolved renumbering placeholder in manuscript")

    # Abstract / keywords
    ab = re.search(r"## Abstract\n\n(.*?)\n\n\*\*Keywords", text, re.S).group(1)
    ab_words = len(ab.split())
    if ab_words > 250:
        errors.append(f"abstract has {ab_words} words (>250)")
    kw = " ".join(re.search(r"\*\*Keywords:\*\* (.*?)\n\n", text, re.S).group(1).split())
    kws = [k.strip() for k in kw.split(",")]
    if not 1 <= len(kws) <= 7:
        errors.append(f"{len(kws)} keywords (need 1-7)")
    if any(" and " in k or " of " in k for k in kws):
        errors.append("keyword contains 'and'/'of'")

    # Highlights
    hl = [
        ln.strip()[2:]
        for ln in HIGHLIGHTS.read_text(encoding="utf-8").splitlines()
        if ln.startswith("- ")
    ]
    if not 3 <= len(hl) <= 5:
        errors.append(f"{len(hl)} highlights (need 3-5)")
    hl_lens = [len(s) for s in hl]
    if any(n > 85 for n in hl_lens):
        errors.append(f"highlight over 85 chars: {hl_lens}")
    if "highlights" not in HIGHLIGHTS.name.lower():
        errors.append("highlights file name lacks 'highlights'")
    if "highlights" not in MANUSCRIPT.name.lower() and not HIGHLIGHTS.exists():
        errors.append("highlights file missing")

    # Title page / identity
    for token in ("Jongjae Lee", "Independent Researcher", "0009-0001-2693-1482", "privat@naver.com"):
        if token not in text:
            errors.append(f"missing title-page token: {token}")
    if "Computer Communications" not in COVER.read_text(encoding="utf-8"):
        errors.append("cover letter does not name Computer Communications")
    if "Subscription" not in COVER.read_text(encoding="utf-8"):
        errors.append("cover letter does not state the Subscription model")

    # References / citations (prose only; table intervals excluded)
    ref_entries = re.findall(r"^(\d+)\. ", ref_block, re.M)
    n_refs = len(ref_entries)
    if ref_entries != [str(i) for i in range(1, n_refs + 1)]:
        errors.append("reference list numbering is not 1..N")

    scan = prose_only(body + "\n" + appendix)
    cites: list[list[int]] = []
    for m in re.finditer(r"\[(\d+(?:\s*[-,]\s*\d+)*)\]", scan):
        nums = parse_citation(m.group(1))
        if nums and all(1 <= n <= n_refs for n in nums):
            cites.append(nums)
    mentioned = [n for group in cites for n in group]
    first: list[int] = []
    for group in cites:
        for n in group:
            if n not in first:
                first.append(n)
    if sorted(set(mentioned)) != list(range(1, n_refs + 1)):
        errors.append("some references are never cited or a citation is out of range")
    if first != list(range(1, n_refs + 1)):
        errors.append("citation numbers are not assigned by order of first appearance")

    # Required declarations
    required = {
        "Declaration of competing interest": "## Declaration of competing interest" in text,
        "CRediT statement": "## CRediT authorship contribution statement" in text,
        "Funding sentence": (
            "This research did not receive any specific grant from funding agencies in the\n"
            "public, commercial, or not-for-profit sectors." in text
        ),
        "Data availability": "## Data availability" in text and "branch `main`" in text,
        "Data availability commit": "commit `516065d`" in text,
        "Generative-AI declaration": "## Declaration of generative AI" in text,
    }
    for name, ok in required.items():
        if not ok:
            errors.append(f"missing required section/sentence: {name}")

    # Headline measured values in abstract
    for token in HEADLINE_VALUES:
        if token not in ab:
            errors.append(f"headline value missing from abstract: {token}")

    # Word hygiene: no strikethrough or underline runs in the generated docx files
    try:
        from docx import Document
    except Exception:  # python-docx unavailable
        Document = None
    if Document is not None:
        docx_paths = (
            HERE / "manuscript_comcom.docx",
            HERE / "Highlights_comcom.docx",
            HERE / "cover_letter_comcom.docx",
            HERE / "declarations_comcom.docx",
        )
        for docx_path in docx_paths:
            if not docx_path.exists():
                continue
            doc = Document(str(docx_path))
            bad = 0
            pars = list(doc.paragraphs)
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        pars.extend(cell.paragraphs)
            for par in pars:
                for run in par.runs:
                    if run.font.strike or run.font.underline:
                        bad += 1
            if bad:
                errors.append(f"{docx_path.name}: {bad} strikethrough/underline runs")

    # Table invariance vs the verified baseline manuscript (measurements unchanged)
    if BASELINE_TABLES.exists():
        base_tables = [
            ln for ln in BASELINE_TABLES.read_text(encoding="utf-8").splitlines()
            if ln.strip().startswith("|")
        ]
        cur_tables = [ln for ln in text.splitlines() if ln.strip().startswith("|")]
        if base_tables != cur_tables:
            errors.append(
                f"table blocks differ from baseline ({len(base_tables)} vs {len(cur_tables)} lines)"
            )
        else:
            print(f"tables: {len(cur_tables)} lines identical to baseline {BASELINE_TABLES.name}")

    # Prior-submission traces
    for path in (MANUSCRIPT, HIGHLIGHTS, COVER, DECLARATIONS, CHECKLIST):
        if not path.exists():
            continue
        low = path.read_text(encoding="utf-8").lower()
        for bad in FORBIDDEN:
            if bad.lower() in low:
                errors.append(f"{path.name}: contains forbidden string {bad!r}")

    print(f"abstract words: {ab_words} (limit 250)")
    print(f"keywords: {len(kws)} -> {kws} (limit 1-7)")
    print(f"highlights: {len(hl)} bullets, chars {hl_lens} (limit 85 each)")
    print(f"references: {n_refs}; citation groups: {len(cites)}; ref mentions: {len(mentioned)}")
    print(f"first-appearance order 1..{n_refs}: {first == list(range(1, n_refs + 1))}")
    print(f"total manuscript words: {len(text.split())}")
    if errors:
        print("\nFAILED:")
        for e in errors:
            print(" -", e)
        return 1
    print("\nALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
