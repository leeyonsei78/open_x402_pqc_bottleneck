# x402 초소액 결제의 양자내성 서명·가스·지연 병목

## 결론 먼저

현재 실측에서 가장 먼저 무너진 것은 온체인 검증이 아니라 **HTTP 헤더
전송**이다. `size_table.csv`에서 x402 **v1 형식의** `X-PAYMENT` 헤더는
ECDSA-secp256k1
577 B, ML-DSA-44 7,033 B, ML-DSA-65 9,745 B, Falcon-512 3,157 B,
Hybrid 9,917 B였다. 측정 한계 8,192 B를 넘은 것은 ML-DSA-65와 Hybrid다.

HTTP 402 왕복에서도 ML-DSA-65 헤더 경로는 1,000회 중 성공 0회, 헤더
초과 1,000회였다. 같은 체계의 본문 경로는 1,000회 중 1,000회 성공했다.
Hybrid도 헤더는 0/1,000, 본문은 1,000/1,000이었다.

이 원고의 HTTP 수치는 x402 v1의 `X-PAYMENT`/
`X-PAYMENT-RESPONSE` 명칭을 사용한 실험이다. 공식 x402 HTTP v2는
`PAYMENT-SIGNATURE`/`PAYMENT-REQUIRED`/`PAYMENT-RESPONSE`로 명칭이
바뀌었으므로 [31], 아래 결과를 v2 상호운용성 실측으로 확대 해석하지
않는다. `402 Payment Required`와 HTTP 필드 의미의 일반 근거는 [9]다.

직접 검증 경계도 별도로 측정했다. 유효 KAT 3개와 message·signature·
public-key 변조 음성 테스트 3개(각각 첫 바이트 1개를 뒤집어 challenge/
commitment 비교 경로를 확인)를 통과한 외부 구현 포트에서
ML-DSA-44 검증 호출은 8,330,558 gas, 독립 VeriPQ ML-DSA-65 포트는
31,050,059 gas, Falcon-512는 3,896,364 gas였다. ML-DSA-65 포트는
추가로 `ml_dsa_65_verify.json`의 ACVP 벡터 15개를 `expected` 플래그와
대조(유효 3개 수락, 음성 12개 거부)해 hint·z-norm·commitment 거부 경로를
확인한다. 별도 경계 테스트 스위트(6개 테스트, 48개 경계 검사)는 길이·
`ctx > 255` 거부, 최대 허용 길이 `ctx = 255`의 유효 서명 수락(4인자 API)과
`ctx = 256` 거부, 3인자(빈 context) API, 내부 `verifyInternal`·`verifyCore`
진입점, 서명·공개키·메시지의 trailing byte 거부, 비정규 hint 인코딩과
범위를 벗어난 z 계수 거부, 첫 바이트 밖 변조 거부까지 확인한다. `ctx =
255`와 빈 context 유효 벡터 2개는 외부 ML-DSA-65 참조 구현(`cryptography`
50.0.2)으로 서명해 `ml_dsa_65_boundary_vectors.json`에 고정했고, 기존
15개 벡터 파일과 가스 측정용 테스트 컨트랙트는 변경하지 않아 보고된 가스
값이 그대로 재현된다. 이 gas 수치는 인라인된 internal
library 호출의 인메모리 검증 연산량으로, 거래 기본 비용·공개키/서명 calldata
비용·외부 호출 오버헤드를 제외하므로 온체인 검증 거래의 하한값이다. 또한
감사 완료·표준화·운영 준비가 된 검증기의 보편적 수치는 아니다. 경제성 표의 V1은 여전히
`proxy_workload`이고, 직접 검증의 경제성은 `V1-direct` 별도 행으로
V0의 비검증 정산 꼬리를 더해 모델링했다. V2와 V3는 오프체인 검증 이후의
leaf·Merkle commitment 경계를 실측한 것이다.

