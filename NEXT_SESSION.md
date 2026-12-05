# 다음 세션 이어서 하기

## 현재 상태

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
