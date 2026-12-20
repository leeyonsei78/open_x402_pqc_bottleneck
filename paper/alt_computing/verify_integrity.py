"""Integrity checks for the Computing (Springer) alternative package.

Verifies that the alternative manuscript keeps every measured value and every
table of the canonical ComNet manuscript (paper/draft_en.md) unchanged, and
that journal-specific requirements and author/affiliation rules are met.

Usage (from the repository root):

    python paper/alt_computing/verify_integrity.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAPER = HERE.parent
DRAFT = PAPER / "draft_en.md"
MANUSCRIPT = HERE / "manuscript_Computing.md"
COVER = HERE / "COVER_LETTER_Computing.md"

NUM_RE = re.compile(r"\d[\d,]*(?:\.\d+)?(?:e-?\d+)?")
EXPECTED_NEW_NUMERIC_TOKENS = {"7.4"}  # subsection number added in Section 7
FORBIDDEN_IN_MANUSCRIPT = (
    "Computer Networks",
    "Elsevier",
    "comnet",
    "Yonsei",
    "연세대",
    "LINA",
    "라이나",
    "paper/comnet-submission",
)
FORBIDDEN_IN_COVER = (
    "Computer Networks",
    "Elsevier",
    "comnet",
    "desk reject",
    "desk-reject",
    "rejected by",
    "rejection of",
    "previous journal",
    "prior journal",
    "previous submission",
    "resubmission",
    "Yonsei",
    "연세대",
    "LINA",
    "라이나",
)
SUBSCRIPTION_SENTENCE = "I request publication under the standard subscription model ($0 APC)"
AUTHOR_TOKENS = (
    "Jongjae Lee",
    "Independent Researcher, Seoul, Republic of Korea",
    "privat@naver.com",
    "0009-0001-2693-1482",
)


def table_blocks(text: str) -> list[str]:
    blocks: list[str] = []
    cur: list[str] = []
    for line in text.split("\n"):
        if line.startswith("|"):
            cur.append(line)
        elif cur:
            blocks.append("\n".join(cur))
            cur = []
    if cur:
        blocks.append("\n".join(cur))
    return blocks


def main() -> int:
    errors: list[str] = []
    draft = DRAFT.read_text(encoding="utf-8")
    alt = MANUSCRIPT.read_text(encoding="utf-8")
    cover = COVER.read_text(encoding="utf-8")

    # 1. All tables identical, in the same order.
    draft_tables = table_blocks(draft)
    alt_tables = table_blocks(alt)
    if len(draft_tables) != 16:
        errors.append(f"expected 16 table blocks in draft_en.md, got {len(draft_tables)}")
    if draft_tables != alt_tables:
        errors.append("table blocks differ between draft_en.md and manuscript_Computing.md")

    # 2. No numeric token that does not already occur in draft_en.md.
    new_tokens = sorted(set(NUM_RE.findall(alt)) - set(NUM_RE.findall(draft)))
    if set(new_tokens) != EXPECTED_NEW_NUMERIC_TOKENS:
        errors.append(f"unexpected new numeric tokens in alternative manuscript: {new_tokens}")

    # 3. Abstract 150-250 words (Computing) and 4-6 keywords.
    m = re.search(r"## Abstract\n\n(.*?)\n\n\*\*Keywords:", alt, re.S)
    if not m:
        errors.append("abstract block not found")
    else:
        words = re.sub(r"\s+", " ", m.group(1)).strip().split()
        if not (150 <= len(words) <= 250):
            errors.append(f"abstract word count {len(words)} outside 150-250")
        print(f"abstract words: {len(words)}")
    k = re.search(r"\*\*Keywords:\*\*(.*?)\n\n", alt, re.S)
    if not k:
        errors.append("keywords line not found")
    else:
        kws = [w.strip() for w in re.sub(r"\s+", " ", k.group(1)).split(",") if w.strip()]
        if not (4 <= len(kws) <= 6):
            errors.append(f"keyword count {len(kws)} outside 4-6")
        print(f"keywords ({len(kws)}): {', '.join(kws)}")

    # 4. Numbered table and figure captions.
    for n in range(1, 17):
        if f"**Table {n}**" not in alt:
            errors.append(f"missing caption **Table {n}**")
    for n in (1, 2):
        if f"**Fig. {n}**" not in alt:
            errors.append(f"missing caption **Fig. {n}**")

    # 5. Forbidden journal/affiliation strings.
    for token in FORBIDDEN_IN_MANUSCRIPT:
        if token in alt:
            errors.append(f"forbidden string {token!r} in manuscript_Computing.md")
    for token in FORBIDDEN_IN_COVER:
        if token in cover:
            errors.append(f"forbidden string {token!r} in COVER_LETTER_Computing.md")

    # 6. Author block and cover-letter requirements.
    for token in AUTHOR_TOKENS:
        if token not in alt:
            errors.append(f"author token {token!r} missing in manuscript")
        if token not in cover:
            errors.append(f"author token {token!r} missing in cover letter")
    if SUBSCRIPTION_SENTENCE not in cover:
        errors.append("subscription-model sentence missing from cover letter")

    # 7. Data availability points at this branch.
    if alt.count("alt/computing") < 2:
        errors.append("expected at least two alt/computing branch references")

    if errors:
        for e in errors:
            print("FAIL:", e)
        return 1
    print("PASS: tables identical (16), numeric vocabulary unchanged, abstract/keywords in range,")
    print("      captions present, author block and cover-letter requirements satisfied.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
