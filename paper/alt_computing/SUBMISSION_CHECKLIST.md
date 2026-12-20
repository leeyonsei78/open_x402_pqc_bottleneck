# Computing (Springer) 대안 투고 체크리스트 — 2026-12-20

> 이 패키지는 `leeyonsei78/open_x402_pqc_bottleneck`의 Computer Networks 심사(제출본)가 데스크 리젝트되는 경우를 대비한 **사전 준비본**이다. 이 작업에서는 어떤 포털에도 투고하지 않았다.

## 저널 기본 정보 (2026-12-20 확인)

- **저널:** *Computing* (Springer, Springer-Verlag GmbH Austria, part of Springer Nature) — Hybrid 출판 모델
- **ISSN:** Print 0010-485X / Electronic 1436-5057
- **Editor-in-Chief:** Schahram Dustdar (저널 홈페이지)
- **지표(저널 홈페이지):** Journal Impact Factor 3.6 (2025), 5-year Journal Impact Factor 3.4 (2025), submission to first decision 중앙값 6일, downloads 352.4k (2025). 색인 목록에 Science Citation Index Expanded(SCIE) 포함. JCR 구간(Q2)은 이번 실행에서 Springer 페이지에 표기되어 있지 않아 독립 확인하지 않았다(브리프 표기: SCIE Q2).
- **출판 비용 (How to publish with us, 2026-12-20):**
  - **Subscription publishing model — APC 없음 (no APC charges apply).** → 이 패키지는 이 모델을 요청한다.
  - Open access(Open Choice) — APC £2,490.00 GBP / $3,390.00 USD / €2,790.00 EUR (+VAT/현지세). 두 모델은 **채택(accept) 후** 선택한다.
  - 그 외 출판비 없음(인쇄판 컬러 재현 제외).
- **Aims and scope (2026-12-20):** "Computing publishes original papers, short communications and surveys on all fields of computing ... the essential criteria are computational relevance and systematic foundation of results." 주제 목록: autonomic, adaptive, dependable computing / parallel computing / **services computing and cloud computing** / green computing / **internet computing** / business process computing / software evolution and mining / **architectural concepts for systems** / network science, social networks, collective intelligence.
- **출처:**
  - https://link.springer.com/journal/607 (홈페이지·지표·Hybrid)
  - https://link.springer.com/journal/607/aims-and-scope
  - https://link.springer.com/journal/607/submission-guidelines
  - https://link.springer.com/journal/607/how-to-publish-with-us (APC·출판 모델)

## 반드시 알아야 할 지침 충돌 2건 (제출 전 결정 필요)

1. **사설 이메일 반송 조항.** Aims and scope와 Submission guidelines 양쪽에 "Authors are requested to use their professional/institutional email address. **Submissions using a private email address will be sent back.**"가 명시되어 있다. 같은 지침은 소속이 없는 저자에 대해 "we will only capture their city and country of residence, not their e-mail address unless specifically requested"라고도 한다.
   - 이 패키지는 브리프 지시대로 저자 이메일을 `privat@naver.com`으로 두었다(연세대·라이나 표기 금지).
   - 따라서 이 그대로 제출하면 지침상 **반송될 수 있다.** 실제로 사용하기 전에 (a) 기관/직장 이메일 사용 가능 여부를 정하거나, (b) 편집부에 독립 연구자·사설 이메일의 예외 적용을 문의해야 한다. (이 작업에서는 어떤 이메일도 새로 만들거나 바꾸지 않았다.)
2. **LaTeX 전용 및 25페이지 한도.** "Manuscripts should be submitted in LaTeX. We recommend Springer Nature's LaTeX template.", "Word files are accepted only on exception.", "All submissions to the journal must use the journal's one-column LaTeX template (formatting option 'smallextended'). Initial submissions can be submitted as pdf documents ... cannot exceed 25 pages when formatted according to the one-column LaTeX template."
   - 브리프에 따라 이번 산출물은 `.docx`다. 실제 투고 시에는 일렬(smallextended) LaTeX 템플릿으로 변환해 PDF로 컴파일하고 **25페이지 이내**인지 확인해야 한다. 현재 원고 분량(표 행 제외 산문 약 7,100단어 + 표 16개 + 그림 2개)은 25페이지를 넘을 가능성이 있어 변환 후 확인·조정이 필요하다. 이 컨테이너에는 Word/LibreOffice가 없어 페이지 수를 렌더링해 세지 못했다.

## Guide-for-Authors 요구사항 대비 이 패키지

