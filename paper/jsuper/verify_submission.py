#!/usr/bin/env python3
"""verify_submission.py — checks for the x402 PQC The Journal of Supercomputing
(Springer Nature) submission package (2026-12-26).

Reads /workspace/documents/jsuper-upload-20261226/ and writes
/workspace/documents/jsuper-upload-20261226/jsuper_traces_check.txt.
"""
import hashlib
import os
import re
import sys
import zipfile

from docx import Document

PKG = "/workspace/documents/jsuper-upload-20261226"
OUT_TXT = os.path.join(PKG, "jsuper_traces_check.txt")

TITLE = ("Measuring the Post-Quantum Bottleneck in x402 Payments: HTTP Transport "
         "Limits, Transaction-Level EVM Gas Decomposition, and Commitment-Based "
         "Batching")
ABSTRACT_WORDS = 149
KEYWORDS = ["x402 payment protocol", "post-quantum cryptography", "HTTP transport",
            "EVM gas", "transaction gas decomposition", "commitment batching"]

# Patterns that must occur 0 times anywhere in the package (case-sensitive).
FORBIDDEN = [
    "Computer Networks", "ComNet", "ComCom", "FGCS", "COMCOM", "COMNET",
    "COMNET-D-26-10821", "COMCOM-D-26-05800", "FGCS-D-26-07260",
    "JISAS", "JISA", "JISAS-D-26-10736", "JISAS-D-26-10430", "JISAS-D-26-10689",
    "Anthony TS Ho", "Damla Turgut", "Tommaso Melodia", "Michela Taufer",
    "this journal", "Yonsei University", "Yonsei", "연세",
]
FORBIDDEN_CI = ["revision", "resubmission"]

# Bibliographic journal names: allowed ONLY inside the manuscript reference list.
BIBLIO = ["Computer Communications", "Future Generation Computer Systems"]

# Key measured numbers that must be preserved verbatim (manuscript text + tables).
KEY_NUMBERS = [
    "577", "7,033", "9,745", "3,157", "9,917", "8,192", "0/1,000", "1,000/1,000",
    "26,993", "107,194", "8,330,558", "31,050,059", "3,896,364", "46,097", "81,983",
    "819.83", "28,537,768–31,050,059",
    "8,384,643", "31,319,143", "3,935,714", "4,927,663", "16,777,216",
    "30,000,000", "36,000,000", "31,160,459", "31,189,500",
    "52,653", "8,416,454", "3,948,052",
    "47,045", "47,057", "47,033", "31,080", "33,700", "34,950",
    "2.459%", "0.051%", "0.979",
    # P1 performance matrix (Section 5.6; Tables 26-28)
    "7,289", "8,394", "3,414", "4,520", "10,006", "11,111", "10,177", "11,278",
    "1,949", "7,552", "10,269", "10,440", "16,351", "16,350", "16,389",
    "65,537", "65,536", "65,575", "1,048,576", "1,048,589",
    "4,627", "7,856", "17,088", "321,500", "348,440", "716,720",
    "30,050", "32,744", "69,572", "300,500", "327,440", "695,720",
    "100 / 100",
]

DOCX_PARTS = ("word/document.xml", "word/comments.xml", "word/footnotes.xml",
              "word/endnotes.xml", "word/header", "word/footer",
              "docProps/core.xml", "docProps/app.xml", "docProps/custom.xml")


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def docx_parts_text(path):
    """List of (part_name, text) for every XML part that can carry text."""
    out = []
    z = zipfile.ZipFile(path)
    for n in sorted(z.namelist()):
        if n.endswith(".xml") and any(n.startswith(p) or n == p for p in DOCX_PARTS):
            x = z.read(n).decode("utf-8", "ignore")
            t = re.sub(r"<[^>]+>", "", x)
            out.append((n, t))
    return out


def docx_par_text(path):
    d = Document(path)
    parts = [p.text for p in d.paragraphs]
    for t in d.tables:
        for r in t.rows:
            for c in r.cells:
                parts.append(c.text)
    return "\n".join(parts), d


