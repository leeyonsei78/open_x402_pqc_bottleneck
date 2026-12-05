# CLAUDE.md

이 저장소의 **단일 진실 원천(single source of truth)** 은 [`AGENTS.md`](AGENTS.md)입니다.
Claude 계열 도구는 `AGENTS.md`를 먼저 읽고, 아래 요약은 빠른 참조용입니다(충돌 시 `AGENTS.md` 우선).

## 핵심 규칙 요약

1. **최우선 4원칙** — ① Windows 11 + Foundry 호환성 항상 검증 ② 문서 수치는 `paper/artifacts/`에서만 ③ 인용·가스 수치 창작 금지(미측정은 `TODO(measure)`) ④ 커밋 전 `pytest` + `forge test`.
2. **논지:** x402 EVM 정산은 `ecrecover` 기반이라 PQC 서명을 직접 받을 수 없다. 서명을 PQC로 바꾸면 전송·지연·가스·경제성 4개 병목이 생기고, 오프체인 검증 + 온체인 배치 커밋이 완화책이다.
3. **실험군:** `V0` ECDSA 기준선 / `V1` `proxy_workload` / `V1-direct` 구체적 KAT verifier / `V2` 오프체인 + leaf 커밋 / `V3` 배치(N=10·50·100) / `V4` 프리컴파일 **가정**(실측 아님). `--variant`, `--scheme`으로만 전환.
4. **0원 환경:** 로컬 `anvil` + `MockUSDC`(EIP-3009) + Python 402 왕복. 메인넷·유료 API·실자금·개인정보 금지.
5. **백엔드 2경로:** C 컴파일러 없는 Windows를 정상 상태로 간주 — 순수 파이썬 경로가 항상 동작해야 하고, 백엔드 간 **지연**은 비교하지 않는다(바이트는 비교 가능).
6. **결정론·분포:** 시드 고정, 지연 `N≥1000`(p50·p95), 비율은 Wilson 95% CI, 워밍업 50회, `dirty` 실행은 논문에 쓰지 않는다.
7. **실패도 기록:** 기각된 가설·폐기한 설계는 삭제하지 않고 `hypotheses.json`·원고 부록에 남긴다.

## 문서 우선순위

`PLAN.md` (연구 설계) > `AGENTS.md` (작업 규칙) > `README.md` (개요)

## 빠른 명령 (Windows PowerShell)

```powershell
python -m pytest -q

cd contracts; forge build; forge test -vv; cd ..

anvil --port 8545 --chain-id 31337

python -m benchmarks.pqc_bench --scheme ml-dsa-65 --n 1000 --seed 42
python -m simulator.runner --variant V3 --scheme ml-dsa-65 --n-batch 100 --seed 42
```

## 마일스톤

| M | 내용 | 완료 기준 요약 |
| --- | --- | --- |
| M0 | 환경·테스트베드 이식 | `forge test`·`pytest` 통과, Anvil 정산 1건 |
| M1 | PQC 마이크로벤치 | 5체계 지연·바이트 CSV (native + python) |
| M2 | x402 왕복 + 가스 실측 | V0/V1/V2 왕복 완주, trace 기반 gas |
| M3 | 경제성·민감도 | 금액 4 × 배치 4 표, Wilson CI |
| M4 | 원고 | 모든 수치가 산출물과 1:1, H1–H5 판정 |
| M5 | 심사 방어 보강 | 다중 KAT, Nginx status provenance, V1-direct 범위 분리 |
| M6 | 문헌·artifact 정합성 | 40개 검증 문헌, related-work matrix, 자동 audit 회귀 검사 |
| M7 | 통계·상태 evidence gate | 표본 수, Wilson 구간, HTTP status 보존, gas scenario, V4 assumption 자동 검사 |
| M8 | 주장-원자료·투고 package gate | 핵심 수치 대조, CITATION.cff, 데이터·윤리 범위 선언 |
| M9 | clean-run provenance | 측정 artifact SHA-256과 `dirty=false` 실행 manifest 연결 |
| M10 | 심사 위험 반복실험 | Python 독립 seed 3회, native C 2회, Nginx 경계 반복과 자동 안정성 대조 |
