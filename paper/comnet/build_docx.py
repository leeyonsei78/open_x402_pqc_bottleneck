"""Build Word (.docx) copies of the Computer Networks submission package.

The Markdown files stay the source of truth; the .docx files are generated
from them and must not be edited by hand.

Usage (from the repository root):

    python paper/comnet/build_docx.py

Inputs:  paper/draft_en.md (canonical manuscript),
         paper/comnet/highlights.md,
         paper/comnet/cover_letter_comnet.md,
         paper/comnet/vitae_comnet.md,
         paper/comnet/author_photo.jpg,
         paper/artifacts/fig_latency.svg,
         paper/artifacts/fig_fee_to_value.svg
Outputs: paper/comnet/manuscript_comnet.md (derived copy of draft_en.md),
         paper/comnet/manuscript_comnet.docx,
         paper/comnet/highlights.docx,
         paper/comnet/cover_letter_comnet.docx,
         paper/comnet/vitae_comnet.docx,
         paper/comnet/Figure_1.png, paper/comnet/Figure_2.png

Requirements: pandoc (tested with 3.1.3) and python-docx; PyMuPDF (`pymupdf`)
renders the SVG artifacts to 300 dpi PNG. If PyMuPDF is absent and the PNG
already exists, the existing PNG is kept.

What the script does, and nothing more:
1. Renders the two committed SVG figures to 300 dpi PNG (older Word versions
   do not display embedded SVG reliably).
2. Copies paper/draft_en.md to paper/comnet/manuscript_comnet.md, dropping the
   internal `**Status:**` metadata paragraph and rewriting the figure paths to
   the PNG files beside it.
3. Runs pandoc on the Markdown text. Implicit figure captions are disabled,
   because the manuscript already has its own "**Figure N.**" caption
   paragraph below each image. The author photograph in `vitae_comnet.md` is
   embedded from `author_photo.jpg` and sized to 3.5 cm wide.
4. Formats the Word files for review: Times New Roman 12 pt body, black
   headings, A4 page with 2.5 cm margins, continuous line numbers on the
   manuscript, and tables with horizontal rules only and 9 pt text so that
   wide tables fit the single-column page.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
PAPER = HERE.parent
DRAFT_MD = PAPER / "draft_en.md"
MANUSCRIPT_MD = HERE / "manuscript_comnet.md"
HIGHLIGHTS_MD = HERE / "highlights.md"
COVER_MD = HERE / "cover_letter_comnet.md"
VITAE_MD = HERE / "vitae_comnet.md"
AUTHOR_PHOTO_CM = 3.5  # passport-type photograph, 3.5 x 4.8 cm (1326 x 1824 px)
ARTIFACTS = PAPER / "artifacts"
FIGURES = (
    (ARTIFACTS / "fig_latency.svg", HERE / "Figure_1.png"),
    (ARTIFACTS / "fig_fee_to_value.svg", HERE / "Figure_2.png"),
)
MANUSCRIPT_DOCX = HERE / "manuscript_comnet.docx"
HIGHLIGHTS_DOCX = HERE / "highlights.docx"
COVER_DOCX = HERE / "cover_letter_comnet.docx"
VITAE_DOCX = HERE / "vitae_comnet.docx"

FONT = "Times New Roman"
BODY_PT = 12
TABLE_PT = 9
HEADING_PT = {"Heading 1": 16, "Heading 2": 14, "Heading 3": 12}
PANDOC_FROM = "markdown-implicit_figures"
# Fixed timestamp so that pandoc writes the same document metadata each run.
SOURCE_DATE_EPOCH = "1797552000"  # 2026-12-18T00:00:00Z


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


def prepare_manuscript_markdown() -> str:
    text = DRAFT_MD.read_text(encoding="utf-8")
    # Drop the internal status paragraph (kept in draft_en.md, not submitted).
    text, count = re.subn(
        r"\n\*\*Status:\*\*.*?\n\n", "\n\n", text, count=1, flags=re.S
    )
    if count != 1:
        sys.exit("expected exactly one **Status:** paragraph in draft_en.md")
    for svg, png in FIGURES:
        old = f"](comnet/{png.name})"
        new = f"]({png.name})"
        if text.count(old) != 1:
            sys.exit(f"expected exactly one reference to {old!r} in draft_en.md")
        text = text.replace(old, new)
    MANUSCRIPT_MD.write_text(text, encoding="utf-8", newline="\n")
    return text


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


def add_line_numbers(section) -> None:
    sect_pr = section._sectPr
    for old in sect_pr.findall(qn("w:lnNumType")):
        sect_pr.remove(old)
    ln = OxmlElement("w:lnNumType")
    ln.set(qn("w:countBy"), "1")
    ln.set(qn("w:restart"), "continuous")
    ln.set(qn("w:distance"), "283")  # about 0.5 cm from the text
    pg_mar = sect_pr.find(qn("w:pgMar"))
    if pg_mar is not None:
        pg_mar.addnext(ln)
    else:
        sect_pr.append(ln)


def set_table_borders(table) -> None:
    """Horizontal rules only (Computer Networks: avoid vertical rules/shading)."""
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
        if line_numbers:
            add_line_numbers(section)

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

    manuscript_text = prepare_manuscript_markdown()
    pandoc(pandoc_bin, manuscript_text, MANUSCRIPT_DOCX)
    format_document(
        MANUSCRIPT_DOCX,
        line_numbers=True,
        title=(
            "Quantum-Resistant Signatures in x402 Micropayments: "
            "Signature, Gas, and Latency Bottlenecks"
        ),
    )

    pandoc(pandoc_bin, HIGHLIGHTS_MD.read_text(encoding="utf-8"), HIGHLIGHTS_DOCX)
    format_document(
        HIGHLIGHTS_DOCX,
        line_numbers=False,
        title="Highlights - Quantum-Resistant Signatures in x402 Micropayments",
    )

    pandoc(pandoc_bin, COVER_MD.read_text(encoding="utf-8"), COVER_DOCX)
    format_document(
        COVER_DOCX,
        line_numbers=False,
        title="Cover letter - Computer Networks submission",
    )

    # Author biography with passport-type photograph (journal asks for a vitae
    # of at most 100 words plus a separate photograph).
    pandoc(pandoc_bin, VITAE_MD.read_text(encoding="utf-8"), VITAE_DOCX)
    format_document(
        VITAE_DOCX,
        line_numbers=False,
        figure_cm=AUTHOR_PHOTO_CM,
        title="Author biography - Jongjae Lee",
    )

    for out in (
        *[png for _, png in FIGURES],
        MANUSCRIPT_MD,
        MANUSCRIPT_DOCX,
        HIGHLIGHTS_DOCX,
        COVER_DOCX,
        VITAE_DOCX,
    ):
        print(f"wrote {out.relative_to(PAPER.parent)}")


if __name__ == "__main__":
    main()
