# x402 초소액 결제의 양자내성 서명·가스·지연 병목

## 결론 먼저

현재 실측에서 가장 먼저 무너진 것은 온체인 검증이 아니라 **HTTP 헤더
전송**이다. `size_table.csv`에서 `X-PAYMENT` 헤더는 ECDSA-secp256k1
577 B, ML-DSA-44 7,033 B, ML-DSA-65 9,745 B, Falcon-512 3,157 B,
Hybrid 9,917 B였다. 측정 한계 8,192 B를 넘은 것은 ML-DSA-65와 Hybrid다.

HTTP 402 왕복에서도 ML-DSA-65 헤더 경로는 1,000회 중 성공 0회, 헤더
초과 1,000회였다. 같은 체계의 본문 경로는 1,000회 중 1,000회 성공했다.
Hybrid도 헤더는 0/1,000, 본문은 1,000/1,000이었다.

다만 이 저장소는 Solidity ML-DSA/Falcon 검증기를 구현하지 않았다. 따라서
V1 gas 결과는 실제 PQC 검증 gas가 아니라 `proxy_workload`다. 이 결과로
“ML-DSA 검증은 얼마 gas”라고 주장할 수 없다. V2와 V3는 오프체인 검증
이후의 leaf·Merkle commitment 경계를 실측한 것이다.

## 연구 범위와 근거

이 요약의 숫자는 다음 artifacts에서만 복사했다.

| 내용 | 근거 파일 | 생성 경로 |
|---|---|---|
| 서명·키·헤더·calldata 크기 | `paper/artifacts/size_table.csv` | `benchmarks/size_table.py` |
| keygen/sign/verify 지연 | `paper/artifacts/microbench.csv` | `benchmarks/pqc_bench.py` |
| HTTP 402 왕복 | `paper/artifacts/http402.csv` | `simulator/m2_runner.py` |
| V0–V3 gas | `paper/artifacts/gas_table.csv` | `simulator/m2_runner.py` |
| 비용·SVR·손익분기 | `paper/artifacts/economics.csv`, `break_even.csv` | `simulator/runner.py` |
| 지연 통합표·가설·V4 | `latency.csv`, `hypotheses.json`, `v4_assumptions.json` | `simulator/runner.py` |

표의 원본 CSV가 최종 근거이며, 아래 요약값은 해당 행을 그대로 옮긴
것이다.

## 핵심 실측 결과

### 전송 크기

| 체계 | 백엔드 | 서명 B | 공개키 B | 헤더 B | calldata B | 8,192 B 초과 |
|---|---:|---:|---:|---:|---:|---:|
| ECDSA-secp256k1 | python | 65 | 33 | 577 | 292 | 아니오 |
| ML-DSA-44 | python | 2,420 | 1,312 | 7,033 | 4,068 | 아니오 |
| ML-DSA-65 | python | 3,309 | 1,952 | 9,745 | 5,604 | 예 |
| Falcon-512 | native | 655 | 897 | 3,157 | 1,924 | 아니오 |
| Hybrid | python | 3,374 | 1,985 | 9,917 | 5,732 | 예 |

Falcon 서명 크기는 고정값으로 쓰지 않았다. 실측 평균은 655.036 B,
p50은 655 B, p95는 659 B, 최대는 663 B였다.

### HTTP 402 왕복

모든 HTTP 조합은 1,000회였고, 성공률·헤더 초과율의 구간은
`http402.csv`의 Wilson 95% CI를 사용했다.

| 체계 | 전송 | 성공 | 헤더 초과 | p50 µs | p95 µs |
|---|---|---:|---:|---:|---:|
| ECDSA-secp256k1 | body | 1,000/1,000 | 0/1,000 | 7,430.950000 | 31,714.025000 |
| ECDSA-secp256k1 | header | 1,000/1,000 | 0/1,000 | 7,811.700000 | 31,854.360000 |
| ML-DSA-44 | body | 1,000/1,000 | 0/1,000 | 8,358.950000 | 32,251.725000 |
| ML-DSA-44 | header | 1,000/1,000 | 0/1,000 | 9,204.850000 | 30,290.140000 |
| ML-DSA-65 | body | 1,000/1,000 | 0/1,000 | 12,330.600000 | 33,901.610000 |
| ML-DSA-65 | header | 0/1,000 | 1,000/1,000 | 1,785.950000 | 3,692.070000 |
| ML-DSA-65 | header-fallback | 1,000/1,000 | 1,000/1,000 | 13,277.850000 | 35,912.090000 |
| Falcon-512 | body | 1,000/1,000 | 0/1,000 | 1,915.350000 | 4,380.940000 |
| Falcon-512 | header | 1,000/1,000 | 0/1,000 | 1,800.300000 | 14,186.185000 |
| Hybrid | body | 1,000/1,000 | 0/1,000 | 18,306.800000 | 42,843.650000 |
| Hybrid | header | 0/1,000 | 1,000/1,000 | 1,829.350000 | 4,812.300000 |
| Hybrid | header-fallback | 1,000/1,000 | 1,000/1,000 | 21,152.650000 | 45,625.965000 |

