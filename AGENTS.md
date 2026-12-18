# AGENTS.md — AI 코딩 에이전트 작업 규칙

이 파일은 **OpenCode·Claude Code·Codex CLI 등 이 저장소에서 작업하는 모든 AI 에이전트**가 가장 먼저 읽는 문서입니다.
사람이 읽는 개요는 `README.md`, 연구 설계는 `PLAN.md`에 있으며, **충돌 시 `PLAN.md` > `AGENTS.md` > `README.md`** 순으로 우선합니다.

---

## 0. 프로젝트 한 문장

> **x402 초소액 결제의 승인 서명을 ECDSA에서 PQC로 바꾸면, 무엇이 얼마나 비싸지는가.**
> 우리는 서명 크기·전송 헤더·온체인 검증 가스·경제성 손익분기를 로컬 테스트베드에서 **실측**하고,
> 오프체인 검증 + 온체인 배치 커밋이 어느 지점에서 경제성을 회복하는지 계산한다.

- 논문 주제: *Quantum-Resistant Signatures in x402 Micropayments: Signature, Gas, and Latency Bottlenecks*
- 저자: Jongjae Lee (Independent Researcher, Seoul, Republic of Korea) · 저장소: `leeyonsei78/open_x402_pqc_bottleneck` (private)
- 선행편: `leeyonsei78/open_x402_insurance_guard` (commit `549f927`) — 컨트랙트·시뮬레이터 형태를 그대로 이어받는다
- 시리즈 위치: ① 순환담보 → ② 보험 업무 상태 기반 x402 → ③ **본 논문(PQC 병목)**

## 1. 최우선 4원칙 (Non-negotiable)

아래 4개는 **어떤 작업에서도 예외 없이** 지킨다. 위반한 커밋은 되돌린다.

### 1.1 Windows 11 + Foundry 호환성은 항상 검증한다

사용자의 작업 환경은 **Windows 11 + PowerShell + Foundry(`forge`/`anvil`/`cast`) + Python 3.13.3** 이다. Linux/macOS에서만 통과하는 코드는 **미완성**으로 취급한다.

- 코드를 추가할 때마다 **Windows에서 실행 가능한지** 먼저 판단한다(경로 구분자, `os.path`, 대소문자 구분 없음, `resource`/`fcntl`/`pwd` 등 POSIX 전용 모듈 금지).
- 셸 명령을 제안할 때는 **PowerShell 문법**으로 쓴다: `export X=1` ✗ → `$env:X="1"` ✓, `cmd1 && cmd2` ✗ → 별도 줄 또는 `;` ✓.
- 임시 경로는 `tempfile`/`%TEMP%`만 사용한다(`/tmp` 하드코딩 금지).
- **매 커밋 전**(§1.4) Windows에서 다음을 실제로 실행하고 결과를 남긴다.

```powershell
forge --version
cd contracts; forge build; forge test -vv; cd ..
python -m pytest -q
```

- `forge test`가 Windows에서 실패하면 **OS 의존 코드**를 의심하고, 실패 원문을 `paper/artifacts/env_notes.md`에 남긴다.
- C 확장(`liboqs`/`pqcrypto`)이 빌드되지 않는 환경을 **정상 상태로 간주**한다. 순수 파이썬 경로가 항상 동작해야 한다(§3.2).
- 줄바꿈: 스크립트·CSV는 **LF 기준**으로 생성한다(`open(..., newline="\n")`). `core.autocrlf=true` 환경에서 표가 깨지면 원인을 기록한다.

### 1.2 논문·문서의 수치는 `paper/artifacts/`에서만 가져온다

- `paper/draft_en.md`, `paper/summary_ko.md`, `README.md`, `PLAN.md`에 숫자를 쓸 때는 **반드시** `paper/artifacts/`의 산출물(CSV/JSON)에서 복사하고, 표 옆에 생성 스크립트 경로를 적는다.
- 예: `paper/artifacts/gas_table.csv` ← `python -m benchmarks.gas_table` (커밋 `abc1234`). **출처 없는 숫자는 쓰지 않는다.**
- 산출물에 없는 조합을 서술해야 하면 `TODO(measure)` 또는 `미실행`으로 쓴다.
- 측정값을 **반올림·요약하는 것**은 허용하되, 원본 자릿수와 반올림 규칙을 표 캡션에 적는다.
- **손으로 채운 표 금지.** 원고의 표는 스크립트가 만든 CSV를 옮겨 적은 것이어야 한다.

### 1.3 인용과 가스 수치를 절대 만들지 않는다

