# PLAN.md — 연구·구현 계획서

**Quantum-Resistant Signatures in x402 Micropayments: Signature, Gas, and Latency Bottlenecks**
x402 초소액 결제의 양자내성 서명·가스·지연 병목

| 항목 | 값 |
| --- | --- |
| 저자 | Jongjae Lee (Independent Researcher, Seoul, Republic of Korea; ORCID 0009-0001-2693-1482) |
| 저장소 | `leeyonsei78/open_x402_pqc_bottleneck` (public; https://github.com/leeyonsei78/open_x402_pqc_bottleneck) |
| 버전 | v0.10 (post-M12 submission follow-up plan, 2026-12-05) |
| 상태 | **M0–M12 측정 완료** · M13–M16 투고 전 보완 대기 · Windows fresh-checkout evidence gate 미통과 |
| 선행편 | `leeyonsei78/open_x402_insurance_guard` (commit `549f927`) — 보험 업무 상태 기반 x402 결제 보안 |
| 시리즈 | ① 순환담보 → ② 보험 업무 상태 기반 x402 → ③ **x402·블록체인 PQC 서명·가스 병목(본 저장소)** |
| 작업 도구 | OpenCode (`GPT-5.6 Luna`) + 집 PC Windows 11 + Foundry + Python 3.13.3 |
| 실험 비용 | 0원 (로컬 Anvil + 표준 규격 참조 구현) |

---

## 1. 연구 질문과 기여

### 1.1 문제

x402는 HTTP `402 Payment Required`를 이용해 AI 에이전트가 API·데이터·서비스에 **기계 대 기계**로 결제하게 하는 개방형 결제 레일이다. EVM 정산에서는 facilitator가 `EIP-3009` `transferWithAuthorization`(EIP-712 서명)을 검증해 USDC를 옮기고, 결제 증명은 `X-PAYMENT` 헤더에 base64 인코딩된 JSON으로 실린다. 이 구조의 암묵적 전제는 **서명이 65바이트이고 검증이 `ecrecover`(3,000 gas) 한 번으로 끝난다**는 것이다.

양자내성(PQC) 전환은 이 전제를 두 곳에서 깬다.

1. **전송**: `ML-DSA-65` 서명은 3,309 B, 공개키 1,952 B다. base64·JSON으로 감싸면 헤더 한 줄이 수 KB가 되어 nginx 기본 `large_client_header_buffers 8k` 같은 흔한 한계에 근접한다(§5.5 계산).
2. **검증**: EVM에는 ML-DSA/Falcon 검증 프리컴파일이 없다. 본 저장소는
   vendored·experimental Solidity 포트의 직접 KAT verifier와 V1 proxy
   workload를 분리해 측정한다. 직접 gas 값은 표준화된 보편 상수가 아니라
   `paper/artifacts/pqc_verifier_provenance.json`에 범위를 고정한 구현별
   관측값이다.

초소액 결제에서 이 비용은 **결제 금액을 초과**할 수 있다. $0.01 결제 1건에 정산 비용이 $0.30이라면 이 레일은 성립하지 않는다. 본 연구는 그 한계를 **숫자로 제시하고**, 어느 완화 구조가 어느 지점에서 경제성을 회복하는지 계산한다.

### 1.2 왜 초소액 결제에 PQC인가 (심사 방어용 근거)

"5분짜리 결제 승인에 양자내성이 왜 필요한가"는 이 논문에서 **반드시 받을 지적**이다. 답은 네 가지이며, 논문 §1에서 먼저 제기하고 스스로 답한다.

- **A1. 서명키 수명 ≠ 승인 유효기간.** `EIP-3009` 승인은 `validBefore`로 짧지만, 에이전트의 **서명키·권한 위임**은 수년간 유지된다. 키가 장기 자산이면 "수확 후 위조"(store-now-forge-later)가 성립한다.
- **A2. 지연 정산·재구성 위험.** 체인 재구성(reorg)·지연 제출·보관된 승인 배치는 승인 유효기간을 넘겨 재검증될 수 있다.
- **A3. 규제·표준 전환 일정.** NIST의 최종 전환 보고서 [5]와 금융권의
  **암호 민첩성(crypto-agility)** 요구를 배경으로 삼는다. "언제 바꿀 수
  있는가"를 미리 재 두는 것이 본 연구의 실무 가치다.
- **A4. 보험 정산은 고액·저빈도 경로와 공존한다.** 같은 승인 계층이 $0.01 API 호출과 $10,000 보험금 지급을 함께 처리하면, 비용은 초소액에서 문제이고 보안은 고액에서 문제다. 두 요구를 한 구조로 만족시키는 설계가 필요하다.

> 정직한 서술: **PQC는 기밀성이 아니라 위조·부인 방지에 관한 문제**이며, 초소액·단기 승인에서는 위협이 제한적이다. 본 논문은 이 한계를 숨기지 않고, "비용이 얼마인가"를 먼저 재서 **전환 시점·범위를 결정할 근거**를 제공하는 것을 기여로 삼는다.

### 1.3 연구 질문

> **RQ1 (크기)** 서명 체계별로 x402 결제 왕복의 헤더·calldata·저장 바이트는 얼마이며, 어느 체계가 기본 인프라 한계를 넘는가?

> **RQ2 (지연)** `ML-DSA-44`/`ML-DSA-65`/`Falcon-512`/하이브리드의 keygen·sign·verify 지연은 ECDSA 대비 몇 배이며, 초소액 결제 왕복 지연 예산 안에 들어오는가?

> **RQ3 (가스)** 온체인에서 PQC 서명을 직접 검증할 때의 gas는 얼마이며, `ecrecover` 대비 몇 배인가? calldata 증가분은 그에 비해 얼마나 작은가?

> **RQ4 (경제성)** $0.01/$0.10/$1/$10 결제에서 건당 정산 비용의 결제 금액 대비 비율(SVR)은 얼마이며, 오프체인 검증 + 배치 커밋(N=1/10/50/100)은 손익분기 금액을 어디까지 낮추는가?

> **RQ5 (설계)** x402 EVM 정산이 `ecrecover`에 의존한다는 제약 아래, PQC 승인은 어떤 아키텍처(커스텀 토큰 / EIP-1271 스마트 계정 / 커밋먼트 위탁)를 요구하며 각각의 신뢰 가정은 무엇인가?

### 1.4 기여 (Contributions)

- **C1.** x402 초소액 결제에서 PQC 서명이 만드는 **4개 병목(전송·지연·가스·경제성)** 을 동일 테스트베드에서 **한 번에 계측하는 오픈 하네스**를 제공한다(0원, 로컬, 스크립트 산출물).
- **C2.** 서명 체계 4종(ECDSA / ML-DSA-44 / ML-DSA-65 / Falcon-512 / 하이브리드)의 **바이트·지연 실측표**와, 헤더 한계 도달점을 계산하는 **전송 비용 모델**.
- **C3.** **온체인 직접 검증(V1) vs 오프체인 검증 + 온체인 Merkle/배치 커밋(V2·V3)** 의 gas·비용 비교와, 배치 크기 N에 따른 **손익분기 결제 금액** 곡선.
- **C4.** `EIP-3009`가 ECDSA 전용이라는 구조적 제약을 정리하고, PQC 승인을 위한 **3개 아키텍처 대안과 각각의 신뢰 가정**을 비교한다(설계 기여).

### 1.5 명시적 비기여 (Non-goals)

- 새로운 PQC 알고리즘·파라미터 제안 (FIPS 204 `ML-DSA`, Falcon 규격 그대로 사용)
- 자체 암호 구현 작성 (표준 참조 구현·검증된 바인딩만 사용)
- 이더리움 프로토콜 변경 제안 (프리컴파일 도입은 **반사실 민감도 분석**으로만 다룸)
- 메인넷 배포·실자금 정산·실제 facilitator 네트워크 사용
- x402 프로토콜 스펙 개정 제안

---

## 2. 선행연구와 차별화

> **문헌 감사 상태 (2026-12-05):** 아래 비교군은 원문 페이지와 식별자를
> 대조했다. 40개 서지 항목은 `paper/references_verified.md`에 모아 두었고,
> 원고에는 확인된 항목만 인용한다. 남은 `TO-VERIFY`는 서지 창작이 아니라
> 배포별 호환성·EVM 규칙·추가 측정과 같은 실험 범위 질문이다.

| # | 문헌(작업 제목) | 다루는 층 | 본 연구와의 차이 | 상태 |
| --- | --- | --- | --- | --- |
| L1 | *Five Attacks on x402* (2026) | x402 프로토콜 공격면 | 공격 분류. **서명 체계 전환 비용** 없음 | 검증 [32] |
| L2 | *x402 Agent Safety Bench* (2026) | 에이전트 행동 안전 평가 | 평가 벤치. 가스·서명 크기 축 없음 | 벤치마크; 논문 비교는 [34] |
| L3 | *AgentBank* (2026) | 에이전트 금융 권한 | 권한·계정 추상화. PQC 미고려 | 검증 [33] |
| L4 | x402 스펙·`x402-spend-guard` 구현 | 결제 프로토콜·가드레일 | 본 연구의 기준선 구현 참조 | 검증 [31], [35] |
| L5 | EVM PQC 서명 검증 구현체(순수 Solidity 계열) | 온체인 검증 비용 | 단일 알고리즘 벤치. **x402 왕복·경제성 없음** | 검증 [26]–[28] |
| L6 | 이더리움 PQC 전환 로드맵·PQ 서명 제안 | 프로토콜 전환 | 프로토콜 설계 논의. **초소액 경제성 실측 없음** | 검증 [37], [38] |
| L7 | FIPS 204 `ML-DSA`, FIPS 206(FN-DSA) 초안, Falcon 규격 | 표준 규격 | 파라미터·바이트 크기의 기준 | 검증 [1], [6], [7] |
| L8 | x402·스테이블코인 결제 비용 분석 문헌 | 수수료·가스 경제성 | 법정통화 대비 비용. **PQC 계층 없음** | 검증 [36] |
| L9 | *When HTTP 402 Meets the Blockchain* | facilitator 운영 보안 | 공격·정확성. PQC 전환 비용 없음 | 검증 [39] |
| L10 | *Evaluating Post-Quantum and Hybrid Signatures for Blockchains* | 블록체인 일반 비용 | HTTP x402·Solidity KAT gas 없음 | 검증 [40] |

**차별화 문장(초안):**
> 기존 x402 연구는 *누가 얼마를 보내는가*(권한·한도·수취인)와 *프로토콜이 안전한가*(공격면)를 다룬다. EVM PQC 연구는 *한 알고리즘의 온체인 검증 가스*를 잰다. 본 연구는 **결제 승인 서명을 PQC로 바꿀 때 초소액 결제 레일 전체(헤더·calldata·가스·경제성)에서 무엇이 먼저 무너지는지**를 한 테스트베드에서 실측하고, 완화 구조의 **손익분기 결제 금액**을 제시한다. 확인한 범위에서 x402와 PQC 서명 비용을 결합한 실측 연구는 아직 없지만, 이 주장은 투고 직전 재검색으로 다시 확인해야 한다.

**중복 위험 관리:** 2026-12-05에 `x402 + post-quantum` /
`ML-DSA + gas` / `EIP-3009 + PQC` 조합을 재검색해 [39], [40]을
추가했다. 투고 직전 같은 검색을 반복한다(§10).

---

## 3. 비용 모델 (Cost model)

실험 전에 **해석적 모델**을 먼저 고정한다. 그래야 실측값이 "예상 범위 안/밖"인지 판정할 수 있고, 측정하지 않은 조합(예: N=1000)을 모델로만 외삽할 때 **외삽임을 표시**할 수 있다.

### 3.1 기호

| 기호 | 의미 | 단위 |
| --- | --- | --- |
| `b_sig`, `b_pk` | 서명·공개키 바이트 | B |
| `H_hdr` | `X-PAYMENT` 헤더 1개의 실제 바이트(base64 + JSON 뼈대 포함) | B |
| `B_calldata` | 정산 트랜잭션 calldata 바이트 | B |
| `G_verify` | 서명 검증에 소모되는 gas | gas |
| `G_settle` | 정산 트랜잭션 전체 gas | gas |
| `G_eff` | 건당 유효 gas (`= G_settle / N`, 배치 시) | gas |
| `p_gas` | gas price | gwei |
| `P_ETH` | ETH/USD | USD |
| `V` | 결제 금액 | USD |
| `N` | 배치 크기 | 건 |
| `φ` | 허용 정산비 임계값(가정) | 비율 |

### 3.2 전송 비용

- 헤더 바이트: `H_hdr ≈ ceil(4/3 × (b_sig + b_pk)) + J`, 여기서 `J`는 JSON 키·주소·nonce·`validAfter/validBefore` 등 고정부(측정으로 확정).
- 헤더 한계 초과 지표: `I = 1[H_hdr > H_limit]`. `H_limit`은 인프라별(nginx 기본 8 KB, Node `maxHeaderSize` 16 KB 등) **여러 값을 병기**한다. 초과율은 Wilson 95% CI로 보고(upper bound가 1이면 "항상 초과"를 의미).

### 3.3 온체인 비용

- 건당 온체인 비용(USD): `cost_onchain = G_eff × p_gas × 1e-9 × P_ETH`
- calldata 기여분: `cost_calldata ≈ B_calldata × g_byte × p_gas × 1e-9 × P_ETH` (바이트당 gas `g_byte`는 EVM 규칙, `EIP-7623` 반영 여부 `TO-VERIFY`)

### 3.4 경제성

- **SVR (settlement-value ratio)** = `cost_onchain / V`
- 경제성 조건: `SVR ≤ φ` (예: `φ = 1%`를 **가정**으로 두고 0.1%/1%/5% 민감도 병기)
- **손익분기 금액**: `V* = cost_onchain / φ`
- 배치 효과: `V*(N) = G_settle/(N·φ) × p_gas × 1e-9 × P_ETH`

### 3.5 계산 입력과 artifact 경계

초기 설계 단계의 임의 gas 예시는 더 이상 연구 결과의 근거로 사용하지
않는다. 현재 보고값은 `paper/artifacts/gas_table.csv`,
`pqc_gas_real.csv`, `economics.csv`, `break_even.csv`의 측정·모델 행에서
가져온다. 직접 verifier를 포함한 경제성 행은
`modeled_from_measured_verifier`로, 배치 외삽은 `extrapolated=true`로
구분한다. V4 precompile 값은 별도의 `assumption_not_measurement`
artifact에서만 다룬다.

---

## 4. 시스템 아키텍처

### 4.1 구성도

```
[Agent / Client]                         [Resource Server]                [Facilitator]                     [Anvil EVM]
   │  GET /resource                             │                              │                                │
   │───────────────────────────────────────────>│                              │                                │
   │  402 Payment Required (accepts: exact)     │                              │                                │
   │<───────────────────────────────────────────│                              │                                │
   │  서명 생성 (Signer: ECDSA | ML-DSA | Falcon | Hybrid)                     │                                │
   │  GET /resource  + X-PAYMENT(또는 body)     │                              │                                │
   │───────────────────────────────────────────>│  POST /verify ──────────────>│ ① 오프체인 검증 (PQC)          │
   │                                            │  POST /settle ──────────────>│ ② 커밋먼트 생성/Merkle 트리     │
   │                                            │                              │───────────────────────────────>│
   │                                            │                              │  ③ MockUSDC.transferWithAuth   │
   │                                            │                              │     또는 commitBatch(root)     │
   │  200 OK + X-PAYMENT-RESPONSE               │<─────────────────────────────│<───────────────────────────────│
   │<───────────────────────────────────────────│                              │                                │
```

### 4.2 서명 계층 (교체 가능 인터페이스)

```python
# simulator/signing.py  (M1에서 정의, 선행편과 호환)
class Signer(Protocol):
    def sign(self, payload: bytes) -> bytes: ...
    def verify(self, payload: bytes, signature: bytes, public_key: bytes) -> bool: ...
    @property
    def scheme(self) -> str: ...            # "eip712-secp256k1" | "ml-dsa-44" | "ml-dsa-65" | "falcon-512" | "hybrid"
    @property
    def sizes(self) -> dict[str, int]: ...  # {"sig": ..., "pk": ...}
```

규칙:
- 결제 요청 생성·검증 코드는 `Signer` 인터페이스만 의존한다. `eth_account`·`pqcrypto`·`liboqs` 직접 import는 **각 구현 파일 하나로 제한**한다.
- 모든 경로에서 `sig_bytes`, `pk_bytes`, `header_bytes`, `calldata_bytes`, `verify_gas`, `verify_us`를 계측해 `metrics.json`에 남긴다.
- **하이브리드**는 두 서명을 모두 첨부하고 **둘 다 검증 성공**해야 통과시킨다(전환기 방어심화). 어느 한쪽만 요구하는 변형은 만들지 않는다.

### 4.3 `EIP-3009` 제약과 대안 (RQ5의 핵심)

`transferWithAuthorization`은 `v, r, s`를 받아 `ecrecover`로 서명자를 복원한다. **PQC 서명은 복원(recover) 개념이 없으므로 이 함수에 직접 넣을 수 없다.** 따라서 PQC 승인은 다음 중 하나를 요구한다.

| 대안 | 구조 | 장점 | 신뢰 가정 / 비용 | 본 저장소 구현 |
| --- | --- | --- | --- | --- |
| **D1 커스텀 토큰** | `MockUSDC_PQC.transferWithAuthorizationPQC(auth, sig, pk)` — 컨트랙트가 PQC 검증 | 토큰 수준에서 자기완결 | proxy workload(V1)와 구체적 KAT 포트 모델(V1-direct)을 구분해야 함 | M2 |
| **D2 EIP-1271 스마트 계정** | 계정이 `isValidSignature`로 PQC 검증, 토큰은 계정을 승인자로 인정 | 표준 지갑 모델과 정합 | 계정 검증 가스 + 토큰의 `EIP-1271` 수용 여부가 배포별로 다름 (`TO-VERIFY`: 대상 배포 확인) | M2 (모사 구현) |
| **D3 커밋먼트 위탁(hybrid)** | 오프체인에서 PQC 검증 → 온체인에는 해시/Merkle root만, 정산은 운영자·facilitator 키로 수행 | 온체인 비용 최소 (=V2/V3) | **facilitator를 신뢰**해야 함. 단일 장애점 → 다중 facilitator·이의제기 기간·사기증명으로 완화(논의만) | M2–M3 |
| **D4 프로토콜 프리컴파일(가정)** | 검증 프리컴파일이 존재한다고 가정, 비용 `c` gas | 미래 시나리오 | **실측 불가** → 민감도 분석(V4)으로만 | M3 (모델) |

> 논문 §Discussion에서 "D3는 신뢰를 파는 것이고 D1은 가스를 내는 것"이라는 **교환관계(trade-off)** 로 정리한다. 이것이 본 논문의 설계 기여(C4)다.

### 4.4 배치 커밋 구조 (V2/V3)

- 오프체인: 결제 N건 각각에 대해 PQC 서명 검증 → 승인 레코드 `r_i = H(auth_i ‖ sig_i_hash ‖ payee ‖ value ‖ nonce)`.
- 온체인: `commitBatch(bytes32 root, uint256 count, uint256 totalValue)` — Merkle root와 합계만 기록. 건별 지급은 배치 정산 시 1회 이체 또는 개별 이체(두 변형 모두 측정).
- 검증 가능성: 누구나 `r_i`의 Merkle 포함 증명으로 배치에 포함됐음을 확인(사기증명의 최소 단위). **사기증명 전체 구현은 비기여**이며, 포함 증명까지만 구현한다.
- 저장 비용: `SSTORE` 32 B 슬롯 1개 + 이벤트. 이벤트 로그 바이트도 계측한다.

---

## 5. 실험 프로토콜

### 5.1 실험군 (Arms)

| Arm | 서명 | 전송 | 검증 | 아키텍처 | 목적 |
| --- | --- | --- | --- | --- | --- |
| **V0** | ECDSA | 헤더 | 온체인 `ecrecover` | 현행 `EIP-3009` | 기준선 |
| **V1a–d / V1-direct** | ML-DSA-44 / ML-DSA-65 / Falcon-512 / Hybrid | 헤더(성공 시) → 본문 | V1은 proxy workload; V1-direct는 세 구체적 KAT 포트 | D1 | 병목 크기(RQ1–RQ3) |
| **V2** | V1과 동일 4종 | 해시만 헤더 | 오프체인 PQC + leaf 커밋 | D3 | 완화 1단계 |
| **V3** | V1과 동일 4종 | 해시만 헤더 | 오프체인 PQC + 배치 root (N=10/50/100) | D3 | 완화 2단계(RQ4) |
| **V4** | (가정) | — | 프리컴파일 비용 `c` | D4 | 민감도 분석(실측 아님) |

- `V1`은 전송 경로 두 가지를 모두 시도한다: **헤더 시도 → 실패 시 본문**. 헤더 실패율 자체가 결과다(§5.3 `HER`). 직접 KAT gas는 HTTP proxy workload와 별도의 `V1-direct` 모델로 경제성에 반영한다.
- 실험 러너는 `--variant`와 `--scheme`을 독립 인자로 받아, 한 번에 한 축만 바꾼다.

### 5.2 통제 변인

| 변인 | 통제 방법 |
| --- | --- |
| 실행 하드웨어 | 1대 고정(집 PC), `run_manifest.json`에 CPU·RAM·OS·Python·forge 버전 기록 |
| 체인 상태 | 매 실행 `anvil --reset`, 포트·chain-id 고정(`--port 8545 --chain-id 31337`) |
| 배포 상태 | 컨트랙트 주소·바이트코드 해시를 manifest에 기록 (재배포 시 비교 가능) |
| 시드 | `--seed` CLI 인자, 기본 42, 로그에 항상 출력. PQC 키쌍도 시드에서 결정적으로 파생(가능한 백엔드에서) |
| 워밍업 | 지연 측정 전 각 조합 50회 워밍업, 이후 측정 |
| 반복 | 마이크로벤치: 체계별 `N≥1000` 회. 가스: Foundry trace 기반이므로 회차별 편차를 `p05/p50/p95`로 보고 |
| gas price·환율 | 하드코딩 금지. 실행 인자로 받아 manifest에 기록, 예시 계산은 별도 표기 |
| 코드 상태 | 커밋 해시가 `dirty`면 결과 무효(재실행) |

### 5.3 측정 지표 정의

| 지표 | 정의 | 보고 형식 |
| --- | --- | --- |
| **keygen/sign/verify 지연** | 체계·연산별 µs | 평균·표준편차·p50·p95 |
| **바이트** | `sig`, `pk`, `header`, `calldata`, 로그 바이트 | 정수(결정적, CI 불필요) |
| **HER** (Header Exceedance Rate) | `H_hdr > H_limit` 인 비율 | Wilson 95% CI |
| **G_verify / G_settle** | gas | `p05/p50/p95` |
| **가스 배수** | `G_verify(PQC) / G_verify(ECDSA)` | 배수 + CI |
| **cost_onchain** | §3.3 | USD + CI |
| **SVR / V\*** | §3.4 | 비율·USD |
| **왕복 지연** | 클라이언트 요청 → 200 응답 (구간 분리: 서명 / 전송 / facilitator 검증 / 정산) | p50·p95, 구간별 |

- 비율(비례) 지표는 **Wilson 95% CI**로 보고한다(정규근사 금지).
- 지연은 **p50·p95 + 표준편차**를 함께 보고하고, 이상치 제외 규칙(예: GC·체인 재기동 구간)을 코드에 명시한다.
- Anvil은 즉시 채굴이므로 **블록 확정 지연은 측정 대상이 아니다**. 이 사실을 한계 절에 명시한다.

### 5.4 가설

| ID | 가설 | 판정 기준 / 기각 조건 |
| --- | --- | --- |
| **H1** | `ML-DSA-65`(서명+공개키 base64)는 nginx 기본 8 KB 헤더 한계에 근접하거나 초과한다 (`HER`가 낮지 않음) | 실측 `H_hdr`가 8 KB 미만이면 "근접"으로 서술, 4 KB 미만이면 기각 |
| **H2** | 구체적 온체인 ML-DSA KAT verifier gas는 `ecrecover`의 **10³배 이상** | `G_verify/V1-direct < 10⁶` gas 이면 가설 약화(구현 최적화 확인) |
| **H3** | 배치 N=100이면 건당 온체인 비용이 V1 대비 **1/50 이하**로 떨어져 $0.10 결제의 SVR을 1% 이하로 만든다 | 실패 시 배치 효과의 한계로 보고 |
| **H4** | Falcon-512는 지연·바이트 모두 ML-DSA-65보다 작아 초소액 경로에 유리하다 | 실측이 반대면 그대로 보고(서명 크기 가변성·구현 성숙도 영향) |
| **H5** | 헤더 경로는 ML-DSA/Falcon에서 실패하고, 본문 전송으로 우회하면 왕복 성공률 100%가 되지만 지연·대역폭이 증가한다 | `HER=0`이면 기각 |

> H1–H5 중 기각되는 것은 **삭제하지 않고 그대로 보고**한다. 특히 H4가 뒤집히는 경우(구현 성숙도 때문에 ML-DSA가 더 빠른 경우)가 학술적으로 가장 흥미로운 결과가 될 수 있다.

### 5.5 표준 규격값 (측정 전 기준표)

아래는 **규격 문헌의 기준표**이며 본 저장소 측정값이 아니다. M1에서 실제 라이브러리 출력 바이트와 대조한 결과는 `paper/artifacts/size_table.csv`에 기록했다(불일치는 `env_notes.md`에 남긴다).

| 체계 | 서명 B | 공개키 B | 비밀키 B | base64(서명+공개키) B (계산) | 8 KB 헤더 여유 |
| --- | --- | --- | --- | --- | --- |
| ECDSA secp256k1 | 65 | 33 | 32 | 132 | 여유 |
| ML-DSA-44 | 2,420 | 1,312 | 2,560 | 4,976 | 여유 |
| ML-DSA-65 | 3,309 | 1,952 | 4,032 | 7,016 | **거의 없음** |
| ML-DSA-87 | 4,627 | 2,592 | 4,896 | 9,628 | **초과 위험** |
| Falcon-512 | ~666 (가변) | 897 | ~1,281 | 2,084 | 여유 |
| Hybrid (ECDSA+ML-DSA-65) | 3,374 | 1,985 | — | 7,148 | **거의 없음** |

- base64 값은 `ceil(4/3 × (sig+pk))` 계산이며 JSON 키·`from/to`·`validAfter/validBefore`·`nonce` 등 **고정부는 제외**했다. 실제 `H_hdr`는 측정으로 확정한다.
- Falcon 서명 크기는 **가변**이다(압축 인코딩 특성). 평균과 최대를 모두 보고한다.
- 값 검증: FIPS 204 Table 2, Falcon 규격, secp256k1 직렬화 규칙 (부록 A TV-4).

### 5.6 결과물

- `paper/artifacts/size_table.csv` — 체계별 바이트·헤더 바이트·HER
- `paper/artifacts/microbench.csv` — keygen/sign/verify 지연
- `paper/artifacts/gas_table.csv` — V0/V1/V2/V3 × 체계 × N
- `paper/artifacts/economics.csv` — 금액 4 × 배치 4 × 체계, SVR·손익분기
- `paper/artifacts/run_manifest.json` — 커밋·버전·호스트·파라미터
- `paper/artifacts/fig_*.svg` — 그림(스크립트 생성만)

---

## 6. 마일스톤

| M | 내용 | 산출물 | 완료 기준(Exit criteria) |
| --- | --- | --- | --- |
| **M0** | 환경 & 테스트베드 이식 | `.gitignore`, `README`, `PLAN`, `AGENTS`, `CLAUDE`, 5개 디렉터리(뼈대) → 선행편 컨트랙트 이식 | ① `main`에 뼈대 커밋·푸시 완료 ② `contracts/`에서 `forge build`·`forge test` 전부 통과 ③ Anvil에서 `transferWithAuthorization` 정산 1건 성공(tx hash 기록) ④ Windows 11에서 `pytest -q` 통과(빈 테스트 1건 이상) |
| **M1** | PQC 마이크로벤치 | `benchmarks/pqc_bench.py`, `benchmarks/size_table.py`, `simulator/signing.py`(Signer 4종) | ① 4체계 keygen/sign/verify `N≥1000` 실측 CSV ② 순수 파이썬 대체 경로에서도 동일 스키마의 CSV 생성(값은 다르고 라벨로 구분) ③ 실측 바이트가 §5.5 규격값과 일치(불일치는 기록) ④ `pytest` 통과 |
| **M2** | x402 왕복 + 가스 실측 | `simulator/agent.py`, `resource_server.py`, `facilitator.py`, `strategies.py`, `contracts/`의 PQC 검증·커밋먼트 컨트랙트 | ① V0·V1(a–d)·V1-direct·V2·V3 경계 산출 ② `forge test` 통과 + trace 기반 `G_verify`·`G_settle` 기록 ③ V0 `G_settle`가 선행편 실측과 같은 자릿수인지 sanity check ④ 헤더 실패 시 본문 우회 경로 동작 |
| **M3** | 경제성·지연 민감도 | `simulator/cost_model.py`, `runner.py`, 표·그림 스크립트 | ① 금액 4 × 배치 4 × 체계 5 조합 산출 ② Wilson CI 포함 ③ 동일 입력 재실행 시 표가 동일(결정론) ④ V4 반사실은 **가정**으로 라벨링 |
| **M4** | 원고 | `paper/draft_en.md`, `paper/summary_ko.md` | ① 모든 수치가 `paper/artifacts/`의 스크립트 산출물과 1:1 대응 ② H1–H5 판정표 완비(기각 포함) ③ `TO-VERIFY` 0건(또는 남은 항목 명시) ④ 심사위원 예상 지적 10개에 대한 답변 절 |
| **M5** | 심사 방어·범위 감사 | 다중 KAT, Nginx status provenance, `V1-direct`, 선행연구 matrix | ① valid KAT 3-vector + 변조 음성 테스트 ② Nginx 400/431을 분리 기록 ③ direct gas를 구현별 수치로 한정 ④ 원고·artifact·README/PLAN 정합성 |
| **M6** | 문헌·artifact 정합성 | 40개 검증 문헌, related-work matrix, 자동 audit | ① bibliography 번호·matrix 정합성 ② KAT/provenance 핵심 필드 검사 ③ README/PLAN/원고 상태 동기화 |
| **M7** | 통계·상태 evidence gate | `paper/scripts/audit_artifacts.py` 확장 | ① N≥1000·Wilson 구간 검사 ② HTTP status-count 보존 ③ low/base/high gas 및 V4 assumption flag 검사 |
| **M8** | 주장-원자료·투고 package 연결 | `paper/scripts/audit_artifacts.py`, `CITATION.cff`, 데이터·윤리 선언 | ① 원고 headline 수치의 CSV 파생 여부 ② 영문·국문 요약 동시 대조 ③ direct gas·V2/V3·경제성 연결 ④ citation metadata·윤리 범위 명시 |
| **M9** | clean-run provenance | `paper/artifacts/artifact_provenance.json` | ① 측정 artifact SHA-256 기록 ② `dirty=false` 실행 manifest 연결 ③ 실행 후 커밋된 결과와 source commit의 관계를 과장하지 않음 |
| **M10** | 심사 위험 반복실험 | `reviewer_risk_analysis.py`, 반복 CSV/JSON | ① Python seed 42/7/123 반복 ② 동일 native C 계층 2회 ③ Nginx 4,096/8,192/16,384 B 경계의 seed 반복 ④ 판정 안정성 자동 검사 |
| **M11** | ML-DSA-65 직접 verifier 교차검증 | `contracts/lib/veripq/`, `VeriPQ_MLDSA65_KAT.t.sol`, direct-gas artifact 확장 | ① 고정 upstream commit·MIT provenance ② valid KAT 3개 ③ message/signature/public-key 변조 음성 테스트 ④ 동일 `gasleft` 경계의 로컬 Foundry gas 측정 ⑤ 원고·artifact·audit 정합성 |
| **M12** | ML-DSA-65 gas robustness | `benchmarks/pqc_gas_robustness.py`, `pqc_gas_robustness.json`, vector-level Foundry events | ① valid KAT 0·4·6 각각 측정 ② `gasleft_delta_inside_verify_call` 경계 유지 ③ 평균·모집단 표준편차·p50·min/max 보존 ④ clean-run manifest·provenance·원고·audit 정합성 |
| **M13** | Windows fresh-checkout 재현성 복구 | `.gitattributes`, `artifact_provenance.json`, fresh-clone 로그 | ① CSV/JSON/SVG LF 고정 ② `core.autocrlf=true` fresh checkout ③ `forge build`, `forge test`, `pytest`, `audit_artifacts` 전부 통과 ④ 새 SHA-256·manifest 기록 |
| **M14** | ML-DSA-65 전체 KAT·경계 거부 검증 | `VeriPQ_MLDSA65_KAT.t.sol`, KAT coverage artifact | ① JSON 15개 `expected` 결과 실행 ② hint/z/commitment negative 경로 확인 ③ wrong-length·context 255/256·trailing/truncated·3-arg API 테스트 ④ 원고 음성 테스트 표현 정합성 |
| **M15** | 독립 reference differential 검증 | reference cross-check script와 JSON artifact | ① 고정된 외부 ML-DSA-65 reference 사용 ② 동일 pk/message/context/signature 입력 비교 ③ 15개 KAT 결과 일치 기록 ④ 자체 암호 구현 금지·미실행 항목 명시 |
| **M16** | 내부 verifier와 transaction envelope 분리 측정 | wrapper test, envelope gas artifact | ① inner `gasleft` delta 유지 ② calldata·wrapper·full transaction gas 별도 측정 ③ V1 proxy와 direct verifier 분리 ④ lower-bound 해석을 원고에 반영 |

### 6.1 권장 순서 (OpenCode 세션 단위, 각 세션은 하나의 커밋)

1. **M0-a** (뼈대 — 이미 완료된 상태로 전달됨): 저장소 구조 확인, `README`/`PLAN`/`AGENTS` 정독
2. **M0-b**: 선행편 `MockUSDC.sol`·`InsuranceSettlement.sol`·`contracts/test/` 이식 + `foundry.toml` + Windows에서 `forge test`
3. **M0-c**: Anvil 정산 스모크(`script/AnvilSettlement.s.sol` 이식), tx hash를 manifest에 기록
4. **M1-a**: `Signer` 인터페이스 + ECDSA 구현(선행편 `secp256k1_signer.py` 재사용)
5. **M1-b**: PQC 백엔드 1개(권장 `ML-DSA-65`) 연결 + 마이크로벤치 CSV
6. **M1-c**: 나머지 체계(44/87/Falcon/Hybrid) + 순수 파이썬 대체 경로 + `size_table.py`
7. **M2-a**: 402 왕복 + V0 기준선 (프로토콜 형태를 여기서 굳힌다)
8. **M2-b**: D1 커스텀 토큰 경로(V1) + 가스 측정
9. **M2-c**: D3 커밋먼트·Merkle(V2) + 배치(V3)
10. **M3**: 비용 모델·민감도·표·그림
11. **M4**: 원고

> 각 세션은 **한 마일스톤의 한 조각**만 만진다. 측정 코드와 시나리오 생성 코드를 같은 커밋에서 함께 고치지 않는다(원인 귀속 보존).

### 6.2 M12 이후 투고 전 권장 순서

1. **M13** — 먼저 line-ending/provenance gate를 복구하고 fresh Windows clone에서
   전체 회귀를 통과시킨다.
2. **M14** — 현재 가장 큰 암호학적 검증 공백인 12개 curated negative KAT와
   입력 경계를 실행한다.
3. **M15** — Solidity 결과를 고정된 외부 reference와 differential cross-check한다.
4. **M16** — 현재 direct gas가 transaction gas가 아님을 보완하기 위해 envelope
   비용을 별도 측정한다.

새로운 결제 시나리오, UI, 메인넷/L2 배포보다 위 순서가 게재 가능성에 직접적인
효과가 크다. M13–M16을 실행하기 전에는 새 수치를 원고에 추가하지 않는다.

---

## 7. 위험과 한계 (Risks & Limitations)

| 위험 | 영향 | 완화 |
| --- | --- | --- |
| 순수 Solidity PQC 검증이 너무 느려 테스트가 타임아웃 | M2 지연 | 검증은 `forge test`에서 1건만, 반복 측정은 `--gas-report`/trace로. 타임아웃 시 `forge test --gas-limit` 상향 또는 격리 테스트로 분리 |
| Windows에 C 컴파일러(MSVC/CMake) 없음 | M1 진행 불가 | **순수 파이썬 경로를 1급 경로로 유지**(동일 CSV 스키마, `backend` 컬럼으로 구분). 지연 수치는 백엔드 간 비교 금지 |
| `liboqs`/`pqcrypto` Windows 휠 부재 | 설치 실패 | 대체 백엔드 순서: `pqcrypto` → `liboqs-python`(소스 빌드) → 순수 파이썬 참조 구현. 실패 원문을 `paper/artifacts/env_notes.md`에 기록 |
| Falcon 서명 크기 가변 | 표 단순화 오류 | 평균·최대·p95를 모두 보고, "고정 666 B"로 쓰지 않는다 |
| D3(커밋먼트 위탁)의 신뢰 가정이 결론을 약화 | 설계 기여 약화 | 신뢰 가정을 명시적으로 표로 제시하고, D1(자기완결)의 비용과 **직접 비교**해 교환관계로 정리 |
| Anvil 즉시 채굴로 네트워크 지연 미반영 | 지연 결론 과장 | "로컬 EVM 지연"으로 한정 서술, 구간 분리 보고, 네트워크 지연은 한계 |
| gas price·환율 가정이 결론을 좌우 | 경제성 결론 취약 | 파라미터를 실행 인자화하고, **3개 시나리오(저·중·고 gas price)** 로 민감도 표 제시 |
| 선행연구 중복(PQC+x402) | 투고 리스크 | §10 재검색, 차별화 문장을 실측 후 재작성 |
| 규격값과 라이브러리 출력 불일치 | 신뢰성 | 불일치를 숨기지 않고 `size_table.csv`의 `source` 컬럼(`spec` / `measured` / `lib`)으로 구분 기록 |

**Threats to validity**
- (a) **구성 타당성** — 로컬 EVM 가스가 실제 L2(Base 등)와 동일한가? calldata·연산 가스는 EVM 규칙이 같으나 L2 수수료 구조(L1 data fee)는 다르다 → "L1 규칙 기준"으로 한정, L2는 한계로.
- (b) **내적 타당성** — 한 번에 한 축만 변화, 동일 하드웨어·동일 커밋, 축 간 교락 금지.
- (c) **외적 타당성** — 합성 보험 원장·Mock 토큰·로컬 체인. 실제 facilitator 네트워크·HSM 지연 미반영.
- (d) **결론 타당성** — 비율 지표 Wilson CI, 다중 비교 시 명시, 외삽 구간 표시.

---

## 8. 산출물·로그 규격

```
paper/artifacts/
├── run_manifest.json     # commit, dirty, python/forge/anvil 버전, CPU/RAM/OS, seeds, p_gas, P_ETH, 배포 주소·바이트코드 해시, 시작·종료 시각
├── size_table.csv        # scheme, sig_bytes, pk_bytes, header_bytes, source(spec|measured|lib)
├── microbench.csv        # backend, scheme, op, n, mean_us, sd_us, p50_us, p95_us, host
├── gas_table.csv         # variant, scheme, n_batch, g_verify, g_settle, p05, p50, p95, tx_hash_sample
├── economics.csv         # value_usd, n_batch, scheme, cost_usd, svr, breakeven_usd, phi, p_gas, p_eth
├── hypotheses.json       # H1–H5 판정 결과(지지|기각|불충분)
└── fig_*.svg             # 스크립트 생성 그림만
```

- 모든 CSV는 **헤더 1줄 + 결정론적 정렬**(scheme, variant, n_batch, value_usd 순)로 저장한다.
- 같은 커밋·같은 인자로 재실행하면 표가 바이트 단위로 동일해야 한다(난수는 시드 고정).
- `paper/` 원고의 표는 **손으로 채우지 않는다**. 원고에는 표 번호와 생성 스크립트 경로만 적고, 값은 스크립트가 만든 CSV에서 복사한다.

---

## 9. 논문 구성 (초안)

1. **Introduction** — x402 초소액 결제 확산, PQC 전환 규제 일정, "서명이 커지면 무엇이 먼저 무너지는가"라는 질문, 기여 4가지
2. **Background** — x402 왕복·`EIP-3009`·facilitator, `ML-DSA`(FIPS 204)·Falcon, EVM 가스 규칙(calldata·`ecrecover`)
3. **Related Work** — x402 보안(L1–L4, L9), EVM PQC 검증 구현(L5),
   이더리움 PQC 전환(L6), 블록체인 일반 PQ 비교(L10), 결제 경제성(L8)
4. **Cost Model** — §3의 수식, 파라미터, 손익분기 정의
5. **Architecture & Implementation** — §4, D1–D4 대안과 신뢰 가정, 배치 커밋
6. **Experimental Setup** — §5, 재현성(manifest·시드·버전)
7. **Results** — R1 바이트·HER, R2 지연, R3 가스, R4 경제성 곡선, H1–H5 판정
8. **Discussion** — "신뢰를 파는 것(D3) vs 가스를 내는 것(D1)", 전환 전략(하이브리드 기간), 보험 정산 적용 시사점
9. **Limitations & Threats to Validity** — §7
10. **Conclusion**

**실패 기록 절(부록):** 기각된 가설, 폐기한 설계, 예상 밖 결과를 날짜와 함께 남긴다(삭제 금지).

**투고 후보:** `KSII TIIS`(SCIE·Scopus, 비용 낮음), `IEEE Access`, `Applied Sciences`(MDPI), `ICT Express`. 최종 선택은 M4에서 분량·심사기간·비용으로 결정(선행편·순환담보 논문과 시리즈 정합성 고려).

---

## 10. 재현·투고 전 체크리스트

- [ ] fresh Windows checkout (`core.autocrlf=true`)에서 `git clone` → `pip install -r requirements.txt` → `forge build` → `forge test` → `pytest -q` → `audit_artifacts` 무오류 (M13 대기)
- [x] 순수 파이썬 백엔드만으로 M1–M3 전 구간 재현 (C 컴파일러 없는 환경)
- [x] `paper/artifacts/run_manifest.json`에 커밋 해시·`dirty=false` 기록
- [x] 측정·분석 artifact별 SHA-256과 `dirty=false` 실행 manifest 연결 (`artifact_provenance.json`)
- [ ] fresh Windows checkout에서도 artifact SHA-256 audit 통과
- [ ] ML-DSA-65 KAT JSON 15개 전체의 `expected` 결과 검증
- [ ] 고정 external reference와 ML-DSA-65 differential 결과 기록
- [ ] inner verifier gas와 full transaction envelope gas 분리 기록
- [x] Python benchmark 독립 seed 3회, 동일 native C 2회, Nginx 경계 seed 3회 반복
- [x] 표·그림 재생성 시 원본과 동일(결정론)
- [x] V0 `G_settle`가 선행편(`open_x402_insurance_guard`) 실측과 같은 자릿수 (교차검증)
- [x] §5.5 규격값 ↔ 실측 바이트 대조 완료, 불일치 사유 기록
- [x] 모든 인용 DOI/arXiv/규격 번호 **원문 대조 완료** (40개 항목)
- [x] 2026-10 이후 `x402 + post-quantum` 신규 문헌 재검색 (2026-12-05; [39], [40] 추가)
- [x] V4(프리컴파일) 수치가 표·그림에서 **가정**으로 명확히 라벨링됨
- [x] gas price·ETH/USD 파라미터와 민감도 3수준 병기
- [ ] 저자·소속·ORCID·CRediT·funding·competing interests 기입
- [x] 실데이터·실자금·개인정보·사람 대상 자료 미사용 범위 명시(기관 선언은 투고 시 최종 확인)
- [x] 저장소 공개 여부 결정 — 2026-12-18 public 전환·확인 (`private=false`), Data availability 문구 갱신

---

## 11. 저자 확인 필요 (Open Questions)

1. **PQC 백엔드 우선순위** — `liboqs`(C 빌드)를 기본으로 둘지, 순수 파이썬을 기본으로 두고 `liboqs`는 대조군으로 둘지. (권장: **순수 파이썬 기본** + `liboqs` 대조, 이유: Windows 재현성)
2. **체계 범위** — `ML-DSA-87`을 표에 넣을지(바이트만, 지연은 생략 가능). 논문 분량 대비 이득 검토.
3. **하이브리드 정의** — `ECDSA + ML-DSA-65`를 기본으로 고정할지, `ECDSA + Falcon-512`도 넣을지.
4. **L2 반영** — Base 등 L2의 L1 data fee를 모델에 넣을지(넣으면 외적 타당성↑, 파라미터 복잡도↑).
5. **D3 신뢰 문제 처리** — "다중 facilitator + 이의제기 기간"을 설계 절에서 정식화할지, Discussion 서술로만 둘지.
6. **투고 시기** — 순환담보·보험 업무 상태 논문 이후 순서 확인.

---

## 부록 A. `TO-VERIFY` 및 추가 측정 목록

| ID | 항목 | 상태 | 다음 확인 방법 |
| --- | --- | --- | --- |
| TV-1 | L1–L10 문헌 서지·수치 | **해소** | `paper/references_verified.md`의 40개 항목과 원문 대조 기록 유지 |
| TV-2 | x402 스펙 버전·헤더 필드명·facilitator 엔드포인트 | **부분 해소** | v1 측정 범위와 v2 명칭은 [31]로 확인; v2 상호운용성은 별도 측정 |
| TV-3 | `EIP-3009` 필드·`EIP-712` 도메인, `ecrecover` 3,000 gas | **부분 해소** | 필드·도메인은 [15], [16], gas 1차 규칙은 EVM 클라이언트 규격으로 추가 확인 |
| TV-4 | ML-DSA·Falcon·secp256k1 직렬화 바이트 | **해소** | FIPS 204·Falcon 규격·artifact의 `source` 컬럼 유지; Falcon 본문 인코딩 차이는 주석 |
| TV-5 | `EIP-7623` calldata 비용 개정이 본 실험 가스에 미치는 영향 | **추가 측정** | EIP 원문·클라이언트 릴리스별 별도 fee 모델 |
| TV-6 | `EIP-1271`을 USDC 등 기존 토큰이 지원하는지 | **미확인** | 대상 토큰 배포의 컨트랙트 원문·호출 경로 확인 |
| TV-7 | NIST PQC 전환 일정 | **해소** | NIST IR 8547 final [5] 인용; 정책 변경 시 재검토 |
| TV-8 | 일반 웹서버·프록시의 헤더 크기 한계 | **부분 해소** | nginx/Node 문서와 테스트 설정은 확인; 보편 기본값으로 확대하지 않음 |
| TV-9 | PQC 파이썬 백엔드 패키지·Windows wheel | **미확인** | PyPI·릴리스 노트의 버전별 재현성 확인 |
| TV-10 | 이더리움 PQC 서명 전환 제안(EIP 번호·상태) | **해소** | [22]–[25]의 Draft 상태를 투고 전 재확인 |

## 부록 B. Windows 11 환경 체크 (M0에서 스크립트로 자동화)

```powershell
# 에이전트가 매 세션 시작 시 확인할 것
python --version              # 3.13.x 기대
forge --version; anvil --version; cast --version
git --version
git config --get core.autocrlf # true면 경고(스크립트/CSV 줄바꿈 혼선)
$env:TEMP                     # 임시 경로는 항상 이 값을 사용 (/tmp 금지)
```

- 경로: `C:\work\open_x402_pqc_bottleneck` (260자 경로 한계 주의, `out/` 중첩 깊이 관리)
- 셸: **PowerShell 기준**. `export VAR=...` 대신 `$env:VAR="..."`, `&&` 대신 `;` 또는 별도 줄
- 심볼릭 링크 금지(권한 필요), `chmod` 금지, `subprocess`에서 `shell=True` 남용 금지
- Anvil은 백그라운드 작업으로 띄우고 `try/finally`로 종료(`Start-Process` 또는 `subprocess.Popen`)
