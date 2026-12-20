# alt/computing — Computing(Springer) 대안 원고 변경 기록 (2026-12-20)

- **브랜치:** `alt/computing` (기준: `polish/academic-tone` @ `d8d47ef`)
- **기준 원고:** `paper/draft_en.md` (Computer Networks 투고본의 격식체 교정본)
- **산출 원고:** `paper/alt_computing/manuscript_Computing.md` → `manuscript_Computing.docx`
- **커버레터:** `paper/alt_computing/COVER_LETTER_Computing.md` → `COVER_LETTER_Computing.docx`
- **변경 원칙:** 측정 수치·실험 결과·표 내용은 한 글자도 바꾸지 않는다. `paper/draft_en.md`와 `paper/comnet/*`, `main`, 기존 제출본은 건드리지 않는다.

## 바뀐 것 (draft_en.md 대비)

| # | 위치 | 변경 | 이유 |
|---|---|---|---|
| 1 | 머리말 | 내부 `**Status:**` 문단 제거. 저자 블록은 그대로(단독 저자 `Jongjae Lee`, `Independent Researcher, Seoul, Republic of Korea`, `privat@naver.com`, ORCID `0009-0001-2693-1482`) | 투고 원고에 내부 메타데이터를 넣지 않음. 연세대·라이나 표기 없음 |
| 2 | Abstract | 첫 문장을 "reproducible systems measurement of the bottlenecks ..."로 조정(242단어, 150–250 이내) | Computing의 일반 컴퓨팅(시스템·서비스) 독자에게 병목 실측 연구임을 먼저 제시 |
| 3 | Keywords | 7개 → 6개(`x402, post-quantum cryptography, ML-DSA, Falcon, performance measurement, EVM gas`) | Computing 지침: 키워드 4–6개 |
| 4 | §1 Introduction | 서론 둘째 문단 신설: x402 결제를 요청–응답 프로토콜의 계층 사슬(직렬화→HTTP 헤더/본문→서비스 백엔드→원장 정산)로 보고 각 계층의 자원 제약을 측정한다는 시스템 관점. "four bottlenecks" → "four system-level bottlenecks" | 서비스 컴퓨팅·인터넷 컴퓨팅·시스템 아키텍처 관점 프레이밍 |
| 5 | §1 기여 | 4개 기여 제목·서술 재프레이밍: **Protocol transport characterization / Resource accounting at architecture boundaries / Service cost and feasibility model / Measurement validity audit**, 뒤에 종합 문단 추가 | 블록체인·가스 단일 주제가 아니라 전송·지연·정산·비용을 잇는 시스템 계측 기여를 부각 |
| 6 | 표 1–16 | 각 표 위에 `**Table N** 캡션` 추가, 본문에서 `Table N`으로 인용(표 본문 16개 블록은 기준 원고와 바이트 단위 동일) | Computing 지침: 표는 아라비아 숫자로 번호를 매기고 캡션을 제공·본문 인용 |
| 7 | 그림 1–2와 캡션 | `Figure N.` → Springer 양식 `**Fig. N**`(번호 뒤 마침표 없음), 본문 참조도 `Fig. N`, 그림 경로 `comnet/Figure_N.png` → `Figure_N.png` | Computing 지침: 캡션은 굵은 `Fig. N`으로 시작, 번호 뒤 구두점 없음 |
| 8 | §4.3.3 제목 | `Reviewer-risk repetition experiments` → `Repetition and robustness experiments`, 첫 문장 "Three additional robustness checks were run." | 투고용 원고에 어울리는 중립 제목. 산출물 파일명(`reviewer_risk_summary.json` 등)은 그대로 |
| 9 | §4.1 말미 | AI 지원 코딩·영문 교정 도구 사용 사실을 Methods 절에 한 문단 추가 | Computing 지침: LLM 사용은 Methods 절에 기재 |
| 10 | §7.4 신설 | `Implications for service architecture` — 투고 전환 시 서비스 아키텍처 설계 함의 | 시스템·서비스 아키텍처 독자에게 결과의 설계 함의 제시 |
| 11 | §9.1, Data availability | 저장소 브랜치 참조 `paper/comnet-submission` → `alt/computing` (2곳) | 이 원고의 공개 산출물 브랜치 |
| 12 | §10 Conclusion | 시스템 계측 관점의 마무리 문단 추가 | 결론 프레이밍 |
| 13 | 선언부 | ComNet식 5개 절 → Springer `## Statements and Declarations` 아래 `### Competing interests / Funding / Author contributions / Data availability / Ethics declaration / Use of AI-assisted technologies` | Computing 지침: "Statements and Declarations" 절과 Competing Interests 필수 |
| 14 | 커버레터 | 새로 작성: "Why Computing is the right platform", "Summary, novelty, and evaluation"(평가 방법 포함), 주요 결과, `I request publication under the standard subscription model ($0 APC)`, 이전 저널·리젝트 언급 없음 | Computing 지침: 독창성·참신성과 평가 방법을 밝히는 요약 + 왜 Computing인지 밝히는 커버레터 |

## 바뀌지 않은 것

- `paper/draft_en.md`, `paper/comnet/*` (제출본과 동일), `main` 브랜치, 투고 포털 상태.
- 표 16개의 모든 셀 값. `verify_integrity.py`가 표 블록 16개가 `draft_en.md`와 완전히 같음을 확인한다.
- 실험 수치의 어휘: 대안 원고에 새로 등장하는 숫자 토큰은 새 소절 번호 `7.4` 하나뿐이다(기준 원고에 없는 숫자 없음).
- 40개 참고문헌 목록.

## 검증 결과 (2026-12-20, 이 컨테이너)

- `python paper/alt_computing/verify_integrity.py` → PASS
  - 표 블록 16/16 동일, 새 숫자 토큰 `{'7.4'}`뿐, 초록 242단어(150–250), 키워드 6개(4–6), Table 1–16·Fig. 1–2 캡션 존재, 금지 문자열(Computer Networks/Elsevier/comnet/Yonsei/연세대/LINA/라이나) 없음, 저자 토큰 및 구독 모델 문구 확인.
- `python paper/alt_computing/build_docx.py` → `manuscript_Computing.docx`(16표·2그림), `COVER_LETTER_Computing.docx` 생성.
- `python -m pytest -q` → 17 passed, 1 skipped, 1 failed. 실패 1건은 기존 `tests/test_environment.py::test_supported_python_runtime`(Windows에서만 통과하는 OS 검사, Linux 컨테이너에서 실패)이며 이번 추가 파일과 무관하다. skipped 1건은 `pqcrypto` 네이티브 휠 부재에 따른 기존 skip.
- `python -m pytest -q tests/test_artifact_audit.py` → 1 passed; `python -m paper.scripts.audit_artifacts` → PASS.
- 이 컨테이너에는 Word/LibreOffice가 없어 docx 페이지 수는 렌더링해 확인하지 못했다.
