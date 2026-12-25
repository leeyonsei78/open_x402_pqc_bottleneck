"""Build the Word (.docx) copies of the Journal of Supercomputing submission
package in paper/jsuper/.

The Markdown files are the source of truth; the .docx files are generated from
them and must not be edited by hand.

Usage (from the repository root):

    python paper/jsuper/build_docx.py

Inputs:  paper/jsuper/manuscript_jsuper.md,
         paper/jsuper/cover_letter_jsuper.md,
         paper/jsuper/declarations_jsuper.md,
         paper/jsuper/Figure_1.png, paper/jsuper/Figure_2.png
Outputs: paper/jsuper/manuscript_jsuper.docx,
         paper/jsuper/cover_letter_jsuper.docx,
         paper/jsuper/declarations_jsuper.docx

Requirements: pandoc (tested with 3.1.3) and python-docx.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
MANUSCRIPT_MD = HERE / "manuscript_jsuper.md"
COVER_MD = HERE / "cover_letter_jsuper.md"
DECLARATIONS_MD = HERE / "declarations_jsuper.md"
FIGURES = (HERE / "Figure_1.png", HERE / "Figure_2.png")
MANUSCRIPT_DOCX = HERE / "manuscript_jsuper.docx"
COVER_DOCX = HERE / "cover_letter_jsuper.docx"
DECLARATIONS_DOCX = HERE / "declarations_jsuper.docx"

FONT = "Times New Roman"
BODY_PT = 12
TABLE_PT = 9
CODE_PT = 8
HEADING_PT = {"Heading 1": 16, "Heading 2": 14, "Heading 3": 12, "Heading 4": 11}
PANDOC_FROM = "markdown-implicit_figures"
SOURCE_DATE_EPOCH = "1798243200"  # 2026-12-26T00:00:00Z

TITLE = (
    "Measuring the Post-Quantum Bottleneck in x402 Payments: HTTP Transport "
    "Limits, Transaction-Level EVM Gas Decomposition, and Commitment-Based "
    "Batching"
)
KEYWORDS = (
    "x402 payment protocol; post-quantum cryptography; HTTP transport; EVM gas; "
    "transaction gas decomposition; commitment batching"
)


def run(cmd: list[str], **kwargs) -> None:
    subprocess.run(cmd, check=True, **kwargs)


def find_pandoc() -> str:
    candidates = [
        os.environ.get("PANDOC"),
        shutil.which("pandoc"),
        "/workspace/.tmp_pandoc/pandoc-3.1.3/bin/pandoc",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return candidate
    sys.exit("missing required tool: pandoc")


def check_figures() -> None:
    for fig in FIGURES:
        if not fig.exists():
            sys.exit(f"missing required figure: {fig.name}")


def pandoc(pandoc_bin: str, markdown_text: str, out: Path) -> None:
    env = dict(os.environ, SOURCE_DATE_EPOCH=SOURCE_DATE_EPOCH)
    run(
        [
            pandoc_bin,
            "-f",
            PANDOC_FROM,
            "-t",
            "docx",
            "--resource-path",
            str(HERE),
            "-o",
            str(out),
        ],
        input=markdown_text.encode("utf-8"),
        env=env,
    )


def set_style_font(style, size_pt: int | None = None, bold: bool | None = None) -> None:
    font = style.font
    font.name = FONT
    font.color.rgb = RGBColor(0, 0, 0)
    if size_pt is not None:
        font.size = Pt(size_pt)
    if bold is not None:
        font.bold = bold
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), FONT)
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        rfonts.attrib.pop(qn(attr), None)


def set_code_style_font(style, size_pt: int) -> None:
    """Keep the monospace font of code blocks but shrink it to fit algorithms."""
    style.font.size = Pt(size_pt)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is not None:
        for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rfonts.set(qn(attr), "Courier New")
    pf = style.paragraph_format
    pf.space_after = Pt(4)
    pf.space_before = Pt(4)


def set_table_borders(table) -> None:
    """Horizontal rules only: avoid vertical rules and cell shading."""
    tbl_pr = table._tbl.tblPr
    for old in tbl_pr.findall(qn("w:tblBorders")):
        tbl_pr.remove(old)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "bottom", "insideH"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "000000")
        borders.append(el)
    tbl_pr.append(borders)


def format_document(
    path: Path,
    line_numbers: bool,
    figure_cm: float = 16.0,
    title: str | None = None,
    subject: str | None = None,
    keywords: str | None = None,
) -> None:
    doc = Document(str(path))
    doc.core_properties.author = "Jongjae Lee"
    doc.core_properties.last_modified_by = "Jongjae Lee"
    if title:
        doc.core_properties.title = title
    if subject:
        doc.core_properties.subject = subject
    if keywords:
        doc.core_properties.keywords = keywords
    for style in doc.styles:
        if style.type != 1:  # paragraph and character styles only
            continue
        name = style.name
        if name in HEADING_PT:
            set_style_font(style, HEADING_PT[name], bold=True)
        elif name in ("Verbatim Char", "Source Code"):
            set_code_style_font(style, CODE_PT)
        else:
            set_style_font(style, BODY_PT)
    for name in ("Normal", "Body Text", "First Paragraph", "Compact"):
        if name in [s.name for s in doc.styles]:
            set_style_font(doc.styles[name], BODY_PT)

    for section in doc.sections:
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
            setattr(section, side, Cm(2.5))

    for table in doc.tables:
        set_table_borders(table)
        for row in table.rows:
            for cell in row.cells:
                for par in cell.paragraphs:
                    for r in par.runs:
                        r.font.size = Pt(TABLE_PT)

    # Fit figures to the text width (16 cm on A4 with 2.5 cm margins).
    for shape in doc.inline_shapes:
        ratio = shape.height / shape.width
        shape.width = Cm(figure_cm)
        shape.height = int(Cm(figure_cm) * ratio)

    doc.save(str(path))


def main() -> None:
    pandoc_bin = find_pandoc()
    check_figures()

    pandoc(pandoc_bin, MANUSCRIPT_MD.read_text(encoding="utf-8"), MANUSCRIPT_DOCX)
    format_document(
        MANUSCRIPT_DOCX,
        line_numbers=False,
        title=TITLE,
        subject=(
            "The Journal of Supercomputing (Springer Nature) - submission "
            "manuscript (prepared 2026-12-26); subscription publishing route"
        ),
        keywords=KEYWORDS,
    )

    pandoc(pandoc_bin, COVER_MD.read_text(encoding="utf-8"), COVER_DOCX)
    format_document(
        COVER_DOCX,
        line_numbers=False,
        title="Cover letter - The Journal of Supercomputing submission",
    )

    pandoc(pandoc_bin, DECLARATIONS_MD.read_text(encoding="utf-8"), DECLARATIONS_DOCX)
    format_document(
        DECLARATIONS_DOCX,
        line_numbers=False,
        title="Statements and Declarations - The Journal of Supercomputing submission",
    )

    for out in (MANUSCRIPT_DOCX, COVER_DOCX, DECLARATIONS_DOCX):
        print(f"wrote {out.relative_to(HERE.parent.parent)}")


if __name__ == "__main__":
    main()
