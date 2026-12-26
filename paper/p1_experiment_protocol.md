# P1 추가 실험 프로토콜

## 연구 식별·승인

- 연구 ID: `x402-pqc-bottleneck`
- 프로토콜 ID·버전: `P1-performance-matrix/v1.0`
- 작성일(UTC): 2026-12-26
- 저자: Jongjae Lee / Independent Researcher / privat@naver.com /
  ORCID `0009-0001-2693-1482`
- 승인 근거: 사용자가 현재 작업에서 P1 세 실험의 실행·산출·푸시를 명시적으로 요청함.
- 승인 상태: 사용자 요청 범위 내 실행 승인. 결과의 학술적 최종 승인은 별도 검토 대상.
- 프로토콜 SHA-256: 실행 시 `paper/artifacts/p1_run_manifest.json`에 기록.

## 질문·범위

- RQ-P1-W: x402 v1과 v2의 실제 직렬화·헤더명·base64url 표현이 서명 체계별
  헤더와 본문 전송 크기에 어떤 차이를 만드는가?
- RQ-P1-H: 설치·실행 가능한 로컬 HTTP 런타임의 설정 한도와 실제 400/431/413
  거부 시작점은 일치하는가?
- RQ-P1-S: ML-DSA-87 및 설치된 SLH-DSA 파라미터의 키·서명 크기와 로컬
  keygen/sign/verify 지연, 그리고 측정된 바이트에서 계산한 EIP-7623
  calldata 하한은 얼마인가?
- 연구 유형: 로컬 합성 데이터 기반 확증 보강 + 환경 탐색.
- 핵심 주장 범위: 이 저장소의 Windows 11 로컬 환경과 측정한 구현·설정에 한정.
  다른 런타임·네트워크·라이브러리의 수치로 일반화하지 않는다.

## 조건·표본·분석 단위

- 조건: `ECDSA-secp256k1`, `ML-DSA-44`, `ML-DSA-65`, `Falcon-512`,
  `Hybrid(ECDSA+ML-DSA-65)`; x402 v1/v2 공식 헤더 스키마; 설치된 런타임.
- P1-W: scheme별 50회 워밍업 후 100개 서명 fixture를 분석한다.
- P1-H: 런타임별 실제 로컬 서버 1개를 실행하고, `X-PAYLOAD` 헤더의
  exponential 탐색 후 이진 탐색으로 최초 실패 후보를 찾는다. 최대 probe는
  1,048,576 bytes이며 실패가 없으면 `measured_no_failure`로 남긴다.
- P1-S: 각 설치 스킴별 50회 워밍업 후 keygen/sign/verify 각각 100회 측정한다.
- 분석 단위: P1-W는 scheme·wire version, P1-H는 runtime, P1-S는 scheme·operation.
- 제외: 외부 RPC, 메인넷·테스트넷, Docker daemon이 필요한 미설치 proxy,
  실제 고객·개인정보·실자금.
- 무작위화·블라인드: 적용하지 않음. 고정 seed로 메시지를 만들고, native
  `pqcrypto`의 keygen은 라이브러리 시스템 난수를 사용한다. 이 차이는 manifest에 기록한다.
- 실패·결측: 실행 불가 라이브러리·런타임은 `not_run`과 원문 사유를 CSV에 기록한다.
  성공하지 못한 probe도 상태코드·응답 첫 줄·응답 SHA-256을 보존한다. 결과를
  추정치로 대체하지 않는다.

## 지표 정의

| ID | 정의 | 단위 | 분류 |
| --- | --- | --- | --- |
| `P1W-01` | base64url 무패딩 인코딩 값의 길이 | B | measured |
| `P1W-02` | `Header-Name: value\r\n` 실제 선 길이 | B | measured |
| `P1W-03` | v1/v2 프로토콜 헤더선 합계와 8,192 B 경계 | B/bool | measured |
| `P1W-04` | 같은 JSON을 본문으로 보낼 때와의 크기 차이 | B | modeled from measured bytes |
| `P1W-05` | `hpack.Encoder`의 동일 연결 header block 출력 | B | measured encoder output |
| `P1H-01` | 설정값 또는 런타임 introspection으로 확인한 기본 한도 | B | configuration |
| `P1H-02` | 이진 탐색으로 찾은 최소 실패 header block | B | measured |
| `P1H-03` | 최초 실패 응답 상태코드·응답 첫 줄·SHA-256 | code/text/hash | measured |
| `P1S-01` | 공개키·서명 길이 | B | measured |
| `P1S-02` | keygen/sign/verify 평균·표준편차·p50·p95 | µs | measured |
| `P1S-03` | measured ABI fixture로부터 계산한 calldata tokens, legacy gas,
  EIP-7623 floor gas | B/gas | modeled |

모든 percentile은 정렬 후 `(n-1)*q` 선형 보간을 사용하고, 지연의 표준편차는
모집단 표준편차를 사용한다. 표시 지연은 소수점 6자리, 계산된 gas·바이트는 정수로
보존한다. `P1S-03`은 실행 gas를 0으로 둔 calldata-only 하한이며 실제 transaction
gas가 아니다.

## 중단·비용·안전

- 중단 조건: 로컬 서버가 시작되지 않거나, 서명 검증 fixture가 실패하거나,
  프로세스가 timeout을 초과하면 해당 조건을 `failed`/`not_run`으로 기록하고
  임의 수치를 채우지 않는다.
- 비용 상한: 외부 서비스·네트워크 비용 0원; 로컬 CPU 시간만 사용한다.
- 안전: loopback(`127.0.0.1`)만 사용하고 합성 payload·Anvil 기본 환경만 사용한다.
- 기록 실패 시 중단: CSV 또는 P1 manifest를 쓸 수 없으면 해당 실행을 성공으로
  보고하지 않는다.

## 실행·기록

- 개발 커밋 후 깨끗한 Windows 작업 트리에서 다음을 실행한다.

```powershell
python -m benchmarks.x402_v2_wire_compare --n 100 --warmup 50 --seed 42
python -m benchmarks.multi_proxy_matrix --max-probe-bytes 1048576
python -m benchmarks.pqc_extended_schemes --n 100 --warmup 50 --seed 42
```

- 결과:
  - `paper/artifacts/x402_v2_wire_compare.csv`
  - `paper/artifacts/multi_proxy_matrix.csv`
  - `paper/artifacts/pqc_extended_schemes.csv`
  - `paper/artifacts/p1_run_manifest.json`
- 기존 `paper/artifacts/*.csv`와 `paper/artifacts/artifact_provenance.json`은
  입력·대조군으로만 읽고 수정하지 않는다.