Falcon의 HTTP 지연은 `native`, ML-DSA와 Hybrid는 `python` 백엔드다.
따라서 백엔드가 다른 행의 지연을 알고리즘 우열로 비교하지 않았다.

### 서명 연산 지연

`microbench.csv`의 주요 p50/p95는 다음과 같다. 모든 행의 표본 수는
1,000이다.

| 체계 | 연산 | 백엔드 | 평균 µs | 표준편차 µs | p50 µs | p95 µs |
|---|---|---|---:|---:|---:|---:|
| ECDSA-secp256k1 | keygen | python | 1,561.213500 | 268.683291 | 1,469.200000 | 2,164.250000 |
| ECDSA-secp256k1 | sign | python | 3,601.169200 | 817.985173 | 3,279.950000 | 5,151.075000 |
| ECDSA-secp256k1 | verify | python | 5,531.171300 | 1,191.476877 | 4,993.200000 | 8,058.935000 |
| ML-DSA-44 | sign | python | 27,686.721100 | 18,319.752580 | 22,137.750000 | 65,235.485000 |
| ML-DSA-44 | verify | python | 5,488.228400 | 1,324.681494 | 4,842.750000 | 8,251.355000 |
| ML-DSA-65 | sign | python | 47,900.548600 | 35,444.448106 | 35,989.500000 | 117,966.520000 |
| ML-DSA-65 | verify | python | 8,577.920800 | 1,667.883639 | 7,838.500000 | 11,842.150000 |
| Falcon-512 | sign | native | 4,453.150700 | 1,105.746218 | 3,968.600000 | 6,874.210000 |
| Falcon-512 | verify | native | 40.676900 | 19.984755 | 36.200000 | 66.025000 |
| Hybrid | sign | python | 54,259.636300 | 36,058.798403 | 43,498.400000 | 126,528.350000 |
| Hybrid | verify | python | 15,552.797800 | 2,890.228675 | 14,976.200000 | 21,331.970000 |

Falcon의 `native`와 ML-DSA의 `python`은 구현 백엔드가 다르므로, H4의
지연 부분은 판정 불충분이다. 크기 부분만 비교 가능하다.

## Gas 결과와 한계

| 변형 | 체계 | N | 검증 gas p50 | 정산 gas p50 | calldata B | 모드 |
|---|---|---:|---:|---:|---:|---|
| V0 | ECDSA-secp256k1 | 1 | 26,993 | 107,194 | 356 | ecrecover |
| V1 | ML-DSA-44 | 1 | 69,954 | 69,954 | 4,164 | proxy_workload |
| V1 | ML-DSA-65 | 1 | 89,830 | 89,830 | 5,700 | proxy_workload |
| V1 | Falcon-512 | 1 | 49,757 | 49,757 | 2,020 | proxy_workload |
| V1 | Hybrid | 1 | 92,589 | 92,589 | 5,828 | proxy_workload |
| V2 | ML-DSA-65 | 1 | 0 | 46,097 | 68 | offchain_pqc_leaf |
| V3 | ML-DSA-65 | 10 | 31,080 | 47,045 | 132 | Merkle inclusion |
| V3 | ML-DSA-65 | 50 | 33,700 | 47,057 | 132 | Merkle inclusion |
| V3 | ML-DSA-65 | 100 | 34,950 | 47,033 | 132 | Merkle inclusion |

전체 체계·배치의 p05/p50/p95는 `paper/artifacts/gas_table.csv`에 있다.
V1은 실제 ML-DSA/Falcon 검증기가 아니므로 위 V1 값을 PQC 검증 gas로
읽으면 안 된다.

V2 leaf commitment의 정산 행은 46,097 gas였다. ML-DSA-65 V3의 N=100
배치 gas basis는 81,983 gas이고, `economics.csv`의 유효 건당 gas는
819.83이다. 이는 오프체인 검증과 배치 commitment의 비용 분산을 보여
주지만, facilitator를 신뢰해야 한다는 설계 대가를 없애지는 않는다.

## 경제성·손익분기

주요 모델 조건은 `economics.csv`에 기록된 `p_gas=0.01` gwei,
`P_ETH=$3,000`, `phi=0.01`이다. `$0.10` 결제에서 ML-DSA-65는 다음과
같았다.

| 경로 | N | 비용 USD | SVR | SVR % | 손익분기 USD |
|---|---:|---:|---:|---:|---:|
| V1 proxy_workload | 1 | 0.0026949 | 0.026949 | 2.6949 | 0.26949 |
| V2 leaf | 1 | 0.00138291 | 0.0138291 | 1.38291 | 0.138291 |
| V3 Merkle | 10 | 0.000234375 | 0.00234375 | 0.234375 | 0.0234375 |
| V3 Merkle | 50 | 4.84542e-05 | 0.000484542 | 0.0484542 | 0.00484542 |
| V3 Merkle | 100 | 2.45949e-05 | 0.000245949 | 0.0245949 | 0.00245949 |