| 항목 | Computing 요구사항 (2026-12-20 확인) | 이 패키지 |
|---|---|---|
| 파일 형식 | LaTeX(일렬 `smallextended`) 우선, PDF 초기 투고 가능; Word는 예외적 허용 | `manuscript_Computing.docx`(단일 열, Times New Roman 12pt, A4, 2.5cm 여백). LaTeX 변환은 제출 전 과제 |
| 분량 | 일렬 LaTeX 템플릿으로 25페이지 이내 | 페이지 수 미확인(위 충돌 2번) |
| 제목 페이지 | 제목, 저자명, 소속(도시·국가), 교신저자 표시와 이메일, 16자리 ORCID | "Jongjae Lee (corresponding author)", "Independent Researcher, Seoul, Republic of Korea", `privat@naver.com`, ORCID `https://orcid.org/0009-0001-2693-1482` |
| 초록 | 150–250단어, 정의 없는 약어·미지정 인용 금지 | 242단어 |
| 키워드 | 4–6개 | 6개: x402, post-quantum cryptography, ML-DSA, Falcon, performance measurement, EVM gas |
| 요약 + 커버레터 | 모든 투고에 **독창성·참신성과 "무엇을 어떻게 평가했는지"를 밝히는 요약**이 필요하고, **왜 Computing이 맞는 플랫폼인지** 밝히는 짧은 커버레터가 필요 | `COVER_LETTER_Computing.docx`에 "Why Computing is the right platform", "Summary, novelty, and evaluation", 평가 방법 서술, 주요 결과를 모두 포함. 포털의 Summary 칸에도 같은 내용을 쓸 수 있다 |
| Statements and Declarations | "Statements and Declarations" 절 아래 Competing Interests 등 필수 | `## Statements and Declarations` 아래 Competing interests / Funding / Author contributions / Data availability / Ethics declaration / Use of AI-assisted technologies |
| LLM 사용 | LLM 사용은 Methods 절에 기재 (AI 교정만 한 경우 제외) | §4.1 말미에 사용 문단 + 선언부 `Use of AI-assisted technologies` |
| 참고문헌 | 본문은 대괄호 숫자 `[n]`; 참고문헌 목록은 순번, DOI 전체 링크; Springer basic 양식 예시 | 본문 `[n]` 인용 유지. 목록은 검증된 40개 항목(APA식 표기, DOI 포함)을 그대로 보존. Springer basic 양식으로의 일괄 변환은 제출 전 선택 사항 |
| 표 | 아라비아 숫자 번호, 캡션(제목) 제공, 본문에서 순서대로 인용 | 표 1–16에 `**Table N**` 캡션 추가, 본문에서 `Table N`으로 인용. 표 내용은 제출본과 동일. 가로 괘선만 사용, 9pt |
| 그림 | 별도 전자 파일, 300 dpi 이상(하프톤), 본문에서 인용, 캡션은 원고 본문에 `Fig. N` 굵게(번호 뒤 구두점 없음) | `Fig. 1`, `Fig. 2` 캡션·참조. `Figure_1.png`, `Figure_2.png`(300 dpi). 제출 시 파일명 `Fig1`/`Fig2` 규칙 확인 필요 |
| Data availability | 원 연구 논문은 Data Availability Statement 필수 | §9.1 및 `### Data availability`에 공개 저장소 `https://github.com/leeyonsei78/open_x402_pqc_bottleneck`(branch `alt/computing`) 명시 |
| 연구 데이터 정책 | Springer Nature research data policy | 합성 데이터, 공개 저장소에 코드·산출물·매니페스트 공개 |
| 이해상충·재정 | Competing Interests, Funding 공개 | 선언부에 포함(이해상충 없음, 특정 지원 없음) |
| 저자 이메일 | 기관/직업 이메일 요청, 사설 이메일은 반송 | `privat@naver.com` — 위 충돌 1번 참고 |
| 구독 모델 요청 | 채택 후 Subscription/Open access 선택(구독은 APC $0) | 커버레터에 "I request publication under the standard subscription model ($0 APC)." 명시 |

## 이 패키지 파일

- `paper/alt_computing/manuscript_Computing.md` — 원고 원본(Markdown)
- `paper/alt_computing/manuscript_Computing.docx` — 원고(Word, 16표·2그림 포함)
- `paper/alt_computing/COVER_LETTER_Computing.md` / `COVER_LETTER_Computing.docx` — 커버레터
- `paper/alt_computing/Figure_1.png`, `Figure_2.png` — 300 dpi 그림(원본 SVG는 `paper/artifacts/fig_latency.svg`, `fig_fee_to_value.svg`)
- `paper/alt_computing/build_docx.py` — docx 빌드 스크립트(고정 `SOURCE_DATE_EPOCH=1797724800`으로 문서 메타데이터 날짜 고정; docx zip 엔트리 타임스탬프는 실행 시각)
- `paper/alt_computing/verify_integrity.py` — 표·수치 불변성, 초록/키워드, 금지 문자열, 커버레터 요구 검사
- `paper/alt_computing/ALT_DIFF_NOTES.md` — 제출본(`paper/draft_en.md`) 대비 변경 기록
- `paper/alt_computing/SUBMISSION_CHECKLIST.md` — 이 문서

## 제출 전 할 일 (사람 결정 / 포털 작업 — 이 작업에서는 하지 않음)

- [ ] Computer Networks 심사 결과(데스크 리젝트) 확인 전에는 투고하지 않는다.
- [ ] **사설 이메일 반송 조항** 대응을 정한다(기관 이메일 또는 편집부 문의).
- [ ] 일렬 `smallextended` LaTeX 템플릿으로 변환·PDF 컴파일 후 **25페이지 이내**인지 확인한다.
- [ ] Word에서 `manuscript_Computing.docx`를 한 번 열어 표 16개·그림 2개의 페이지 나눔을 확인한다(빌드 컨테이너에는 Word/LibreOffice 없음).
- [ ] 그림 파일명을 지침의 `Fig1`/`Fig2` 규칙에 맞춰 제출본을 준비한다(현재 `Figure_1.png`/`Figure_2.png`).
- [ ] 포털에서 출판 모델 **Subscription**(APC $0)을 선택하고, 포털 Summary 칸에 커버레터의 "Summary, novelty, and evaluation" 내용을 옮긴다.
- [ ] 포털의 Competing Interests·Funding·AI 사용 선언이 원고 선언부와 일치하는지 확인한다.
- [ ] (선택) 참고문헌 목록을 Springer basic 양식으로 변환할지 정한다. DOI는 모두 들어 있다.
- [ ] 알려진 그림 2 라벨 겹침("N=10"와 제목)은 해시 고정 산출물(`fig_fee_to_value.svg`)에서 그대로 온 것이므로 그림을 고치지 않았다.
