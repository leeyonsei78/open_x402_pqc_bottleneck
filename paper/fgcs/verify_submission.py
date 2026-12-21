"""Check the FGCS submission package against the journal's formal limits.

Usage (from the repository root):

    python paper/fgcs/verify_submission.py

Checks
- Abstract word count (<= 250), keyword count (6-10), highlight count (3-5) and
  each highlight length (<= 85 characters), vitae word count (<= 100).
- Every [n] citation in the manuscript body is a valid reference number, every
  reference is cited at least once, references are numbered by order of first
  appearance, and the reference list is complete.
- Required declarations (competing interest, funding sentence, data
  availability, CRediT, generative-AI statement) are present.
- No prior-submission strings remain in the manuscript, highlights, cover
  letter or checklist.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANUSCRIPT = HERE / "manuscript_fgcs.md"
HIGHLIGHTS = HERE / "Highlights_fgcs.md"
COVER = HERE / "cover_letter_fgcs.md"
VITAE = HERE / "vitae_fgcs.md"
CHECKLIST = HERE / "SUBMISSION_CHECKLIST.md"

# Built by concatenation so the prior-journal strings do not occur verbatim
# in this file either.
FORBIDDEN = ("Computer" " Networks", "com" "net", "Yonsei" " University")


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


def main() -> int:
    text = MANUSCRIPT.read_text(encoding="utf-8")
    body, rest = text.split("## References", 1)
    ref_block, appendix = rest.split("## Appendix A.", 1)
    errors: list[str] = []

    # Abstract / keywords
    ab = re.search(r"## Abstract\n\n(.*?)\n\n\*\*Keywords", text, re.S).group(1)
    ab_words = len(ab.split())
    if ab_words > 250:
        errors.append(f"abstract has {ab_words} words (>250)")
    kw = " ".join(re.search(r"\*\*Keywords:\*\* (.*?)\n\n", text, re.S).group(1).split())
    kws = [k.strip() for k in kw.split(",")]
    if not 6 <= len(kws) <= 10:
        errors.append(f"{len(kws)} keywords (need 6-10)")
    if any(" and " in k or " of " in k for k in kws):
        errors.append("keyword contains 'and'/'of'")

    # Highlights
    hl = [ln.strip()[2:] for ln in HIGHLIGHTS.read_text(encoding="utf-8").splitlines() if ln.startswith("- ")]
    if not 3 <= len(hl) <= 5:
        errors.append(f"{len(hl)} highlights (need 3-5)")
    hl_lens = [len(s) for s in hl]
    if any(n > 85 for n in hl_lens):
        errors.append(f"highlight over 85 chars: {hl_lens}")

    # Vitae
    vt = VITAE.read_text(encoding="utf-8")
    bio = vt.split("![Author photograph](author_photo.jpg)", 1)[1].strip()
    bio_words = len(bio.split())
    if bio_words > 100:
        errors.append(f"vitae has {bio_words} words (>100)")

    # References / citations
    ref_entries = re.findall(r"^(\d+)\. ", ref_block, re.M)
    n_refs = len(ref_entries)
    if ref_entries != [str(i) for i in range(1, n_refs + 1)]:
        errors.append("reference list numbering is not 1..N")

    scan = body + "\n" + appendix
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
        "Generative-AI declaration": "## Declaration of generative AI" in text,
    }
    for name, ok in required.items():
        if not ok:
            errors.append(f"missing required section/sentence: {name}")

    # Prior-submission traces
    for path in (MANUSCRIPT, HIGHLIGHTS, COVER, CHECKLIST):
        if not path.exists():
            continue
        low = path.read_text(encoding="utf-8").lower()
        for bad in FORBIDDEN:
            if bad.lower() in low:
                errors.append(f"{path.name}: contains forbidden string {bad!r}")

    print(f"abstract words: {ab_words} (limit 250)")
    print(f"keywords: {len(kws)} -> {kws}")
    print(f"highlights: {len(hl)} bullets, chars {hl_lens} (limit 85 each)")
    print(f"vitae words: {bio_words} (limit 100)")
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