ML-DSA-65 유효 벡터 0·4·6을 같은 `gasleft` 경계에서 따로 재면
각각 31,050,059·29,081,997·28,537,768 gas였다. 평균은
29,556,608.00, 모집단 표준편차는 1,079,148.81, p50은 29,081,997
gas다. 이는 반복 실행의 신뢰구간이 아니라 KAT 입력별 편차를 보여 주는
robustness 측정이다. 벡터 0의 31,050,059 gas는 calldata·거래 오버헤드를
넣기 전에도 EIP-7825 [20]의 트랜잭션당 상한 16,777,216 gas(2^24)를
넘으므로, 그 규칙 아래에서는 이 직접 경로를 단일 메인넷 트랜잭션으로
제출할 수 없다.

## 연구 범위와 근거

이 요약의 저장소 실측 숫자는 다음 artifacts에서만 복사했다. 외부
문헌의 수치는 아래에서 문헌 보고값으로 명시하고 저장소 실측과 섞지
않았다.

| 내용 | 근거 파일 | 생성 경로 |
|---|---|---|
| 서명·키·헤더·calldata 크기 | `paper/artifacts/size_table.csv` | `benchmarks/size_table.py` |
| keygen/sign/verify 지연 | `paper/artifacts/microbench.csv` | `benchmarks/pqc_bench.py` |
| Python seed 반복 | `microbench_replication_seed7.csv`, `microbench_replication_seed123.csv` | `benchmarks/pqc_bench.py` |
| 동일 C native 지연 | `paper/artifacts/microbench_native.csv` | `benchmarks/microbench_native.py` |
| 동일 C native 반복 | `microbench_native_replication2.csv` | `benchmarks/microbench_native.py` |
| HTTP 402 왕복 | `paper/artifacts/http402.csv` | `simulator/m2_runner.py` |
| 실제 FastAPI/Node HTTP | `paper/artifacts/http402_live.csv` | `benchmarks/http402_live.py` |
| Nginx proxy 민감도 | `paper/artifacts/http402_proxy_sensitivity.csv` | `benchmarks/http402_proxy.py` |
| Nginx 경계 반복 | `http402_proxy_sensitivity_seed7.csv`, `http402_proxy_sensitivity_seed123.csv` | `benchmarks/http402_proxy.py` |
| V0–V3 gas | `paper/artifacts/gas_table.csv` | `simulator/m2_runner.py` |
| KAT 기반 PQC 검증 gas | `paper/artifacts/pqc_gas_real.csv` | `benchmarks/pqc_gas_real.py` |
| ML-DSA-65 벡터별 gas robustness | `paper/artifacts/pqc_gas_robustness.json` | `benchmarks/pqc_gas_robustness.py` |
| 검증기 provenance | `paper/artifacts/pqc_verifier_provenance.json` | `benchmarks/pqc_gas_real.py` |
| artifact provenance | `paper/artifacts/artifact_provenance.json` | `paper/scripts/build_artifact_provenance.py` |
| 선행연구 비교표 | `paper/artifacts/related_work_matrix.csv` | `paper/scripts/related_work_matrix.py` |
| evidence 정합성 audit | 커밋 파일·측정 재생성 없음 | `paper/scripts/audit_artifacts.py` |
| 비용·SVR·손익분기 | `paper/artifacts/economics.csv`, `break_even.csv` | `simulator/runner.py` |
| 지연 통합표·가설·V4 | `latency.csv`, `hypotheses.json`, `v4_assumptions.json` | `simulator/runner.py` |
| 심사 위험 반복 분석 | `reviewer_risk_summary.json` | `paper/scripts/reviewer_risk_analysis.py` |

표의 원본 CSV가 최종 근거이며, 아래 요약값은 해당 행을 그대로 옮긴
것이다.

## 검증된 선행연구와 본 연구의 위치

