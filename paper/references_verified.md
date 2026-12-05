# references_verified.md — 검증된 참고문헌 목록 (투고 전 부록 A `TO-VERIFY` 해소용)

**대상 원고:** *Quantum-Resistant Signatures in x402 Micropayments: Signature, Gas, and Latency Bottlenecks* (`paper/draft_en.md`)
**작성일:** 2026-12-05
**검증 방법:** 각 항목을 원문 페이지(`web_fetch`/`web_search`)로 열어 저자·연도·제목·식별자를 대조했고, DOI가 있는 문헌은 Crossref API(`api.crossref.org/works/{DOI}`)로 서지 필드를 재확인했다. **기억이나 추론으로 만든 항목은 하나도 없다.** 본문 수치는 원문 표·절 번호를 함께 적었다.
**총 40편** (표준·규격 8 / HTTP·TLS 6 / 이더리움 규격 11 / 온체인 PQC 실측 3 / 배치·낙관적 검증 2 / x402·에이전트 결제 6 / 마이크로페이먼트 경제성 1 / 이더리움 PQC 전환 논의 2 / 블록체인 PQ 비교 1)

> 표기 규칙: `→ 본 논문:` 뒤가 본 원고와의 비교·인용 위치다. 수치는 원문에서 확인한 값이며, 원문이 "게재값(published)"과 "재현값(reproduced)"을 구분하면 그 구분을 그대로 적었다.

---

## 1. NIST PQC 표준·전환 정책

**[1]** National Institute of Standards and Technology. (2024). *Module-Lattice-Based Digital Signature Standard* (FIPS 204). U.S. Department of Commerce, 2024-08-13. https://doi.org/10.6028/NIST.FIPS.204
→ 본 논문: `ML-DSA-44/65/87`의 서명·공개키 바이트(Table 2: -44 pk 1,312 / sig 2,420 B, -65 pk 1,952 / sig 3,309 B, -87 pk 2,592 / sig 4,627 B)가 §3.2 전송 비용 모델과 TV-4의 기준값이다. FIPS 204 원문 PDF Table 2에서 직접 확인함.

**[2]** National Institute of Standards and Technology. (2024). *Stateless Hash-Based Digital Signature Standard* (FIPS 205). U.S. Department of Commerce, 2024-08-13. https://doi.org/10.6028/NIST.FIPS.205
→ 본 논문: `SLH-DSA` 자체를 실험군에 넣지는 않으나, [26] Sie의 SLH-DSA 하한 행(데이터 비용만, 319,585 gas/record 이상)과 [27] Virani의 349k–621k gas 수치를 "해시 기반 대안"으로 인용할 때 규격 근거가 된다.

**[3]** National Institute of Standards and Technology. (2024). *Module-Lattice-Based Key-Encapsulation Mechanism Standard* (FIPS 203). U.S. Department of Commerce, 2024-08-13. https://doi.org/10.6028/NIST.FIPS.203
→ 본 논문: 본 원고는 서명만 다루므로 `ML-KEM`을 실험군에 넣지 않는다. 다만 §1.2 A1(수확 후 복호, HNDL)과 후속 과제(장기 보관 데이터의 `AES-256 + ML-KEM` 재래핑)를 서술할 때의 규격 근거이며, "서명 계층만 바꿔서는 HNDL이 해결되지 않는다"는 범위 한정 문장에 쓴다.

**[4]** National Institute of Standards and Technology. (2023). *Digital Signature Standard (DSS)* (FIPS 186-5). U.S. Department of Commerce, 2023-02-03. https://doi.org/10.6028/NIST.FIPS.186-5
→ 본 논문: 기준선 `ECDSA`(secp256k1)의 규격 근거. NIST가 이 표준을 PQC로 대체 대상으로 지목한다는 §1.2 A3 논리의 출발점.

