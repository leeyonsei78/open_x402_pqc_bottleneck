# 다음 세션 이어서 하기

## 2026-12-18 업데이트 — `paper/comnet-submission`

- 대상 저널: Elsevier *Computer Networks* (Subscription, APC $0). 공식 Guide for Authors(2026-12-18 확인): **single anonymized review**, abstract ≤250 words, keywords 1–7, Highlights 3–5 bullets ≤85 chars, Word single-column, 표에 세로선·음영 금지.
- 브랜치 `paper/comnet-submission` (2026-12-18 생성; `main` `0f69cfd`는 그대로 둠).
- Claude/Codex 리뷰 blocking 지적 해소:
  - F-R1: `.gitattributes`의 `*.csv/*.json/*.svg eol=lf` 고정. `core.autocrlf=true` fresh clone에서 `audit_artifacts` PASS로 확인.
  - F-T1: `test_all_expected_vectors`가 15개 벡터를 `expected`와 대조(3 accept / 12 reject). `forge test` 18 passed. provenance JSON에 `curated_kat_vectors=15`, `curated_kat_valid=3`, `curated_kat_negative=12` 기록.
  - F-MS1/F-M1: 초록·5.3.1절 문구를 실제 실행 범위와 lower-bound(inlined internal call, tx base/calldata/call overhead 제외)로 정정.
  - F-P1: falcon-512 `source_repository`를 `ZKNoxHQ/ETHFALCON`으로 정정(GitHub API로 pin 존재 확인).
  - F-Q6/P-01: 업스트림 pin과의 파일별 diff 기록 → `.sol` 38개 중 36개 pragma 한 줄 변경, 2개 동일, 기타 차이 0.
  - F-M3: 31,050,059 gas가 EIP-7825 트랜잭션당 상한 16,777,216 gas를 넘음을 5.3.1.1에 추가(리뷰의 "~30M block limit"은 구식; 현재 메인넷 블록 한도는 60M).
  - F-S1: rejection-sampling으로 인한 입력 의존 gas를 Limitations 10에 추가.
- 남은 것: F-T2 일부(3-arg API, `verifyInternal`/`verifyCore`, ctx 255 accept, trailing bytes, non-canonical encoding), 네이티브 Windows fresh-checkout에서의 forge 재실행, 저장소 공개 여부/DOI, (선택) 100-word vitae+사진.
- 제출 패키지: `paper/comnet/manuscript_comnet.docx`, `highlights.docx`, `cover_letter_comnet.docx` (사본: `documents/comnet-upload-20261218/`).

---

## (2026-12-05 기록) 현재 상태

- 저장소: `C:\work\open_x402_pqc_bottleneck`
- 현재 HEAD: `42b810a085558fa0166bc2d49de11c99f9cad1b1`
- M0–M12 측정·문서화 완료
- Claude/Codex AI 사전 리뷰 provenance:
  `paper/ai_review_provenance.md`
- 아직 제출 전 blocker가 있음:
  1. Windows fresh checkout에서 CRLF 때문에 artifact audit 실패
  2. ML-DSA-65 JSON의 12개 `expected=false` KAT 미실행
  3. gas가 inner verifier lower-bound임을 더 명확히 해야 함

## 다음 작업 순서

### M13 — Windows fresh-checkout 재현성 복구

- `.gitattributes`로 CSV/JSON/SVG 및 관련 텍스트의 LF를 고정한다.
- `core.autocrlf=true`인 새 Windows clone/worktree에서 실행한다.
- 다음 네 gate가 모두 통과해야 한다.

```powershell
forge build
forge test -vv
python -m pytest -q
python -m paper.scripts.audit_artifacts
```

- artifact SHA-256, `run_manifest.json`, clean provenance를 갱신한다.

### M14 — 전체 KAT·경계 거부 검증

- `contracts/test/vectors/ml_dsa_65_verify.json` 15개를 모두 순회한다.
- 각 벡터의 `expected`와 Solidity 결과를 비교한다.
- hint/z/commitment negative 경로를 명시적으로 통과시킨다.
- wrong-length, context 255/256, trailing/truncated bytes, 3-arg API를 추가한다.
- 기존 3개 단순 mutation test와 curated negative KAT 수를 provenance에서 구분한다.

### M15 — 외부 reference differential 검증

- 고정된 외부 ML-DSA-65 reference 구현을 사용한다.
- 동일한 public key/message/context/signature를 Solidity와 reference에 입력한다.
- 15개 KAT 결과 일치 여부를 JSON artifact로 저장한다.
- 자체 암호 구현은 작성하지 않는다.

### M16 — transaction envelope gas 분리

- 현재 `gasleft_delta_inside_verify_call` 측정은 유지한다.
- calldata, wrapper overhead, full transaction gas를 별도 측정한다.
- direct verifier, wrapper transaction, V1 `proxy_workload`를 혼합하지 않는다.

## 원칙

- 새 측정값은 반드시 `paper/artifacts/`의 스크립트 산출물에서만 원고로 옮긴다.
- clean-run `dirty=false`와 Windows fresh-checkout audit 없이는 제출용 수치를 추가하지 않는다.
- AI 리뷰는 정적·재현성 사전 검토이며 인간 암호감사나 formal verification으로 표현하지 않는다.