ML-DSA 바이트 기준은 FIPS 204 [1], ECDSA 기준은 FIPS 186-5 [4],
Falcon 파라미터는 Falcon v1.0 [7]에 둔다. 서명 실험 범위에 넣지 않은
SLH-DSA와 ML-KEM은 각각 FIPS 205와 FIPS 203 [2, 3]으로 범위를
구분하고, Dilithium 원 설계 논문은 역사적 배경으로만 [8] 인용한다.
Falcon은 이 원고에서
FIPS 206 확정 표준으로 부르지 않으며, NIST 상태상 FN-DSA/FIPS 206은
개발 중이다 [6]. NIST 전환정책은 최종 IR 8547 [5]을 사용한다. TLS
연구 [10-12]와 nginx/Node 헤더 설정 [13, 14]은 전송 병목의 배경이지
이 로컬 실험의 추가 측정값이 아니다.

정산 경계는 ERC-3009와 EIP-712 [15, 16], 스마트 계정 검증 인터페이스는
ERC-1271 [17]을 따른다. ERC-1271은 특정 토큰 배포가 계약 계정을
승인자로 받아들인다는 증거가 아니므로, 이 요약은 **USDC가 ERC-1271을
지원한다/지원하지 않는다**고 단정하지 않는다. 정확한 USDC 배포·호출
경로의 소스 확인이 필요하며, 본 저장소의 MockUSDC는 그 사실을 증명하지
않는다. EIP-7623·EIP-7825 [19, 20]은 calldata와 transaction gas
해석의 규격 맥락이고, EIP-7976 [21]은 Last Call 제안이다. EIP-4844
blobs [18]는 대량 배치의 후속 설계 맥락으로만 언급한다. PQC
프리컴파일 후보 [22-25]는 모두 Draft이므로 V4의 가정 근거일 뿐
활성화된 검증기를 뜻하지 않는다.

### Sie (2026)와의 가스 대비

Sie [26]는 x402가 아닌 IoT 데이터 인증·Merkle root 앵커링을 측정한
가장 가까운 외부 비교군이다. 문헌 보고값은 다음과 같다. 모두 **외부
결과**이며 이 저장소 artifact의 값이 아니다.

| Sie의 모드 | 체계 | 문헌 보고 gas |
|---|---|---:|
| optimized branch, KAT | ML-DSA-44 | 1,192,929 |
| main branch | ML-DSA-44 | 8,128,360 |
| NIST-compliant Solidity | Falcon-512 | 4,818,843 |
| EVM-friendly variant | Falcon-512 | 1,547,336 |
| EIP-8355 precompile 가정 | ML-DSA-44 record | 112,490 |

따라서 본 저장소 V1의 69,954–92,589 gas는 실제 PQC 검증 gas가 아니라
`proxy_workload` 경계값이다. Sie의 결과를 V1에 덧씌워 “본 저장소가 PQC
검증 gas를 측정했다”고 말할 수 없다. Virani [27]와 `poqeth` [28]도
구현·인코딩·해시 선택에 따라 값이 달라짐을 보여 주므로, 가스 수치는
검증기와 calldata 경계를 함께 적어야 한다.

본 저장소의 직접 KAT 측정은 다음과 같다. ML-DSA-44와 Falcon-512는
ZKNOX 포트, ML-DSA-65는 독립 VeriPQ 포트이며, 모두 검증 호출 내부의
`gasleft` 차이다.

| 체계 | 유효 KAT | 검증 gas | 성격 |
|---|---|---:|---|
| ML-DSA-44 | true (3 vectors) | 8,330,558 | 본 저장소 측정, 외부 구현 포트 |
| ML-DSA-65 | true (3 vectors) | 31,050,059 | 본 저장소 측정, 독립 외부 구현 포트 |
| Falcon-512 | true (3 vectors) | 3,896,364 | 본 저장소 측정, 외부 구현 포트 |

따라서 ML-DSA-44와 ML-DSA-65 직접 검증 gas는 본 저장소 V0
`ecrecover` 호출 26,993 gas의 각각 308.62배와 1,150.30배다(소수 둘째
자리 반올림). 세 검증기는 각각 message·signature·public-key 변조 음성
테스트 3개도 통과했다. 이 수치는 V1
`proxy_workload`와 분리된 별도 artifact이며, 구현·KAT·gas 범위를
명시하지 않은 보편적 “PQC gas” 상수로 해석하지 않는다.