V1 행은 proxy workload이므로 이 표의 V1을 실제 PQC verifier 비용으로
해석할 수 없다. V2·V3는 commitment/inclusion 경계의 비용이다.

`break_even.csv`에서 `phi=0.01`, base gas scenario일 때 선택되는 첫
경로는 다음과 같다.

| 체계 | `$0.01` | `$0.10` | `$1` | `$10` |
|---|---|---|---|---|
| ECDSA-secp256k1 | N=50, V0 | N=10, V0 | N=1, V0 | N=1, V0 |
| ML-DSA-44 | N=50, V3 | N=10, V3 | N=1, V2 | N=1, V2 |
| ML-DSA-65 | N=50, V3 | N=10, V3 | N=1, V2 | N=1, V2 |
| Falcon-512 | N=50, V3 | N=10, V3 | N=1, V2 | N=1, V2 |
| Hybrid | N=50, V3 | N=10, V3 | N=1, V2 | N=1, V2 |

이 표의 `$0.01` V3 SVR은 ML-DSA-44, ML-DSA-65, Falcon-512에서
0.00484542, Hybrid에서 0.00484362였다. V3 N=100 gas를 고정한다고
가정한 별도 외삽값은 `$0.01`에서 N=25지만, 이는 측정된 break-even
행을 대체하지 않는다. V0의 N=10/50/100도 `extrapolated=true`인
모델 행이다.

## 가설 판정

`hypotheses.json`의 판정은 다음과 같다.

| 가설 | 판정 | 핵심 근거 |
|---|---|---|
| H1 헤더 병목 | supported | ML-DSA-65 헤더 9,745 B, 한계 8,192 B |
| H2 실제 PQC 검증 gas가 매우 큼 | insufficient | V1은 `proxy_workload`; ratio 3.3278998258807837은 실제 PQC gas 증거가 아님 |
| H3 N=100 배치 완화 | supported | V3/V1 ratio 0.009126461093175999; ML-DSA-65 V3 N=100의 `$0.10` SVR 0.000245949 |
| H4 Falcon이 지연·크기 모두 유리 | `supported_bytes_insufficient_latency` | Falcon 서명 655 B, ML-DSA-65 3,309 B; 백엔드가 다름 |
| H5 헤더 실패·본문 우회 성공 | supported | ML-DSA-65 헤더 초과 1,000회, 본문 성공 1,000회 |

H2와 H4를 억지로 긍정 판정하지 않은 것이 이 연구의 핵심 정직성이다.

## V4 프리컴파일 가정

V4는 `v4_assumptions.json`에서 `assumption_not_measurement`로 표시되어
있다. `p_gas=0.01` gwei, `P_ETH=$3,000`, `phi=0.01`에서 `$0.01`
결제의 가정 결과는 다음과 같다.

| 가정 precompile gas | 비용 USD | SVR | 손익분기 USD |
|---:|---:|---:|---:|
| 3,000 | 9e-05 | 0.009 | 0.009 |
| 10,000 | 0.0003 | 0.03 | 0.03 |
| 100,000 | 0.003 | 0.3 | 0.3 |
| 1,000,000 | 0.03 | 3 | 3 |

이는 존재하지 않는 프리컴파일의 실측값이 아니라, 향후 프리컴파일이
도입되었을 때 비교할 민감도 입력이다.

## 의사결정 시사점

- ML-DSA-65와 Hybrid는 현재 측정된 헤더 한계를 넘으므로 body 또는
  명시적 fallback transport가 필요하다.
- V1의 실제 PQC gas는 아직 미측정이다. Solidity 자체 암호 구현으로
  숫자를 채우지 않고, 검증된 구현이 생길 때 다시 측정해야 한다.
- V2/V3는 온체인 gas를 줄이는 대신 facilitator 신뢰·감사·이의제기
  설계가 필요하다.
- `$0.01`과 `phi=0.01`에서 현재 측정된 commitment 경로는 N=50 V3가
  첫 측정 만족점이다. N=25는 N=100 gas 고정 외삽일 뿐이다.
- Falcon과 ML-DSA의 지연 우열은 현재 백엔드 차이 때문에 결론 내릴 수
  없다. 크기 비교만 현재 결과로 말할 수 있다.

## 한계와 미실행 항목

1. V1은 실제 ML-DSA/Falcon/hybrid verifier가 아니라 proxy workload다.
2. Falcon은 native, ML-DSA는 python이므로 지연의 직접 비교는 금지한다.
3. V0의 N>1 economics는 측정이 아니라 `extrapolated`다.
4. V4는 전부 assumption이며 측정값이 아니다.
5. Anvil local EVM은 public chain의 확정 지연과 L2 data fee를 측정하지
   않는다.
6. 모든 요청·원장·토큰은 합성 데이터이며 실계정·실자금·개인정보를
   사용하지 않는다.
7. 외부 문헌과 표준 서지정보는 `PLAN.md` Appendix A의 `TO-VERIFY` 항목을
   원문 대조하기 전까지 확정하지 않는다.