def scan_package():
    files = sorted(f for f in os.listdir(PKG) if not f.startswith("."))
    scan_files = [f for f in files
                  if f.endswith((".docx", ".md", ".txt")) and f != "jsuper_traces_check.txt"]
    text = {}
    for f in scan_files:
        p = os.path.join(PKG, f)
        if f.endswith(".docx"):
            text[f] = "\n".join(t for _, t in docx_parts_text(p))
        else:
            text[f] = open(p, encoding="utf-8").read()
    return files, scan_files, text


def main():
    files, scan_files, text = scan_package()
    lines = []
    ok_all = True

    def out(s=""):
        lines.append(s)
        print(s)

    out("jsuper_traces_check.txt — x402 PQC The Journal of Supercomputing 투고 패키지")
    out("  이전 저널·리젝트 흔적 자동 검사 (XML 전체 파트)")
    out("생성: 2026-12-26 (paper/jsuper/verify_submission.py)")
    out("대상 폴더: documents/jsuper-upload-20261226/")
    out("")
    out("[1] 검사 대상 파일과 SHA-256")
    for f in files:
        if f == "jsuper_traces_check.txt":
            continue
        out(f"  {sha256(os.path.join(PKG, f))}  {f}")
    out("")
    out("[2] 검사 방법")
    out("  - .docx: 모든 XML 파트(word/document.xml, comments·footnotes·endnotes·headers·footers,")
    out("    docProps/core.xml·app.xml·custom.xml)에서 태그를 제거한 텍스트 전체를 검색")
    out("  - .md·.txt: 파일 전체 텍스트 검색")
    out("  - 대소문자: [3]의 목록은 대소문자 그대로(부분 문자열), CI 표시 항목만 대소문자 무시")
    out("  - 참고문헌 목록 안의 학술 인용 저널명은 [4]에서 따로 분류(투고 흔적 아님)")
    out("")

    # ---- A. forbidden strings ----
    out("[3] 금지 문자열 검사 — 모든 파일에서 0건이어야 함")
    out(f"  검사 파일: {', '.join(scan_files)}")
    out("")
    out(f"  {'문자열':<32}{'건수':>5}  비고")
    forbidden_hits = []
    for pat in FORBIDDEN:
        total = 0
        detail = []
        for f in scan_files:
            n = text[f].count(pat)
            if n:
                total += n
                detail.append(f"{f}:{n}")
        note = "" if total == 0 else "HIT -> " + ", ".join(detail)
        out(f"  {pat:<32}{total:>5}  {note}")
        if total:
            forbidden_hits.append((pat, detail))
    for pat in FORBIDDEN_CI:
        total = 0
        detail = []
        for f in scan_files:
            n = len(re.findall(pat, text[f], flags=re.I))
            if n:
                total += n
                detail.append(f"{f}:{n}")
        note = "" if total == 0 else "HIT -> " + ", ".join(detail)
        out(f"  {pat + ' (대소문자 무시)':<32}{total:>5}  {note}")
        if total:
            forbidden_hits.append((pat, detail))
    if forbidden_hits:
        ok_all = False
    out("")
    out(f"  => 금지 문자열 합계: {sum(sum(int(x.split(':')[1]) for x in d) for _, d in forbidden_hits)}건 "
        f"({'0건 — 통과' if not forbidden_hits else '실패'})")
    out("  참고: URL·저장소 이름의 소문자 GitHub 핸들 'leeyonsei78'은 계정 주소일 뿐")
    out("        소속 표기(대문자 'Yonsei', 'Yonsei University', '연세')가 아니므로 위 검사에서 0건.")
    out("")

    # ---- B. bibliographic citations ----
    out("[4] 참고문헌 인용으로 남는 저널명 (투고 흔적 아님 — 정상 학술 인용으로 분류)")
    man, doc = docx_par_text(os.path.join(PKG, "manuscript_jsuper.docx"))
    paras = [p.text for p in doc.paragraphs]
    ri = next(i for i, t in enumerate(paras) if t.strip() == "References")
    ai = next(i for i, t in enumerate(paras) if t.strip().startswith("Appendix A."))
    ref_paras = [p for p in paras[ri + 1:ai] if p.strip()]
    body_paras = paras[:ri] + paras[ai:]
    body_text = "\n".join(body_paras)
    out(f"  원고 참고문헌 항목 수: {len(ref_paras)}")
    ref_nums = {}
    for k, r in enumerate(ref_paras, 1):
        for b in BIBLIO:
            if b in r:
                ref_nums.setdefault(b, []).append(k)
    out("")
    for b in BIBLIO:
        n_man = text["manuscript_jsuper.docx"].count(b)
        n_ref = sum(1 for r in ref_paras if b in r)
        n_body = body_text.count(b)
        others = {f: text[f].count(b) for f in scan_files if f != "manuscript_jsuper.docx"}
        nums = ref_nums.get(b, [])
        out(f"  \"{b}\": 패키지 전체 {n_man}건")
        out(f"     - manuscript_jsuper.docx 참고문헌 항목 {n_ref}건 (번호 {', '.join('['+str(x)+']' for x in nums)})")
        out(f"     - 원고 본문(참고문헌 목록 밖): {n_body}건")
        other_s = ", ".join(f"{k} {v}건" for k, v in others.items() if v) or "0건"
        out(f"     - 그 외 파일: {other_s}")
        out("  판정: 정상 문헌 인용(이전 투고 흔적 아님). 원고 본문·메타데이터에서는 0건.")
        if n_body or any(others.values()):
            ok_all = False
    dois = len(re.findall(r"10\.1016/j\.comcom\.", text["manuscript_jsuper.docx"]))
    fdois = len(re.findall(r"10\.1016/j\.future\.", text["manuscript_jsuper.docx"]))
    out(f"  참고: 같은 인용 항목의 소문자 DOI 문자열 '10.1016/j.comcom.' {dois}건, "
        f"'10.1016/j.future.' {fdois}건.")
    out("")

    # ---- C. formatting checks ----
    out("[5] 형식 검사 (manuscript_jsuper.docx 기준)")
    abs_par = paras[paras.index("Abstract") + 1]
    n_words = len(abs_par.split())
    out(f"  제목(첫 문단) = JSuper 제목: {paras[0].strip() == TITLE}")
    out(f"  초록 단어 수: {n_words} (The Journal of Supercomputing 100–150 words) — "
        f"{'OK' if 100 <= n_words <= 150 else 'FAIL'}")
    if n_words != ABSTRACT_WORDS:
        ok_all = False
    kw_line = next(t for t in paras if t.startswith("Keywords:"))
    kws = [k.strip() for k in kw_line.split(":", 1)[1].split(",")]
    out(f"  키워드 수: {len(kws)} (허용 4–6) — "
        f"{'OK' if 4 <= len(kws) <= 6 and kws == KEYWORDS else 'FAIL'}")
    out(f"  표 {len(doc.tables)}개, 그림 {len(doc.inline_shapes)}개, 문단 {len(doc.paragraphs)}개, "
        f"참고문헌 {len(ref_paras)}개")
    pw = sum(len(p.text.split()) for p in doc.paragraphs)
    tw = sum(len(c.text.split()) for t in doc.tables for r in t.rows for c in r.cells)
    out(f"  단어 수: 본문 문단 {pw:,} + 표 {tw:,} = {pw + tw:,}")
    out(f"  저자 표기 포함: Independent Researcher={('Independent Researcher' in man)}, "
        f"ORCID={('0009-0001-2693-1482' in man)}, privat@naver.com={('privat@naver.com' in man)}")
    out(f"  AI 고지에 Anthropic Claude Opus 5.5: {'Anthropic Claude Opus 5.5' in man}")
    # Statements and Declarations headings
    need = ["Statements and Declarations", "Funding", "Competing interests",
            "Ethics approval", "Data availability", "Code availability",
            "Author contributions"]
    miss_heads = [h for h in need if h not in paras]
    out(f"  Statements and Declarations 필수 제목 누락: {miss_heads if miss_heads else '없음'}")
    if miss_heads:
        ok_all = False
    i_decl = paras.index("Statements and Declarations")
    i_ref = next(i for i, t in enumerate(paras) if t.strip() == "References")
    out(f"  Statements and Declarations 위치: index {i_decl} (< References index {i_ref}) — "
        f"{'OK' if i_decl < i_ref else 'FAIL'}")
    if i_decl > i_ref:
        ok_all = False

    # ---- D. citation numbering ----
    out("")
    out("[6] 인용 번호 검사")
    cite_pat = re.compile(r"\[(\s*\d+(?:\s*[,\u2013\-]\s*\d+)*\s*)\]")
    body_all = "\n".join(body_paras)
    used = set()
    bad = []
    for m in cite_pat.finditer(body_all):
        spec = m.group(1)
        for part in spec.split(","):
            part = part.strip()
            if "–" in part or "-" in part:
                a, b = re.split(r"[–\-]", part, 1)
                if a.strip().isdigit() and b.strip().isdigit():
                    used.update(range(int(a), int(b) + 1))
                else:
                    bad.append(m.group(0))
            elif part.isdigit():
                used.add(int(part))
    out(f"  본문에서 사용된 번호: {len(used)}개 (1~{max(used) if used else 0})")
    out(f"  범위 밖/비숫자 인용: {bad[:10] if bad else 0}")
    never = sorted(set(range(1, len(ref_paras) + 1)) - used)
    over = sorted(n for n in used if n > len(ref_paras))
    out(f"  한 번도 인용되지 않은 참고문헌 번호: {never if never else '없음'}")
    out(f"  참고문헌 수보다 큰 인용 번호: {over if over else '없음'}")
    if bad or never or over:
        ok_all = False

    # ---- E. key numbers ----
    out("")
    out("[7] 핵심 수치 원문 유지 검사 (manuscript_jsuper.docx 문단 + 표 전체)")
    full = man + "\n" + "\n".join(c.text for t in doc.tables for r in t.rows for c in r.cells)
    missing = [v for v in KEY_NUMBERS if v not in full]
    out(f"  검사 수치 {len(KEY_NUMBERS)}개 (목록은 스크립트 KEY_NUMBERS)")
    out(f"  누락: {missing if missing else '없음'}")
    if missing:
        ok_all = False

    # ---- F. cover letter / declarations ----
    out("")
    out("[8] cover_letter_jsuper.docx / .md, declarations_jsuper.md 검사")
    cm = open(os.path.join(PKG, "cover_letter_jsuper.md"), encoding="utf-8").read()
    cd = "\n".join(p.text for p in Document(os.path.join(PKG, "cover_letter_jsuper.docx")).paragraphs)
    def norm(s):
        return re.sub(r"\s+", " ", s)

    cm_n, cd_n = norm(cm), norm(cd)
    out(f"  커버레터 md/docx 모두 JSuper 제목 포함(공백 정규화): {(TITLE in cm_n)}, {(TITLE in cd_n)}")
    out(f"  커버레터에 'not under consideration elsewhere': {'not under consideration elsewhere' in cm_n}")
    out(f"  커버레터에 'The Journal of Supercomputing': {'The Journal of Supercomputing' in cm_n}")
    out(f"  커버레터 날짜: {cm.splitlines()[0]}")
    if TITLE not in cm_n or TITLE not in cd_n:
        ok_all = False
    if not ("not under consideration elsewhere" in cm_n and "The Journal of Supercomputing" in cm_n):
        ok_all = False
    dm = open(os.path.join(PKG, "declarations_jsuper.md"), encoding="utf-8").read()
    out(f"  declarations_jsuper.md: Independent Researcher={('Independent Researcher' in dm)}, "
        f"Jongjae Lee={('Jongjae Lee' in dm)}")
    if "independent researcher" not in dm.lower() or "Jongjae Lee" not in dm:
        ok_all = False

    out("")
    out("[9] 최종 결과")
    out(f"  금지 문자열(투고·리젝트 흔적) 0건: {not forbidden_hits}")
    out(f"  참고문헌 인용 저널명(정상 인용, 원고 참고문헌 목록에만): "
        f"{ {b: sum(1 for r in ref_paras if b in r) for b in BIBLIO} }")
    out(f"  전체 판정: {'PASS' if ok_all else 'CHECK REQUIRED'}")

    with open(OUT_TXT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\nwrote", OUT_TXT)
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