배치 서명 [29]과 naysayer proof [30]은 V2/V3의 “온체인 비용 절감과
facilitator·이의제기 신뢰의 교환”을 뒷받침한다. x402 공격·에이전트
지출·facilitator 보안 연구 [32-35, 39]는 본 연구의 서명 크기·가스·경제성
측정과 상보적이며, 블록체인 일반 PQ/hybrid 비교 [40]는 x402 HTTP와
Solidity verifier 경계를 측정하지 않았다는 점에서 연구 범위가 다르다.
초소액 결제의 채택 장벽은 Odlyzko [36]의 고전적 논의와 연결된다.
이더리움 PQC 전환 논의 [37, 38]는 D2/계정 추상화 대안의 배경이지만
프로토콜 표준 자체는 아니다.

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

### 실제 HTTP 서버 재현

`http402_live.csv`는 FastAPI/Uvicorn과 Docker Node.js 서버에 실제 HTTP
요청을 각각 1,000회 보낸 결과다. FastAPI는 signer verification을 켰고,
Node 행은 HTTP parser/431 동작을 분리해 측정했다.

| 서버 | 체계 | 전송 | 성공 | 실제 431 | T2 p50/p95 µs |
|---|---|---|---:|---:|---:|
| FastAPI/Uvicorn | ML-DSA-65 | header | 0/1,000 | 1,000/1,000 | 447.900000 / 886.720000 |
| FastAPI/Uvicorn | ML-DSA-65 | body | 1,000/1,000 | 0/1,000 | 9,868.000000 / 15,335.820000 |
| FastAPI/Uvicorn | ML-DSA-65 | header-fallback | 1,000/1,000 | 1,000/1,000 | 14,766.650000 / 37,169.820000 |
| FastAPI/Uvicorn | Falcon-512 | body | 1,000/1,000 | 0/1,000 | 380.100000 / 547.810000 |
| Node.js/http | ML-DSA-65 | header | 0/1,000 | 1,000/1,000 | 1,035.200000 / 1,724.020000 |
| Node.js/http | ML-DSA-65 | body | 1,000/1,000 | 0/1,000 | 798.100000 / 1,158.745000 |

FastAPI의 header-fallback은 실패한 헤더 요청 뒤 body 재시도를 포함한다.
따라서 최종 성공률과 실제 431 횟수를 별도 열로 기록했다.

Nginx 1.27 reverse proxy에서도 한계 민감도를 별도 측정했다. 4,096/8,192/
16,384 B 설정을 각각 1,000회씩 실행했으며, 본문 경로는 모든 설정에서
5개 체계 모두 1,000/1,000 성공했다. 헤더 경로는 4,096 B에서
ML-DSA-44·ML-DSA-65·Hybrid가 HTTP 400을 반환했고, 8,192 B에서는
ML-DSA-65·Hybrid만 HTTP 400을 반환했다. 16,384 B에서는 5개 체계 모두
1,000/1,000 성공했다. 이 Nginx 실행에서는 431이 아니라 400이 관측되었다.
이는 Nginx 설정 경계의 결과이지 모든 운영 프록시의 기본값을 뜻하지
않는다.

**근거:** `paper/artifacts/http402_proxy_sensitivity.csv`,
`benchmarks/http402_proxy.py`.

### 심사 위험 대응 반복실험

심사에서 제기될 수 있는 seed 의존성과 단일 실행 의존성을 점검하기
위해 Python benchmark를 seed 42·7·123으로 반복했다. 세 실행은 공통
12개 scheme/operation 행, 각 `n=1,000`이며 verify는 모두
1,000/1,000 성공했다. 실행별 평균의 최대/최소 비는 행별로
1.232–1.771 범위였고, 이는 pooled CI가 아닌 기술적 반복성 범위다.

동일 Docker C 측정 계층(OpenSSL/liboqs)도 2회 반복했다. 공통 12개
행이 모두 `n=1,000`이고 verify는 1,000/1,000이었다. 평균의
최대/최소 비는 1.001–1.316이었다. 이는 native 계층 내부 반복성
점검이며 Python 지연과의 직접 비교가 아니다.

