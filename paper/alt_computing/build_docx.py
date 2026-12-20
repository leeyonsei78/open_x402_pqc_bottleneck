"""Build Word (.docx) copies of the Computing (Springer) alternative package.

The Markdown files stay the source of truth; the .docx files are generated
from them and must not be edited by hand. This script is the alternative-
journal sibling of ``paper/comnet/build_docx.py`` and does not modify any
file under ``paper/comnet/`` or the canonical ``paper/draft_en.md``.

Usage (from the repository root):

    python paper/alt_computing/build_docx.py

Inputs:  paper/alt_computing/manuscript_Computing.md
         paper/alt_computing/COVER_LETTER_Computing.md
         paper/artifacts/fig_latency.svg
         paper/artifacts/fig_fee_to_value.svg
Outputs: paper/alt_computing/Figure_1.png
         paper/alt_computing/Figure_2.png
         paper/alt_computing/manuscript_Computing.docx
         paper/alt_computing/COVER_LETTER_Computing.docx

Requirements: pandoc (tested with 3.1.3) and python-docx; PyMuPDF (`pymupdf`)
renders the SVG artifacts to 300 dpi PNG. If PyMuPDF is absent and the PNG
already exists, the existing PNG is kept.

Formatting applied to the Word files: Times New Roman 12 pt body, black
headings, A4 page with 2.5 cm margins, tables with horizontal rules only and
9 pt text so that wide tables fit the single-column page, and figures fitted
to the 16 cm text width. No line numbers (Computing does not ask for them).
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
PAPER = HERE.parent
MANUSCRIPT_MD = HERE / "manuscript_Computing.md"
COVER_MD = HERE / "COVER_LETTER_Computing.md"
ARTIFACTS = PAPER / "artifacts"
FIGURES = (
    (ARTIFACTS / "fig_latency.svg", HERE / "Figure_1.png"),
    (ARTIFACTS / "fig_fee_to_value.svg", HERE / "Figure_2.png"),
)
MANUSCRIPT_DOCX = HERE / "manuscript_Computing.docx"
COVER_DOCX = HERE / "COVER_LETTER_Computing.docx"

FONT = "Times New Roman"
BODY_PT = 12
TABLE_PT = 9
HEADING_PT = {"Heading 1": 16, "Heading 2": 14, "Heading 3": 12}
PANDOC_FROM = "markdown-implicit_figures"
# Fixed timestamp so that pandoc writes the same document metadata each run
# (the .docx zip entry timestamps themselves are written by python-docx at save time).
SOURCE_DATE_EPOCH = "1797724800"  # 2026-12-20T00:00:00Z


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


def render_figures() -> None:
    """SVG -> 300 dpi PNG using PyMuPDF; keep an existing PNG if unavailable."""
    try:
        import pymupdf
    except ImportError:
        pymupdf = None
    for svg, png in FIGURES:
        if pymupdf is not None:
            doc = pymupdf.open(svg)
            page = doc[0]
            pix = page.get_pixmap(dpi=300)
            pix.save(png)
            doc.close()
        elif not png.exists():
            sys.exit(f"missing PyMuPDF and no existing {png.name}")
        else:
            print(f"warning: PyMuPDF not found; keeping existing {png.name}", file=sys.stderr)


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


def set_table_borders(table) -> None:
    """Horizontal rules only, matching the committed ComNet table styling."""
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
    figure_cm: float = 16.0,
    title: str | None = None,
) -> None:
    doc = Document(str(path))
    doc.core_properties.author = "Jongjae Lee"
    doc.core_properties.last_modified_by = "Jongjae Lee"
    if title:
        doc.core_properties.title = title
    for style in doc.styles:
        if style.type != 1:  # paragraph and character styles only
            continue
        name = style.name
        if name in HEADING_PT:
            set_style_font(style, HEADING_PT[name], bold=True)
        elif name in ("Verbatim Char", "Source Code"):
            continue  # keep the monospace font for code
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
    render_figures()

    pandoc(pandoc_bin, MANUSCRIPT_MD.read_text(encoding="utf-8"), MANUSCRIPT_DOCX)
    format_document(
        MANUSCRIPT_DOCX,
        title=(
            "Quantum-Resistant Signatures in x402 Micropayments: "
            "Signature, Gas, and Latency Bottlenecks"
        ),
    )

    pandoc(pandoc_bin, COVER_MD.read_text(encoding="utf-8"), COVER_DOCX)
    format_document(
        COVER_DOCX,
        title="Cover letter - Computing (Springer) submission",
    )

    for out in (
        *[png for _, png in FIGURES],
        MANUSCRIPT_DOCX,
        COVER_DOCX,
    ):
        print(f"wrote {out.relative_to(PAPER.parent)}")


if __name__ == "__main__":
    main()