- **논문·DOI·arXiv 번호·저자·연도를 추측해서 쓰지 않는다.** 서지가 불확실하면 `TO-VERIFY`로 남기고 `PLAN.md` 부록 A의 해당 ID를 함께 적는다.
- **측정하지 않은 gas 수치를 쓰지 않는다.** "ML-DSA 검증은 약 5,000만 gas"처럼 기억이나 추정으로 값을 쓰는 것을 금지한다. 필요하면 `TODO(measure)` 또는 `가설: 10⁷ gas 이상 (H2 판정 기준, 측정 전)` 처럼 **가설임을 명시**한다.
- 규격 문헌값(FIPS 204의 서명 바이트 등)은 **출처를 함께 적을 때만** 쓸 수 있다: `(FIPS 204 Table 2, 규격값 — 본 저장소 측정 아님)`.
- `PLAN.md` §3.5의 예시 계산은 **가정 파라미터 예시**다. 이 값을 실측값으로 승격하지 않는다.
- V4(프리컴파일) 시나리오는 **가정(assumption)** 이며 실측으로 표기하지 않는다.

### 1.4 커밋 전 `pytest`와 `forge test`를 통과시킨다

- 커밋 직전 **둘 다** 실행한다: `python -m pytest -q` 그리고 `contracts/`에서 `forge build && forge test`.
- 하나라도 실패하면 커밋하지 않는다. 실패를 감추기 위해 테스트를 `skip`/삭제하는 것을 금지한다(불가피하면 `xfail` + 사유 주석 + 커밋 메시지에 명시).
- 테스트가 없는 새 모듈은 **최소 1개 테스트**를 함께 넣는다(특히 `cost_model.py`의 수식, 바이트 계산, Merkle 포함 증명).
- 커밋 메시지는 마일스톤 접두어를 쓴다:

```
M0: port MockUSDC and InsuranceSettlement from open_x402_insurance_guard
M1: add ML-DSA-65 signer and microbenchmark CSV
M2: measure on-chain verification gas for V1
```

## 2. 연구 논지 — 흔들지 말 것

1. **전제:** x402 EVM 정산(`EIP-3009`)은 `ecrecover` 기반이라 **PQC 서명을 직접 받을 수 없다**. 따라서 PQC 승인은 아키텍처 변경(D1 커스텀 토큰 / D2 EIP-1271 계정 / D3 커밋먼트 위탁 / D4 프리컴파일 가정)을 요구한다.
2. **병목 4종:** 전송(헤더·calldata 바이트) · 지연(서명·검증 µs) · 가스(온체인 검증) · 경제성(건당 비용 / 결제 금액).
3. **핵심 결과 형태:** "무엇이 먼저 무너지는가" + "완화하면 손익분기가 어디까지 내려가는가". 배수와 손익분기로 말한다.
4. **정직성:** PQC는 기밀성이 아니라 위조·부인 방지 문제이며 초소액·단기 승인에서는 위협이 제한적이다. 이 한계를 논문이 먼저 제시하고 스스로 답한다(`PLAN.md` §1.2).

## 3. 0원·재현 가능 로컬 환경

| 계층 | 도구 | 규칙 |
| --- | --- | --- |
| 체인 | Foundry `anvil` (로컬) | 메인넷·테스트넷 RPC·`--fork-url` 금지 |
| 토큰 | `MockUSDC` (EIP-3009, 선행편 이식) | 실제 USDC 주소·ABI 하드코딩 금지 |
| 프로토콜 | Python `http.server` 402 왕복 | 외부 facilitator·유료 API 호출 금지 |
| 서명 | `Signer` 인터페이스 뒤의 ECDSA / ML-DSA / Falcon / Hybrid | 라이브러리 직접 import는 구현 파일 1개로 제한 |
| 가스 가격·환율 | 실행 인자 | 하드코딩 금지, manifest에 기록 |
| 데이터 | 합성 원장·합성 결제 요청 | 실 고객·실 계약·개인정보·실자금 금지 |

### 3.1 계측 의무

모든 실행 경로에서 아래를 남긴다: `sig_bytes`, `pk_bytes`, `header_bytes`, `calldata_bytes`, `verify_us`, `verify_gas`, `g_settle`.

### 3.2 백엔드 2경로 규칙

같은 벤치마크가 **두 백엔드**에서 동일한 CSV 스키마로 나와야 한다.

| 백엔드 | 설명 | 규칙 |
| --- | --- | --- |
| `native` | `liboqs`/`pqcrypto` 등 C 구현 | 빠름. Windows 빌드 실패 시 건너뛴다 |
| `python` | 순수 파이썬 참조 구현 | **항상 동작해야 하는 1급 경로** |

- CSV에 `backend` 컬럼을 반드시 넣는다.
- **백엔드 간 지연 수치를 논문에서 비교하지 않는다**(구현 언어 차이지 알고리즘 차이가 아니다). 바이트 크기는 비교 가능.
- `native` 실행 실패는 오류가 아니라 **환경 기록 사항**이다.

### 3.3 실행 1회의 산출물

`paper/artifacts/run_manifest.json`에 **누적 기록**한다(덮어쓰지 말고 실행 단위로 append 또는 실행별 파일).

```json
{
  "run_id": "<UTC timestamp>-<variant>-<scheme>-n<N>-s<seed>",
  "git_commit": "<sha>",
  "dirty": false,
  "python": "3.13.x",
  "forge": "<version>",
  "anvil": "<version>",
  "backend": "native|python",
  "host": {"os": "Windows 11", "cpu": "...", "ram_gb": 0},
  "params": {"seed": 42, "n_batches": [1, 10, 50, 100], "p_gas_gwei": 0.0, "p_eth_usd": 0.0, "phi": 0.01},
  "started_at": "...", "finished_at": "..."
}
```