Nginx 1.27은 seed 42·7·123으로 4,096/8,192/16,384 B 경계를
반복했다. 다섯 체계와 두 전송 방식의 HTTP status count 및
header rejection count가 세 실행에서 동일했다. 따라서 위 경계
판정은 하나의 seed에서만 나온 결과가 아니다. 다만 같은 호스트의
반복이므로 다른 장비·운영 proxy 일반화를 뜻하지 않는다.

**근거:** `paper/artifacts/reviewer_risk_summary.json`,
`paper/scripts/reviewer_risk_analysis.py`.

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

동일 C 프로세스 통제 실험도 별도로 수행했다. ECDSA는 OpenSSL 3.0 C API,
ML-DSA/Falcon은 liboqs 0.14.0 C API를 사용했으며, 아래는
`microbench_native.csv`의 원본 행이다.

| 체계 | 연산 | 구현 | 평균 µs | p50 µs | p95 µs | 검증 성공 |
|---|---|---|---:|---:|---:|---:|
| ECDSA-secp256k1 | keygen | OpenSSL 3.0 C | 670.096761 | 542.649500 | 1,379.668400 | — |
| ECDSA-secp256k1 | sign | OpenSSL 3.0 C | 441.631010 | 398.669500 | 648.759400 | — |
| ECDSA-secp256k1 | verify | OpenSSL 3.0 C | 352.118194 | 283.481500 | 546.563800 | 1,000 |
| ML-DSA-44 | keygen | liboqs 0.14.0 C | 23.311719 | 23.485000 | 25.676800 | — |
| ML-DSA-44 | sign | liboqs 0.14.0 C | 69.050921 | 53.469500 | 157.941650 | — |
| ML-DSA-44 | verify | liboqs 0.14.0 C | 22.761897 | 20.372500 | 38.570700 | 1,000 |
| ML-DSA-65 | keygen | liboqs 0.14.0 C | 39.475961 | 38.871500 | 46.945450 | — |
| ML-DSA-65 | sign | liboqs 0.14.0 C | 143.603926 | 114.263000 | 334.202700 | — |
| ML-DSA-65 | verify | liboqs 0.14.0 C | 45.396309 | 38.465500 | 70.765700 | 1,000 |
| Falcon-512 | keygen | liboqs 0.14.0 C | 6,431.831889 | 5,746.677000 | 10,886.518850 | — |
| Falcon-512 | sign | liboqs 0.14.0 C | 202.314322 | 175.331500 | 307.558650 | — |
| Falcon-512 | verify | liboqs 0.14.0 C | 45.073392 | 35.170500 | 66.215350 | 1,000 |

이 표는 Python 구현과 섞은 순위표가 아니며, C 백엔드 간 재현성·검증 성공
확인용이다.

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

반면 유효 KAT를 통과한 직접 검증 호출은 별도 artifact에 기록했다.

| 체계 | 검증 모드 | 내부 검증 gas | KAT |
|---|---|---:|---|
| ML-DSA-44 | ZKNOX full KAT verifier | 8,330,558 | true (3 vectors) |
| ML-DSA-65 | VeriPQ ML-DSA-65 SHAKE verifier | 31,050,059 | true (3 vectors) |
| Falcon-512 | ZKNOX full NIST KAT verifier | 3,896,364 | true (3 vectors) |

이는 감사·표준화된 운영 검증기의 보편적 gas가 아니라 해당 외부 구현
포트의 측정값이다. V1 경제성 모델은 계속 `proxy_workload`를 사용한다.

ML-DSA-65 세 유효 KAT의 벡터별 gas는 다음과 같다.

| 벡터 | 내부 검증 gas |
|---:|---:|
| 0 | 31,050,059 |
| 4 | 29,081,997 |
| 6 | 28,537,768 |
| **평균** | **29,556,608.00** |
| **모집단 표준편차** | **1,079,148.81** |
| **p50** | **29,081,997** |