**[5]** Moody, D., Perlner, R., Regenscheid, A., Robinson, A., & Cooper, D. (2026). *Transition to Post-Quantum Cryptography Standards* (NIST IR 8547, final). National Institute of Standards and Technology, 2026-10. https://doi.org/10.6028/NIST.IR.8547
→ 본 논문: §1.2 A3 "규제·표준 전환 일정"과 TV-7의 1차 근거(ECDSA/RSA 단계적 폐기 일정). 초기 공개 초안(2024-11-12, https://doi.org/10.6028/NIST.IR.8547.ipd)도 확인했으며, 인용 시 **final(2026-10)을 쓰고 초안 인용은 피할 것**.

**[6]** National Institute of Standards and Technology. (in development). *FIPS 206: FN-DSA (Falcon)* — 상태: 2026-04 기준 Initial Public Draft 미공개(행정 승인 절차). NIST PQC 표준화 페이지: https://csrc.nist.gov/projects/post-quantum-cryptography/post-quantum-cryptography-standardization
→ 본 논문: `Falcon-512`는 아직 FIPS가 없으므로 §4.2에서 **Falcon 규격 v1.0([7])으로 파라미터를 고정**했음을 명시해야 한다. "FIPS 206(FN-DSA) 초안"을 확정 표준처럼 인용하면 안 된다(브리프 L7의 `TO-VERIFY` 항목).

**[7]** Fouque, P.-A., Hoffstein, J., Kirchner, P., Lyubashevsky, V., Pornin, T., Prest, T., Ricosset, T., Seiler, G., Whyte, W., & Zhang, Z. (2018). *Falcon: Fast-Fourier Lattice-based Compact Signatures over NTRU — Specifications v1.0*. https://www.falcon-sign.info/
→ 본 논문: `Falcon-512`의 pk 897 B / sig 666 B(압축 인코딩)와, 서명 시 부동소수 가우시안 샘플링이 필요하다는 특성이 RQ2 지연 측정의 백엔드 혼입(§8 threats, `native` vs `python`) 한계와 직접 연결된다.

**[8]** Ducas, L., Kiltz, E., Lepoint, T., Lyubashevsky, V., Schwabe, P., Seiler, G., & Stehlé, D. (2018). CRYSTALS-Dilithium: A Lattice-Based Digital Signature Scheme. *IACR Transactions on Cryptographic Hardware and Embedded Systems*, 2018(1), 238–268. https://doi.org/10.46586/tches.v2018.i1.238-268 (ePrint 2017/633)
→ 본 논문: `ML-DSA`의 원 설계 논문. keygen/sign/verify 지연 비교(RQ2)에서 "표준 규격의 참조 구현"과 "측정용 백엔드"를 구분해 서술할 때 근거가 된다.

---

## 2. HTTP·TLS 전송 계층의 PQC 크기 병목

**[9]** Fielding, R., Nottingham, M., & Reschke, J. (Eds.). (2022). *RFC 9110: HTTP Semantics*. IETF, 2022-06. https://www.rfc-editor.org/rfc/rfc9110
→ 본 논문: `402 Payment Required`와 헤더 필드 의미의 표준 근거(TV-2). x402가 이 상태 코드를 결제 신호로 전용한다는 서술의 토대.

**[10]** Rescorla, E. (2018). *RFC 8446: The Transport Layer Security (TLS) Protocol Version 1.3*. IETF, 2018-08. https://www.rfc-editor.org/rfc/rfc8446
→ 본 논문: PQC 인증서·서명이 TLS 1.3 핸드셰이크 메시지에 실려 전송될 때의 크기·왕복 비용을 논할 때의 규격 기준(§Discussion 전송 계층 확장).

**[11]** Paquin, C., Stebila, D., & Tamvada, G. (2020). Benchmarking Post-Quantum Cryptography in TLS. In *Post-Quantum Cryptography (PQCrypto 2020)*, LNCS 12100, 72–91. Springer. https://doi.org/10.1007/978-3-030-44223-1_5
→ 본 논문: "패킷 손실 3–5% 이상에서 여러 패킷으로 분할되는 PQ 서명이 지연에 유의미한 영향을 준다"는 결과가, 본 논문이 로컬 EVM 지연만 재고 네트워크 변동성을 배제했다는 §8 한계(외적 타당성)를 보완 설명하는 인용점이다.

**[12]** Sikeridis, D., Kampanakis, P., & Devetsikiotis, M. (2020). Post-Quantum Authentication in TLS 1.3: A Performance Study. In *Proceedings of the 2020 Network and Distributed System Security Symposium (NDSS 2020)*. https://doi.org/10.14722/ndss.2020.24203
→ 본 논문: "서명·인증서 체인 크기가 핸드셰이크 시간을 지배하며, 체인에 서로 다른 PQ 서명을 섞으면 25–33% 단축"이라는 결과가, 본 논문의 '크기 → 지연·비용' 인과 구조(RQ1→RQ2)와 같은 방향의 선행 근거다.

**[13]** nginx. *Module ngx_http_core_module — `large_client_header_buffers`*. https://nginx.org/en/docs/http/ngx_http_core_module.html#large_client_header_buffers
→ 본 논문: 기본값 `large_client_header_buffers 4 8k;`(단일 헤더 8,192 B)가 §3.2·§5.5와 TV-8의 8 KB 경계 근거다. "설정된 실험 한계일 뿐 다른 프록시는 다른 값을 쓴다"는 §8 한계 7번과 짝을 이룬다.

**[14]** Node.js. *CLI options — `--max-http-header-size`*. https://nodejs.org/api/cli.html#--max-http-header-sizesize
→ 본 논문: 기본 16 KiB(v13.13.0에서 8 KiB→16 KiB로 변경)라는 두 번째 인프라 경계값. §3.2에서 `H_limit`을 단일 값이 아니라 **8 KB/16 KB 병기**하는 근거.

---

## 3. 이더리움 결제·가스 규격 (EIP/ERC)

**[15]** Ethereum Improvement Proposals. *ERC-3009: Transfer With Authorization* (Draft, created 2020-09-28). https://eips.ethereum.org/EIPS/eip-3009
→ 본 논문: x402 `exact` 스킴이 쓰는 `transferWithAuthorization`의 정의. `v, r, s` + `ecrecover` 전제가 RQ5(D1~D3 대안) 전체의 출발점이다(TV-3).

**[16]** Ethereum Improvement Proposals. *EIP-712: Typed structured data hashing and signing* (Final, created 2017-09-12). https://eips.ethereum.org/EIPS/eip-712
→ 본 논문: 승인 payload의 도메인 분리·타입 해시 구조. PQC로 바꿀 때 "무엇에 서명하는가"는 유지되고 "어떤 알고리즘으로 검증하는가"만 바뀐다는 §4.3 논리의 근거.

**[17]** Ethereum Improvement Proposals. *ERC-1271: Standard Signature Validation Method for Contracts* (Final, created 2018-07-25). https://eips.ethereum.org/EIPS/eip-1271
→ 본 논문: D2(EIP-1271 스마트 계정) 경로의 표준 근거. 다만 **USDC 등 기존 토큰이 ERC-1271 승인자를 실제로 인정하는지는 이 문서로 확정되지 않는다**(TV-6 잔존, 아래 "남은 TO-VERIFY" 참조).

**[18]** Ethereum Improvement Proposals. *EIP-4844: Shard Blob Transactions* (Final, created 2022-02-25). https://eips.ethereum.org/EIPS/eip-4844
→ 본 논문: §4.4 배치 커밋과 V3의 대안 축. 대량 leaf를 calldata 대신 blob으로 옮기는 설계([26] Sie의 DR-B)를 인용할 때의 규격 근거.

**[19]** Ethereum Improvement Proposals. *EIP-7623: Increase calldata cost* (Final, created 2024-02-13). https://eips.ethereum.org/EIPS/eip-7623
→ 본 논문: §3.3 `g_byte`와 TV-5의 핵심. `tx.gasUsed = 21,000 + max(4T + E, 10T)` 구조상 **calldata가 많은 PQC 트랜잭션은 검증 gas가 사실상 무료가 되는 floor 구간**에 들어간다. 이 점을 §5 가스 해석에서 명시하지 않으면 심사에서 지적받는다.

**[20]** Ethereum Improvement Proposals. *EIP-7825: Transaction Gas Limit Cap* (Final, created 2024-11-23). https://eips.ethereum.org/EIPS/eip-7825
→ 본 논문: 트랜잭션당 상한 16,777,216 gas(2^24). V1(온체인 직접 검증)과 배치 N 상한을 계산할 때의 제약이며, [26] Sie의 "max records/tx" 표와 같은 계산 축이다.

**[21]** Ethereum Improvement Proposals. *EIP-7976: Increase Calldata Floor Cost* (Last Call, created 2025-06-18). https://eips.ethereum.org/EIPS/eip-7976
→ 본 논문: Glamsterdam에서 floor를 64 gas/byte로 올리는 예정안. §Discussion/Future work에서 "floor가 오르면 PQC 배치 설계의 우위가 어떻게 바뀌는가"를 민감도로 제시할 근거. **Last Call 상태이므로 확정 표준처럼 쓰지 말 것.**

**[22]** Ethereum Improvement Proposals. *EIP-8051: Precompile for ML-DSA signature verification* (Draft, created 2025-10-15). https://eips.ethereum.org/EIPS/eip-8051
→ 본 논문: V4 반사실 시나리오의 실제 제안가. ML-DSA-44 검증 4,500 gas(확장 공개키 20,512 B 사용), FIPS 준수판과 Keccak 기반 `ML-DSA-ETH` 변형을 함께 제안한다. **Draft이며 어떤 업그레이드에도 예정되지 않았다**는 상태를 명시할 것.

**[23]** Ethereum Improvement Proposals. *EIP-8052: Precompile for Falcon support* (Draft, created 2025-10-17). https://eips.ethereum.org/EIPS/eip-8052
→ 본 논문: Falcon-512 검증 프리컴파일 제안(가격 3,000 gas, 해시-투-포인트 1,000 + 코어 2,000으로 분할하는 변형 포함). V4에서 Falcon 열의 가정값 근거.

**[24]** Ethereum Improvement Proposals. *EIP-8355: Precompiles for ML-DSA Verification* (Draft, created 2026-07-30). https://eips.ethereum.org/EIPS/eip-8355
→ 본 논문: 가장 최근 ML-DSA 프리컴파일 제안. 파라미터 세트별 6,500 / 9,000 / 13,500 gas(메시지 워드당 6 gas 추가), 표준 FIPS 204 인코딩을 그대로 받는다. [26] Sie가 실측 기준으로 채택한 제안이라 V4 가정을 이 값으로 맞추는 편이 최신이다.

**[25]** Ethereum Improvement Proposals. *EIP-7619: Precompile Falcon512 generic verifier* (Draft, created 2023-07-03). https://eips.ethereum.org/EIPS/eip-7619
→ 본 논문: 가장 이른 Falcon 프리컴파일 제안(2023). 3년 넘게 Draft로 남아 있다는 사실 자체가 "프로토콜 변경 없이 PQC를 얹어야 한다"는 §1.1 문제 설정의 근거가 된다.

---

## 4. 온체인 PQC 서명 검증 실측 (본 논문과 가장 가까운 비교군)

**[26]** Sie, M.-F. (2026). *Post-Quantum Authentication of IoT Data on Ethereum: Signatures, the Calldata Floor, and Device-Signed Merkle Roots*. arXiv:2611.08108 (2026-11-12). https://arxiv.org/abs/2611.08108
→ 본 논문: **V1 가스의 가장 근접한 실측 비교점이며, 본 논문과 겹치는 부분을 가장 정직하게 밝혀야 하는 문헌.** Table 4 실측: ML-DSA-44 Solidity 1,192,929 gas(최적화 branch, KAT) / 8,128,360 gas(main branch), Falcon-512 Solidity 4,818,843(NIST 준수) / 1,547,336(EVM 친화). Table 5: EIP-8355 프리컴파일 가정 시 ML-DSA-44 record 112,490 gas(ECDSA의 8.7배, floor가 지배). 결론은 "EIP-7623 하에서 가격을 정하는 것은 검증이 아니라 서명·키 바이트"이며, 이는 본 논문 RQ3의 해석과 같은 방향이다. **차이:** IoT 레코드 앵커링·디바이스 서명 Merkle root가 대상이고 x402 결제 왕복(헤더·facilitator·경제성)은 다루지 않는다 → 본 논문의 차별화 문장에 그대로 쓸 수 있다.

**[27]** Virani, A. (2026). *PQSigAbstract: A Modular Post-Quantum Signature Verification Architecture for Ethereum* (v1.0). Zenodo, 2026-06-02. https://doi.org/10.5281/zenodo.20506933
→ 본 논문: Table 2(evmone 0.12, Solidity 0.8.24) 실측: ML-DSA-44 compute 1,780,000–1,840,000 gas(ECDSA의 307배, calldata 59,712 별도), Falcon-512 965,000–990,000(165배), SLH-DSA-128f 349,000–621,000(104배), 프리컴파일 투영 시 18–40배. 2단계 검증(사전 검증 + commitment 결속) 구조는 본 논문 D3(커밋먼트 위탁)와 같은 계열이므로 §4.3 비교표에 인용할 것. **주의:** Zenodo 기술보고(워킹페이퍼)이며 동료심사를 거치지 않았다.

**[28]** Kysil, R., Seres, I. A., Kutas, P., & Kelecsényi, N. (2025). *poqeth: Efficient, post-quantum signature verification on Ethereum*. IACR Cryptology ePrint Archive 2025/091; ACM ASIA CCS '25, 327–343. https://doi.org/10.1145/3708821.3736193
→ 본 논문: W-OTS+ 222,114 gas, XMSS 4.36M, SPHINCS+ 11.6M을 EVM에서 실측하고, "낙관적(naysayer) 검증 모드가 가장 저렴하나 신뢰 가정이 추가된다"고 결론낸다 → 본 논문 V2/V3의 **신뢰 vs 가스 교환관계(C4)** 를 선행연구로 인용하는 자리. **주의:** 표준 해시 대신 Keccak을 쓴 구현이라 FIPS 준수 검증기와 gas를 1:1 비교하면 안 된다.

---

## 5. 배치 커밋·낙관적 검증 (V2/V3 구조의 이론 토대)

**[29]** Aguilar-Melchor, C., Albrecht, M. R., Bailleux, T., Bindel, N., Howe, J., Hülsing, A., Joseph, D., & Manzano, M. (2024). Batch Signatures, Revisited. In *Topics in Cryptology — CT-RSA 2024*, LNCS, 163–186. Springer. https://doi.org/10.1007/978-3-031-58868-6_7 (ePrint 2023/492)
→ 본 논문: "비싼 inner 서명 1개 + 메시지별 Merkle 경로"라는 V2/V3 구조의 정식화·안전성 증명. Falcon-512 기준 배치 후 추가 대역폭 **메시지당 82 B**, 처리량 3.2배·중앙 지연 25% 증가라는 수치가 §4.4 배치 설계와 §Discussion의 비용·지연 교환관계에 직접 인용된다.

**[30]** Seres, I. A., Glaeser, N., & Bonneau, J. (2024). Short Paper: Naysayer Proofs. In *Financial Cryptography and Data Security (FC 2024)*, LNCS, 22–32. Springer. https://doi.org/10.1007/978-3-031-78679-2_2 (ePrint 2023/1472)
→ 본 논문: PQ 서명 검증을 온체인에서 낙관적으로 미루고, 이의가 있을 때만 싼 반증(naysayer)으로 무효를 증명하는 구조. D3(커밋먼트 위탁)에 필요한 **이의제기 기간·보증금·사기증명** 설계의 학술 근거로 §4.3 표의 "신뢰 가정" 열을 채운다.

---

## 6. x402·에이전트 결제

**[31]** Coinbase. (2025–2026). *x402 Protocol Specification (v1)* 및 *Transport: HTTP (v2)*. GitHub, `coinbase/x402`.
- v1: https://github.com/coinbase/x402/blob/main/specs/x402-specification-v1.md
- v2 HTTP: https://github.com/coinbase/x402/blob/main/specs/transports-v2/http.md
→ 본 논문: TV-2의 1차 사료. **v1은 `X-PAYMENT` / `X-PAYMENT-RESPONSE`, v2는 `PAYMENT-SIGNATURE` / `PAYMENT-REQUIRED` / `PAYMENT-RESPONSE`로 헤더 이름이 바뀌었다.** 본 원고가 v1 명칭(`X-PAYMENT`)을 쓰고 있으므로, "v1 기준"임을 명시하거나 v2 명칭을 병기해야 한다. 저장소 객체 생성일은 2026-04-02로 표시되지만 커밋 이력에 2025-02-28 커밋이 포함되어 있다(이력 승계 여부는 별도 확인 필요).

**[32]** Li, Z., Wang, Q., & Wang, Z. (2026). *Five Attacks on x402 Agentic Payment Protocol*. arXiv:2605.11781 (2026-05-12). https://arxiv.org/abs/2605.11781
→ 본 논문: L1. x402의 결제 워크플로 단계별 공격 5종(권한 바인딩·재전송·HTTP 계층)을 로컬체인·Base Sepolia·실엔드포인트에서 재현. **서명 체계 전환 비용·가스·경제성은 다루지 않는다** → 본 논문의 차별화 문장("누가 얼마를 보내는가 vs 무엇이 먼저 무너지는가")의 대조군.

**[33]** Xiang, Y., Perešíni, M., Lei, Y., Li, Y., Zhang, Y., Deppeler, A., Yuen, T. H., Chen, S., Wang, Q., & Stiller, B. (2026). *AgentBank: Banking on Blockchain Agentic Payments*. arXiv:2611.32389 (2026-11-24). https://arxiv.org/abs/2611.32389
→ 본 논문: L3. x402 정산의 실사용 기준선 gas를 제공한다 — 내부 결제 61.4k gas, **EIP-3009 경로 46.6k gas(배치 k=50에서 40.0k)**, ERC-20 34.8k, 정책 동등 UserOperation 72.9k. 본 논문 V0(ECDSA 기준선)의 50,000 gas 가정을 이 수치로 대체·교차검증할 수 있다.

**[34]** Chen, Z., Hsieh, E., & Fu, V. (2026). *Agent Money Benchmark: Can AI Agents Be Trusted to Spend Money?* arXiv:2611.28610 (2026-11-21). https://arxiv.org/abs/2611.28610
→ 본 논문: L2. 12개 모델·80개 결제 과업에서 실패 175/960, 그중 중복 결제·상위가 청구가 사기 이벤트의 79.4%. "승인 서명 계층의 비용"을 다루는 본 논문과 상보적이며, 서론에서 "에이전트 지출 안전성 연구는 많지만 서명 체계 비용은 비어 있다"는 근거로 쓴다.

**[35]** x402spendguard. (2026). *x402-spendguard — a spend firewall for AI agents that pay via x402*. GitHub, `x402spendguard/x402-spendguard` (저장소 생성 2026-07-10). https://github.com/x402spendguard/x402-spendguard
→ 본 논문: L4. 서명 **전에** 금액·수취인·`validBefore`를 챌린지와 대조해 막는 기준 구현. 본 논문이 "수취인·금액 통제는 이미 구현체가 있고, 본 연구는 그 위의 서명 체계 비용을 잰다"고 위치를 잡는 근거.

**[39]** Wang, Q., Yang, Y., Chen, Y., Ji, S., & Payer, M. (2026). *When HTTP 402 Meets the Blockchain: Risks on Emerging x402 Payments*. In *35th USENIX Security Symposium (USENIX Security 26)*, 653–672. USENIX Association. https://www.usenix.org/conference/usenixsecurity26/presentation/wang-qinying
→ 본 논문: 15개 facilitator의 authorization correctness·execution safety와 x402 공격면을 실증한 동료심사 연구. 본 연구는 그 운영 보안 결과를 재현한다고 주장하지 않고, 보안·정확성 연구와 PQ 서명 전환 비용 연구를 분리해 위치시킨다. 공식 페이지의 BibTeX와 artifact appendix를 대조했다.

---

## 7. 마이크로페이먼트 경제성

**[36]** Odlyzko, A. (2003). The Case Against Micropayments. In *Financial Cryptography (FC 2003)*, LNCS 2742, 77–83. Springer. https://doi.org/10.1007/978-3-540-45126-6_6
→ 본 논문: 초소액 결제가 기술적으로 가능해도 채택이 지연되는 비기술적 이유(번들링, 정액제 선호, 인지 비용)를 정리한 고전. 본 논문이 그중 **"건당 정산비 > 결제액"이라는 기술·경제적 장벽만** SVR로 계량화한다는 범위 설정(§1.2 정직한 서술)에 인용.

---

## 8. 이더리움 PQC 전환 논의 (프로토콜·계정 추상화)

**[37]** WizardOfMenlo. (2024-12-19). *Tasklist for post-quantum ETH*. Ethereum Research. https://ethresear.ch/t/tasklist-for-post-quantum-eth/21296
→ 본 논문: L6. 이더리움 PQC 전환 작업 목록(트랜잭션 서명, 합의, "새 키·서명은 더 많은 공간을 차지한다")을 커뮤니티 차원에서 정리한 글. 프리컴파일이 없는 동안 계정 추상화로 우회한다는 본 논문의 전제와 일치.

**[38]** asanso (Nomadu27). (2025-02-18). *The road to Post-Quantum Ethereum transaction is paved with Account Abstraction (AA)*. Ethereum Research. https://ethresear.ch/t/the-road-to-post-quantum-ethereum-transaction-is-paved-with-account-abstraction-aa/21783
→ 본 논문: D2(EIP-1271/ERC-4337 스마트 계정) 경로의 실무 근거. **Falcon은 공개키 복원이 없어 `ecrecover`를 쓸 수 없고 공개키를 저장·등록해야 한다**는 점, 그리고 번들러 트랜잭션은 여전히 ECDSA로 서명된다는 잔존 위험이 본 논문 §4.3 "신뢰 가정" 열을 채운다.

## 9. 블록체인 PQ 서명 비교

**[40]** Mikhaiel, A., & Ghadafi, E. (2026). *Evaluating Post-Quantum and Hybrid Signatures for Blockchains: Performance, Storage and Ledger Growth*. arXiv:2611.34229. https://arxiv.org/abs/2611.34229
→ 본 논문: 13개 PQ/hybrid 구성의 서명·검증·저장·원장 증가를 비교한 최신 preprint. 블록체인 일반 비용·ledger growth를 다루지만 x402 HTTP, facilitator, Solidity KAT verifier gas는 측정하지 않으므로 본 연구와 직접 수치를 합치지 않는다.

---

## 10. 브리프 대비 검증 결과 (정정·미확인 사항)

### 10.1 브리프가 "이미 확인된 1차 문헌"으로 준 5건의 재확인 결과

| # | 브리프 기재 | 재확인 결과 |
|---|---|---|
| 1 | FIPS 204, DOI 10.6028/NIST.FIPS.204 | **일치.** 2024-08-13 게재. |
| 2 | Sie (2026), arXiv:2611.08108, "ML-DSA-44 1.19M~8.13M, Falcon-512 4.82M" | **일치.** Table 4: 1,192,929 / 8,128,360 gas(ML-DSA-44), 4,818,843 gas(Falcon-512 NIST 준수). |
| 3 | Virani (2026), Zenodo 20506933, "ML-DSA-44 ~1.84M, Falcon-512 ~990K" | **일치.** Table 2: 1,780,000–1,840,000 / 965,000–990,000 gas. |
| 4 | "Ilesik, R. et al. (2025). poqeth, ePrint 2025/091" | **저자 오기.** 실제 저자는 **Kysil, R., Seres, I. A., Kutas, P., & Kelecsényi, N.** 이며 ASIA CCS '25, pp. 327–343에 게재(DOI 10.1145/3708821.3736193). 목록에는 정정해 수록([28]). |
| 5 | Li, Wang, Wang (2026), arXiv:2605.11781 | **일치.** 2026-05-12, Zelin Li·Qin Wang·Zhipeng Wang. |

### 10.2 브리프 후보 중 실제로 확인되지 않은 것

- **EIP-7592: 존재하지 않는다.** `eips.ethereum.org/EIPS/eip-7592`가 404이며 EIP 저장소에도 해당 번호 문서가 없다. 인용 금지.
- **EIP-7951: 존재하지만 PQC가 아니다.** *Precompile for secp256r1 Curve Support*(Final, 2025-05-27, Osaka 포함)로, P-256 ECDSA 검증(6,900 gas)이다. 브리프가 PQC 프리컴파일 후보로 묶어 둔 것은 분류 오류이므로, 인용한다면 "PQC가 아닌 신규 곡선 프리컴파일의 선례"로만 쓸 것.
- **PQC 프리컴파일 후보 중 실재 확인: EIP-7619(Draft, 2023) · EIP-8051(Draft, 2025) · EIP-8052(Draft, 2025) · EIP-8355(Draft, 2026).** 넷 모두 **Draft이며 어떤 업그레이드에도 예정되지 않았다**(2026-12-05 기준). 따라서 본 논문 V4는 반사실 가정으로만 유지해야 한다.
- **"x402 Agent Safety Bench"**: arXiv 논문이 아니라 Hugging Face/Fizzl의 공개 벤치마크(`https://fizzl.eu/bench/`, `x402Fizzl/x402-agent-safety-bench`)다. 동료심사 문헌으로 인용하려면 [34] AMB(arXiv:2611.28610)를 쓰고, 벤치마크는 각주·URL로 처리할 것.

### 10.3 남은 `TO-VERIFY` (이번 조사 범위에서 확정하지 못한 것)

- **TV-3 `ecrecover` 3,000 gas**: 규격 문서가 아니라 EVM 규칙이다. [26] Table 4와 [27] §3.2( `G_ECDSA = G_precompile = 3,000 gas`)로 교차 확인했으나, 1차 사료는 클라이언트 구현(EIP-2929/가스 스케줄)이다. 인용 시 [26]/[27]을 함께 달 것.
- **TV-6 USDC의 ERC-1271 지원 여부**: 토큰 컨트랙트 원문을 열지 않았다. D2 표의 "USDC 미지원" 단정은 근거가 없으므로 **"확인되지 않음"으로 완화**하거나 컨트랙트 소스를 직접 대조해야 한다.
- **TV-9 파이썬 PQC 패키지·Windows 휠**: 이번 범위 밖(PyPI 미확인).
- **TV-2 x402 헤더 명칭**: v1/v2 차이는 확인했으나, 원고가 어느 버전을 기준으로 삼는지는 저자 결정 사항이다.
- **Falcon-512 서명 크기**: [7] 규격과 [26] Table 1은 666 B(압축)로 일치하나, [26] 본문 2.1절은 656 B라고 적는다(변형 인코딩으로 보임). 인용은 Table 1/규격 값인 **666 B**로 통일할 것.