`dirty: true`인 실행 결과는 **논문에 쓰지 않는다**.

## 4. 실험 규율

1. **한 번에 한 축만 바꾼다.** 서명 체계(S)를 바꾸는 커밋에서 배치 크기(V)를 함께 바꾸지 않는다.
2. **결정론.** 시드는 CLI 인자, 기본 42. 같은 커밋·같은 인자로 재실행하면 표가 바이트 단위로 동일해야 한다.
3. **반복과 분포.** 지연은 `N≥1000`, 보고는 평균·표준편차·p50·p95. 비율은 **Wilson 95% CI**. 단일 실행 값 금지.
4. **워밍업.** 측정 전 각 조합 50회 워밍업. 워밍업 구간은 결과에서 제외하고 코드에 명시.
5. **교차검증.** V0(ECDSA) 정산 가스가 선행편 실측과 같은 자릿수인지 확인한다. 다르면 **계측 코드를 먼저 의심**한다.
6. **실패도 기록.** 가설이 기각되면 `paper/artifacts/hypotheses.json`과 원고 부록에 남긴다. 삭제 금지.
7. **하드웨어 명시.** 측정 환경이 바뀌면 manifest에 새 호스트로 기록하고, 서로 다른 호스트의 지연을 한 표에 섞지 않는다.
8. **외삽 표시.** 측정하지 않은 배치 크기·금액을 모델로 계산하면 표에 `extrapolated` 컬럼을 둔다.

## 5. 코드 규칙

- Python 3.11+ 호환(집 PC 3.13), 타입 힌트 필수(공개 함수), `ruff` + `black` 포맷.
- Solidity 0.8.24+, `forge fmt`, 소스는 `contracts/src/`, 테스트는 `contracts/test/`.
- 파일 배치: 벤치마크는 `benchmarks/`, 프로토콜·전략·비용 모델·러너는 `simulator/`, 테스트는 `tests/`.
- CLI는 `argparse`로 `--variant --scheme --n --seed --p-gas --p-eth --out`을 노출한다.
- 로그는 `run_id`로 디렉터리를 만들고 `summary.json` + 원시 배열을 남긴다.
- 비밀키·니모닉·RPC 키 커밋 금지(Anvil 기본 키만). `.env` 커밋 금지.
- 문서는 한국어 우선, 코드 식별자·주석은 영어 허용. 논문 원고는 영어(`paper/draft_en.md`)·한국어 요약(`paper/summary_ko.md`) 분리.

## 6. 금지 사항 (Do not)

- 실제 보험사·금융기관 시스템, 실계정, 고객 개인정보, 실자금 사용
- 메인넷/테스트넷 배포, 유료 API·클라우드 GPU·외부 RPC 사용
- 자체 암호 구현 작성(표준 참조 구현·검증된 바인딩만). "최적화"를 이유로 검증 로직을 바꾸지 않는다
- 근거 없는 인용·DOI·arXiv 번호 창작
- 측정하지 않은 gas·지연·비용 수치를 문서·커밋 메시지에 기입
- 테스트를 통과시키려고 검증 로직·단정 조건을 약화
- 한 커밋에서 마일스톤 두 개를 섞기
- `mkdir {a,b,c}` 형태의 중괄호 확장(PowerShell에서 동작하지 않음 — 디렉터리는 하나씩)

## 7. 작업 시작 체크리스트

- [ ] `README.md` → `PLAN.md` → 이 파일 순으로 읽었다
- [ ] 지금 진행할 마일스톤(M0–M4)과 그 **완료 기준**을 확인했다
- [ ] 손댈 파일이 어느 축(S/T/V/E)에 속하는지 안다
- [ ] Windows 11 + Foundry에서 실행되는지 확인할 방법을 정했다
- [ ] 결과를 어디에(`paper/artifacts/`, `run_manifest.json`) 남길지 안다
- [ ] 수치를 새로 쓴다면 그 값의 출처(스크립트·CSV 경로·커밋)를 함께 적었다
- [ ] 커밋 전 `pytest`와 `forge test`를 **둘 다** 돌렸다

## 8. 참고

- x402 스펙: HTTP 402 + v1 `X-PAYMENT` 헤더 + facilitator `verify`/`settle` + EIP-3009 `transferWithAuthorization`; v2 헤더 명칭은 `paper/references_verified.md` [31]에 기록
- EIP-3009 / EIP-712 / EIP-1271 / EIP-7623
- NIST FIPS 204: `ML-DSA` (Dilithium 계열), Falcon 계열(FN-DSA) 규격
- 선행편 저장소: `open_x402_insurance_guard` — `contracts/src/MockUSDC.sol`, `contracts/src/InsuranceSettlement.sol`, `simulator/`, `paper/scripts/`
- 검증 문헌 목록: `paper/references_verified.md`; 남은 실험·호환성 `TO-VERIFY`: `PLAN.md` 부록 A