원자료는 `paper/artifacts/pqc_gas_robustness.json`, 생성 경로는
`benchmarks/pqc_gas_robustness.py`다. 세 관측은 서로 다른 유효 입력이며
1,000회 반복이 아니므로 실행 잡음의 신뢰구간으로 해석하지 않는다.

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

직접 검증의 별도 `V1-direct` 모델은 KAT verifier에 V0의 비검증 정산
꼬리를 더한다. 같은 base 조건과 `$0.10` 결제에서 ML-DSA-44는 유효 gas
8,410,759, 비용 0.25232277 USD, SVR 2.5232277, `phi=0.01` 손익분기
25.232277 USD다. ML-DSA-65는 유효 gas 31,130,260, 비용 0.9339078 USD,
SVR 9.339078, 손익분기 93.39078 USD다. Falcon-512는 유효 gas 3,976,565,
비용 0.11929695 USD, SVR 1.1929695, 손익분기 11.929695 USD다. 이 값은
`economics.csv`의 `modeled_from_measured_verifier` 행이며, 완전한 직접
검증 트랜잭션 실측이 아니다. `break_even.csv`에도 직접 검증 비용·SVR·
손익분기 열을 별도로 보존했다.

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
| H2 실제 PQC 검증 gas가 매우 큼 | supported | ML-DSA-65 직접 KAT 31,050,059 gas, V0 대비 1,150.30배(소수 둘째 자리 반올림); 저장 기준 1,000배 초과 |
| H3 N=100 배치 완화 | supported | V3/V1 ratio 0.009126461093175999; ML-DSA-65 V3 N=100의 `$0.10` SVR 0.000245949 |
| H4 Falcon이 지연·크기 모두 유리 | `supported_bytes_insufficient_latency` | Falcon 서명 655 B, ML-DSA-65 3,309 B; 백엔드가 다름 |
| H5 헤더 실패·본문 우회 성공 | supported | ML-DSA-65 헤더 초과 1,000회, 본문 성공 1,000회 |

H2는 실제 ML-DSA-65 KAT 검증기를 측정했고, 사전에 정한 1,000배 기준을
초과했기 때문에 `supported`다. 이는 특정 구현에서의 관측이며 보편적 gas
상수가 아니다. V1 proxy와 직접 KAT 결과는 분리한 판정이다. H4의 지연 부분도 백엔드가
다르므로 알고리즘 우열로 해석하지 않았다.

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
- 직접 ML-DSA-44/Falcon-512 KAT 검증 gas는 측정했지만, 외부 구현 포트이고
  감사·표준화된 운영 검증기 수치는 아니다. V1 경제성은 여전히
  `proxy_workload`다.
- V2/V3는 온체인 gas를 줄이는 대신 facilitator 신뢰·감사·이의제기
  설계가 필요하다.
- `$0.01`과 `phi=0.01`에서 현재 측정된 commitment 경로는 N=50 V3가
  첫 측정 만족점이다. N=25는 N=100 gas 고정 외삽일 뿐이다.
- Falcon과 ML-DSA의 지연 우열은 현재 백엔드 차이 때문에 결론 내릴 수
  없다. 크기 비교만 현재 결과로 말할 수 있다.

## 한계와 미실행 항목

1. 직접 KAT gas는 valid 3-vector와 변조 음성 테스트를 통과한
   vendored·experimental·unaudited Solidity 포트의 측정이며, V1은 실제
   verifier가 아닌 proxy workload다.
2. ML-DSA-65 직접 Solidity verifier gas는 측정했고, Hybrid의 직접
   Solidity verifier gas는 아직 측정하지 않았다.
3. Falcon은 native, ML-DSA는 python이므로 Python 지연과의 직접 비교는
   금지한다. 동일 C 계층 측정은 별도 artifact로 분리했다.
4. V0의 N>1 economics는 측정이 아니라 `extrapolated`다.
5. V4는 전부 assumption이며 측정값이 아니다.
6. Anvil local EVM은 public chain의 확정 지연과 L2 data fee를 측정하지
   않는다.
