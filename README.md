# open_x402_pqc_bottleneck

**Quantum-Resistant Signatures in x402 Micropayments: Signature, Gas, and Latency Bottlenecks**
x402 초소액 결제의 PQC(양자내성) 서명·가스·지연 병목 실측 — 재현 가능한 0원 로컬 실험 저장소

[![status](https://img.shields.io/badge/status-M12--gas--robustness-blue)](#-현재-상태)
[![cost](https://img.shields.io/badge/experiment%20cost-0%20KRW-brightgreen)](#-0원-로컬-테스트베드)
[![report](https://img.shields.io/badge/report-leeyonsei78%2Fopen__x402__insurance__guard-informational)](https://github.com/leeyonsei78/open_x402_insurance_guard)

> **한 줄 요지** — x402 초소액 결제의 승인 서명을 ECDSA(65 B)에서 PQC(`ML-DSA`/Falcon, 0.7–3.3 KB)로 바꾸면
> ① HTTP 결제 헤더가 설정된 인프라 한계에 부딪히고, ② 구체적인 실험용 Solidity 포트에서는 온체인 검증 가스가
> `ecrecover` 기준보다 수백 배 커질 수 있다. 본 연구는 이 **서명·전송·검증·경제성 4개 병목**을
> 로컬 테스트베드에서 실측하고, **오프체인 PQC 검증 + 온체인 배치 커밋**이 어느 결제 금액과 배치 크기에서
> 경제성을 회복하는지를 손익분기로 계산한다.

---

## 1. 연구 개요 (Overview)

| 항목 | 내용 |
| --- | --- |
| 주제 | x402 초소액 결제·EVM 보험 정산에서의 양자내성 서명 크기·가스·지연 병목과 경량 완화 구조 |
| 문제 | 서명이 커지면 전송 헤더·calldata가 커지고, EVM에 PQC 검증 프리컴파일이 없다. 구체적인 Solidity 포트에서는 온체인 검증 비용이 커질 수 있으며, 초소액 결제에서 이 비용은 결제 금액을 초과할 수 있다. |
| 방법 | `liboqs`/`pqcrypto`(+C 컴파일러 부재 시 순수 파이썬 대체 구현) 마이크로벤치 + Python x402 HTTP 402 왕복 + Foundry(Anvil/Forge) 가스 실측 + 해석적 비용 모델 |
| 지표 | 키생성·서명·검증 지연(µs, p50/p95), 서명·공개키·헤더·calldata 바이트, 검증·정산 gas, 건당 비용(USD), 수수료 대비 비율(SVR), 손익분기 결제 금액 |
| 비용 | 외부 API·클라우드·실자금 **0원** (로컬 EVM + 표준 참조 구현 및 명시한 experimental Solidity 포트) |
| 선행편 | `leeyonsei78/open_x402_insurance_guard` (commit `549f927`) — 보험 업무 상태 기반 x402 결제 보안 |
| 목표 | SCIE/Scopus급 제1저자 논문 1편 (박사학위 통합 프레임워크 3편) |

전체 연구 설계는 **[`PLAN.md`](PLAN.md)**, AI 코딩 에이전트(OpenCode 등) 작업 규칙은 **[`AGENTS.md`](AGENTS.md)** 를 참고합니다.
AI 에이전트는 `AGENTS.md` → `PLAN.md` → 이 문서 순으로 읽습니다.

### 1.1 이 저장소가 답하려는 질문

1. **(R1) 크기** — 서명 체계별로 x402 결제 왕복의 헤더·calldata·저장 바이트가 실제로 몇 바이트가 되며, 어느 지점에서 기본 인프라 한계(헤더 8 KB 등)를 넘는가?
2. **(R2) 지연** — 각 구현 백엔드 안에서 `ML-DSA-44`/`ML-DSA-65`/`Falcon-512`/하이브리드의 키생성·서명·검증 지연은 어떻게 관측되는가? 백엔드가 다른 행은 알고리즘 우열로 비교하지 않는다.
3. **(R3) 가스** — 구체적인 vendored Solidity 포트에서 PQC 서명을 **직접 검증**할 때의 gas는 얼마이며, `ecrecover` 대비 몇 배인가?
4. **(R4) 경제성** — $0.01/$0.10/$1/$10 결제에서 건당 정산 비용은 결제 금액의 몇 %이며, 오프체인 검증 + 배치 커밋(N=1/10/50/100)이 손익분기를 어디까지 내리는가?
5. **(R5) 설계 함의** — x402의 EVM 정산(`EIP-3009` → `ecrecover`)이 **ECDSA 전용**이라는 제약 때문에 PQC 승인은 어떤 아키텍처(커스텀 토큰 / EIP-1271 스마트 계정 / 커밋먼트 위탁)를 요구하는가?

> R1–R5는 모두 **측정 또는 명시적 가정**으로만 답합니다. 측정 전 수치는 문서에 쓰지 않고 `TODO(measure)`로 둡니다.

## 2. 비교 축 (Comparison axes)

네 축을 교차 조합해 실험군을 만듭니다. 축을 섞으면(예: 서명 체계와 배치 크기를 동시에 바꿈) 원인 귀속이 불가능하므로, **한 번에 한 축만** 움직입니다.

| 축 | 수준(levels) | 무엇을 재는가 | 실험 위치 |
| --- | --- | --- | --- |
| **S** 서명 체계 | `ECDSA-secp256k1` / `ML-DSA-44` / `ML-DSA-65` / `Falcon-512` / `Hybrid(ECDSA + ML-DSA-65)` | keygen·sign·verify 지연(µs), 서명·공개키 바이트 | M1 `benchmarks/` |
| **T** 전송 경로 | x402 `X-PAYMENT` 헤더(base64 JSON) / 본문(`POST` body) / URI 참조(해시만 헤더) | 인코딩 후 실제 바이트, 헤더 한계 초과율, 왕복 성공률 | M2 `simulator/` |
| **V** 검증 전략 | `V0` ECDSA `ecrecover` / `V1` proxy workload / `V1-direct` 구체적 KAT verifier / `V2` 오프체인 PQC + 온체인 Merkle 커밋 / `V3` `V2` + 배치 N | calldata 바이트, 검증 gas, 정산 전체 gas | M2 `contracts/` |
| **E** 경제성 | 결제 금액 $0.01 / $0.10 / $1.00 / $10.00 × 배치 N=1/10/50/100 | 건당 비용(USD), SVR, 손익분기 금액 | M3 `simulator/` |

**기준선(baseline)** 은 언제나 `S=ECDSA`, `T=헤더`, `V=V0`, `N=1` 입니다. 모든 개선 수치는 이 기준선 대비 배수로 보고합니다.

## 3. 디렉터리 구조 (Layout)

```
open_x402_pqc_bottleneck/
├── README.md                    # 이 문서: 개요 · 비교 축 · 실행법
├── PLAN.md                      # 연구 설계서 (RQ, 비용 모델, 아키텍처, 실험 프로토콜, 마일스톤)
├── AGENTS.md                    # AI 코딩 에이전트(OpenCode) 작업 규칙 — 최우선 규칙
├── CLAUDE.md                    # Claude 계열 도구용 진입점 (→ AGENTS.md)
├── requirements.txt             # Python 의존성 (M1에서 PQC 백엔드 핀 추가)
├── contracts/                   # Foundry 프로젝트: MockUSDC(EIP-3009), InsuranceSettlement, PQC 검증·커밋먼트
├── benchmarks/                  # PQC 마이크로벤치: keygen/sign/verify 지연 · 바이트 계측
├── simulator/                   # x402 402 왕복, 검증 전략 V0–V3, 비용 모델, 실험 러너
├── tests/                       # pytest: 결정론·경계값·교차검증 회귀
├── NEXT_SESSION.md              # 다음 세션의 M13–M16 이어서 작업할 순서
└── paper/
    ├── ai_review_provenance.md  # Claude/Codex 사전 리뷰 provenance
    └── artifacts/               # 논문 표·그림의 원천 (CSV/JSON/SVG) — 스크립트 산출물만 커밋
```

| 경로 | 역할 | 채울 시점 |
| --- | --- | --- |
| `contracts/` | `MockUSDC.sol`, `InsuranceSettlement.sol`(선행편 이식) + `PQCVerifier*.sol`, `BatchCommitment.sol` | M0(이식) → M2(PQC) |
| `benchmarks/` | `pqc_bench.py`(체계별 마이크로벤치), `size_table.py`(헤더·calldata 바이트 계산) | M1 |
| `simulator/` | `agent.py`, `resource_server.py`, `facilitator.py`, `strategies.py`(V0–V3), `cost_model.py`, `runner.py` | M2–M3 |
| `tests/` | 시드 고정 회귀, 비용 모델 단위 테스트, 컨트랙트-시뮬레이터 교차검증 | M1 이후 계속 |
| `paper/artifacts/` | 표·그림 원천 데이터와 `run_manifest.json` | M1부터 누적 |

> **주의:** 뼈대 단계에서 `contracts/`, `benchmarks/`, `simulator/`, `tests/` 는 `.gitkeep`만 있습니다.
> 빈 디렉터리를 한 번에 만들 때 `mkdir {a,b,c}` 형태의 중괄호 확장은 PowerShell에서 동작하지 않으므로,
> 디렉터리는 **하나씩** 만들고 이미 있으면 오류가 나지 않게 합니다(`New-Item -ItemType Directory -Force`).

## 4. 0원 로컬 테스트베드 (Zero-cost testbed)

실자금·실계정·개인정보를 **일절 사용하지 않습니다.** 모든 결제는 로컬 Anvil 체인의 Mock USDC로만 이루어지고,
외부 RPC·유료 API·클라우드를 호출하지 않습니다.

| 구성요소 | 도구 | 대체하는 실제 대상 | 비용 |
| --- | --- | --- | --- |
| 결제 체인 | Foundry `anvil` (로컬 EVM) | Base/Ethereum 메인넷 | 0원 |
| 결제 토큰 | `MockUSDC` + EIP-3009 `transferWithAuthorization` (선행편 이식) | 실제 USDC | 0원 |
| PQC 서명 | `liboqs`/`pqcrypto` 바인딩, 실패 시 순수 파이썬 대체 구현 | HSM·지갑의 PQC 서명 | 0원 |
| 결제 프로토콜 | Python `http.server` 기반 HTTP 402 왕복 | x402 facilitator 네트워크 | 0원 |
| 보험 정산 | `InsuranceSettlement.sol`(선행편 이식) + 합성 원장 | 보험사 코어 시스템 | 0원 |
| 가스 가격·환율 | 실행 시점 파라미터로 **입력·기록**(하드코딩 금지) | 메인넷 gas price·ETH/USD | 0원 |

**전제 설치:** Python 3.11+ (집 PC는 3.13.3), [Foundry](https://book.getfoundry.sh/getting-started/installation) (`forge`, `anvil`, `cast`), Windows 11에서는 `C` 확장 모듈 빌드를 위해 CMake + MSVC Build Tools가 필요할 수 있으며 **없어도 순수 파이썬 경로로 전체 실험이 돌아가야 합니다.**

## 5. OpenCode 빠른 시작 (Quickstart)

집 PC(Windows 11, PowerShell)에서:

```powershell
# 1) 저장소 (사용자가 GitHub에서 빈 저장소를 만든 뒤)
cd C:\work
git clone https://github.com/leeyonsei78/open_x402_pqc_bottleneck.git
cd open_x402_pqc_bottleneck

# 2) 파이썬 환경
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
pip install -r requirements.txt

# 3) Foundry 확인 (M12 기준)
forge --version
Set-Location contracts
forge build
forge test
Set-Location ..

# 4) 에이전트 세션
opencode
```

OpenCode 세션 안에서:

1. `/models` — 사용할 모델 선택
2. `/init` — 저장소를 스캔해 `AGENTS.md`를 갱신·확장 (이미 존재하면 병합, 규칙 삭제 금지)
3. 첫 지시 예시:

```text
AGENTS.md와 PLAN.md를 먼저 읽어라.
M0 범위만 진행한다: open_x402_insurance_guard(commit 549f927)의
contracts/src/MockUSDC.sol · InsuranceSettlement.sol · contracts/test/ 를 이 저장소 contracts/ 로 이식하고,
Windows 11 + Foundry에서 forge build / forge test 를 통과시켜라.
수치는 실제 실행 결과만 기록하고, 실행하지 않은 것은 '미실행'으로 남겨라.
```

> `AGENTS.md`를 읽지 않는 도구라면 세션 첫 메시지에 `AGENTS.md와 PLAN.md를 읽고 시작하라`를 붙이세요.

## 6. 실험군 요약 (Arms)

| Arm | 서명 | 전송 | 검증 | 확인하려는 것 |
| --- | --- | --- | --- | --- |
| **V0** | ECDSA | 헤더 | 온체인 `ecrecover` | 기준선 (선행편과 동일 경로) |
| **V1** | ML-DSA-44 / -65 / Falcon-512 / Hybrid | 헤더 → 본문 | hash-loop `proxy_workload` | 병목 경계 (R1–R3) |
| **V1-direct** | ML-DSA-44 / ML-DSA-65 / Falcon-512 | 별도 KAT 입력 | 구체적 vendored Solidity 직접 verifier | 구현별 직접 검증 gas |
| **V2** | 동일 | 해시만 헤더 | 오프체인 PQC 검증 + 온체인 Merkle leaf | 완화 1단계 |
| **V3** | 동일 | 해시만 헤더 | 오프체인 PQC 검증 + 배치 root (N=10/50/100) | 완화 2단계 (R4) |
| **V4** | (반사실) | — | 프리컴파일 가정 비용 c | "프리컴파일이 있다면" 민감도 분석 — **측정이 아닌 가정**으로만 보고 |

각 Arm은 동일 시나리오·동일 시드·동일 하드웨어에서 실행하고 `--variant` 플래그로만 전환합니다.
`V4`는 실측이 아니므로 표·그림에서 **반드시 가정(assumption)으로 표기**합니다.

## 7. 현재 상태 (Status)

- [x] **M0-a** 저장소 뼈대 — `README`, `PLAN`, `AGENTS`, `CLAUDE`, `.gitignore`, 5개 디렉터리
- [x] **M0** 환경·테스트베드 이식 — 선행편 컨트랙트 이식, Windows 11 + Foundry `forge test` 통과
- [x] **M1** PQC 마이크로벤치 — `dilithium-py` 순수 Python 기본 경로, Falcon 선택적 사전 빌드 wheel, 지연·바이트 표
- [x] **M2** x402 402 왕복 + 가스 실측 — V0/V1 proxy/V1-direct/V2/V3, Foundry 기반 gas
- [x] **M3** 경제성·지연 민감도 — 금액 4수준 × 배치 4수준, Wilson CI, `paper/artifacts/` 산출
- [x] **M4** 원고 — `paper/draft_en.md`, `paper/summary_ko.md`
- [x] **M5** 심사 방어 보강 — direct KAT 다중 vector, Nginx 400/431 구분, provenance·선행연구 artifact
- [x] **M6** 문헌·artifact 정합성 보강 — 40개 검증 문헌, related-work matrix, 자동 audit 회귀 검사
- [x] **M7** 통계·상태 evidence gate — 표본 수, Wilson 구간, HTTP status 보존, gas scenario, V4 assumption 자동 검사
- [x] **M8** 주장-원자료·투고 package gate — 핵심 수치 대조, `CITATION.cff`, 데이터·윤리 범위 선언
- [x] **M9** clean-run provenance — 측정 artifact SHA-256과 `dirty=false` 실행 manifest 연결
- [x] **M10** 심사 위험 반복실험 — 독립 seed 3회, 동일 native C 2회, Nginx 경계 3회 자동 대조
- [x] **M11** ML-DSA-65 직접 verifier 교차검증 — 독립 VeriPQ 포트, 다중 KAT·변조 음성 테스트, direct-gas provenance
- [x] **M12** ML-DSA-65 gas robustness — 유효 KAT 0·4·6 벡터별 동일 경계 측정, 평균·표준편차·p50·min/max artifact
- [ ] **M13–M16** 투고 전 보완 — Windows fresh-checkout gate, 전체 KAT 거부 검증, reference differential, transaction envelope gas

M0–M1 측정 결과 원본은 `paper/artifacts/`에 커밋하며, **실행하지 않은 수치는 어느 문서에도 기입하지 않습니다.**

문헌·핵심 evidence 정합성 점검은 다음 명령으로 재현할 수 있습니다.

AI-assisted pre-submission review metadata는
[`paper/ai_review_provenance.md`](paper/ai_review_provenance.md)에 기록했습니다.

```powershell
python -m benchmarks.pqc_gas_robustness
python -m paper.scripts.reviewer_risk_analysis
python -m paper.scripts.build_artifact_provenance
python -m paper.scripts.audit_artifacts
```

## 8. English summary

This repository hosts a reproducible, zero-cost testbed that quantifies the cost of migrating x402
micropayment authorization from ECDSA to post-quantum signatures. Replacing a 65-byte secp256k1
signature with `ML-DSA` (2,420 B for ML-DSA-44, 3,309 B for ML-DSA-65) or Falcon-512 (observed p50 655 B, variable length) inflates
the base64-encoded `X-PAYMENT` header toward common 8 KB header limits. In the three
measured experimental Solidity ports, direct verification is orders of magnitude
more expensive than the measured ECDSA baseline; this is not a universal PQC
verifier claim. We measure, on a local Anvil chain
with a ported `MockUSDC` + `InsuranceSettlement` testbed, (i) keygen/sign/verify latency and byte sizes
per scheme, (ii) HTTP header and calldata footprint of the x402 round trip, (iii) gas for raw on-chain
verification versus hybrid off-chain verification with an on-chain Merkle/batch commitment, and (iv) the
economic break-even payment value across $0.01–$10 and batch sizes N = 1, 10, 50, 100. No production
key, real funds, or personal data is used; every number in the paper comes from a committed script run
recorded in `paper/artifacts/run_manifest.json`.

## 9. 인용·라이선스 (Citation & License)

- 라이선스: 미정 (논문 투고 전까지 비공개 저장소로 운영, 공개 전 확정)
- 인용 메타데이터는 [`CITATION.cff`](CITATION.cff)에 기록했다. ORCID·funding·
  competing interests는 투고 시스템에서 저자가 최종 확인한다.

## 10. 주의 (Safety)

- 실제 보험사 시스템, 실계정, 고객 개인정보, 실자금을 **사용하지 않습니다.** 모든 데이터는 합성(synthetic)입니다.
- PQC 구현은 **NIST 표준 규격(FIPS 204 등)의 참조 구현**만 사용하며, 자체 암호 설계를 하지 않습니다.
- 본 저장소의 실험은 자체 로컬 테스트베드 한정이며, 제3자 시스템·메인넷을 향한 사용을 금합니다.