7. 모든 요청·원장·토큰은 합성 데이터이며 실계정·실자금·개인정보를
   사용하지 않는다.
8. ERC-1271은 인터페이스 표준일 뿐이며, 특정 USDC 배포의 승인자 수용
   여부는 이 연구에서 확정하지 않는다.
9. 외부 문헌·표준 서지는 `paper/references_verified.md`의 40편을
   원문 대조해 반영했다. 따라서 이 요약과 영문 원고의 문헌
    미확인 표기는 해소되었지만, 감사된 운영용 verifier·동일 백엔드
    Python 지연·public chain/L2 fee라는 **실험 TODO**는 남아 있다.
10. Vendored verifier는 rejection-sampling 루프를 사용하므로 입력에
    따라 검증 gas가 달라진다. 세 유효 ML-DSA-65 벡터가 이미
    28,537,768–31,050,059 gas 범위를 보였고, 다른 입력은 거부 전에 더
    많은 gas를 쓸 수 있다.
11. 고정된 upstream commit과 vendored 파일의 파일별 대조는
    2026-12-18 기록(`paper/reviews/upstream_provenance_diff_20261218.md`)
    기준으로 pragma 버전(`^0.8.24`) 한 줄 외의 코드 변경이 없다.

## 데이터 이용 가능성·윤리

수치 결과는 생성 스크립트와 실행 manifest가 함께 커밋된
CSV/JSON/SVG artifact에서 재현할 수 있다. 실험은 합성 결제 요청, 로컬
Anvil, 로컬 mock token만 사용하며 운영 키·실자금·고객 기록·사람 대상
자료를 사용하지 않았다. 따라서 이 연구는 사람 대상 연구가 아니며 별도
윤리 승인이 필요하지 않다. 프로젝트 저장소는 GitHub에 공개되어 있으며
(`https://github.com/leeyonsei78/open_x402_pqc_bottleneck`, 브랜치
`paper/comnet-submission`), 모든 코드·아티팩트·검증 스크립트를 즉시 이용할 수
있다.

## 검증 문헌 색인

영문 원고의 References와 `paper/references_verified.md`가 정식 서지와
URL을 제공한다. 이 요약에서 사용한 40개 키는 다음과 같다.

1. NIST FIPS 204 (ML-DSA)
2. NIST FIPS 205 (SLH-DSA)
3. NIST FIPS 203 (ML-KEM)
4. NIST FIPS 186-5 (DSS)
5. NIST IR 8547 (PQC transition, final)
6. NIST FIPS 206/FN-DSA status
7. Falcon Specifications v1.0
8. CRYSTALS-Dilithium
9. RFC 9110 HTTP Semantics
10. RFC 8446 TLS 1.3
11. Paquin et al., PQC in TLS
12. Sikeridis et al., PQ authentication in TLS 1.3
13. nginx `large_client_header_buffers`
14. Node.js `--max-http-header-size`
15. ERC-3009
16. EIP-712
17. ERC-1271
18. EIP-4844
19. EIP-7623
20. EIP-7825
21. EIP-7976
22. EIP-8051
23. EIP-8052
24. EIP-8355
25. EIP-7619
26. Sie (2026), Ethereum PQ authentication
27. Virani (2026), PQSigAbstract
28. Kysil et al. (2025), `poqeth`
29. Aguilar-Melchor et al., Batch Signatures
30. Seres et al., Naysayer Proofs
31. Coinbase x402 v1/v2 specifications
32. Li et al., Five Attacks on x402
33. Xiang et al., AgentBank
34. Chen et al., Agent Money Benchmark
35. x402-spendguard
36. Odlyzko, The Case Against Micropayments
37. WizardOfMenlo, post-quantum ETH tasklist
38. asanso, Account Abstraction and post-quantum Ethereum
39. Wang et al., USENIX Security 2026 x402 facilitator security
40. Mikhaiel & Ghadafi, blockchain PQ/hybrid signature comparison
