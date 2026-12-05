# M12 실험 참고 자료: ML-DSA-65 직접 검증 재현성 리뷰

> 이 문서는 논문 실험 참고 자료이며, 정식 보안 감사·형식 검증·암호학적 적합성 인증이 아니다.  
> 정적 소스 검토와 실제 실행 결과를 구분한다.

## 1. 검토 범위

- 저장소: `leeyonsei78/open_x402_pqc_bottleneck`
- 검토 대상 frozen commit: `b2bca23b6f0c68fced47b69392b440b685ad488a`
- 검토일: 2026-12-05
- 주요 파일:
  - `contracts/lib/veripq/`
  - `contracts/test/VeriPQ_MLDSA65_KAT.t.sol`
  - `contracts/test/vectors/ml_dsa_65_verify.json`
  - `benchmarks/pqc_gas_real.py`
  - `benchmarks/pqc_gas_robustness.py`
  - `paper/artifacts/pqc_gas_real.csv`
  - `paper/artifacts/pqc_gas_robustness.json`
  - `paper/artifacts/run_manifest.json`
  - `paper/artifacts/artifact_provenance.json`
  - `paper/scripts/audit_artifacts.py`

## 2. 결론 요약

| 항목 | 상태 | 해석 |
| --- | --- | --- |
| 정적 검토 | CONDITIONAL | 검토한 SHAKE ML-DSA-65 경로에서 명백한 의도치 않은 acceptance/OOB는 발견하지 못했으나, 테스트·provenance 보완이 필요하다. |
| 동적 재현 | CONDITIONAL | Windows 검토 환경에서 Foundry가 사용자 home directory를 감지하지 못해 build/test를 새로 실행하지 못했다. |
| 암호학 범위 | CONDITIONAL | FIPS 204와 구조적으로 일치하는 데이터 흐름은 확인했지만, full conformance나 vendored source의 upstream byte-equivalence는 독립 입증하지 못했다. |
| Solidity 안전성 | CONDITIONAL | 길이·context·hint 경계는 정적으로 확인했으나, 모든 malformed 입력에 대한 동적 검증은 실행하지 못했다. |
| Gas 경계 | CONDITIONAL | 소스상 `gasleft()` 경계는 적절하지만, 새 동적 측정은 실행하지 못했다. |
| Provenance | FAIL | Windows `core.autocrlf=true` 작업 트리에서 artifact raw-byte hash가 provenance와 달라 audit와 pytest가 실패했다. |
| 제출 권고 | NEEDS_FIXES | 재현성 gate와 negative KAT coverage를 보완한 뒤 제출하는 것이 안전하다. |

## 3. 동결 artifact에 기록된 gas 값

아래 값은 이번 검토에서 새로 측정한 값이 아니다. frozen commit의 커밋된 artifact를 읽어 확인한 값이며, Windows 환경의 Foundry panic 때문에 fresh dynamic observation으로 분류하지 않는다.

| vector | artifact gas | source |
| ---: | ---: | --- |
| 0 | 31,050,059 | `paper/artifacts/pqc_gas_robustness.json` |
| 4 | 29,081,997 | `paper/artifacts/pqc_gas_robustness.json` |
| 6 | 28,537,768 | `paper/artifacts/pqc_gas_robustness.json` |

Artifact의 요약값은 mean `29,556,608`, population standard deviation `1,079,148.8059765745`, p50 `29,081,997`, min `28,537,768`, max `31,050,059`이다. 논문에서는 반드시 “committed artifact value” 또는 재실행 후 “fresh measurement”를 구분해야 한다.

측정 경계는 [`VeriPQ_MLDSA65_KAT.t.sol`](../contracts/test/VeriPQ_MLDSA65_KAT.t.sol#L67-L75)의 다음 구조다.

``
solidity
gasStart = gasleft();
valid = MLDSA65.verify(...);
gasUsed = gasStart - gasleft();
```

vector loading, JSON parsing, assertion, event emission은 경계 밖에 있다. 따라서 값은 transaction base gas, calldata gas, 외부 call overhead를 포함하지 않는 해당 Solidity 구현의 verifier compute gas로 해석해야 한다.

## 4. 주요 findings

### R-01 — Windows raw-byte provenance drift

- ID: R-01
- Severity: Medium
- File and line: `paper/scripts/audit_artifacts.py` lines 445–449; `paper/artifacts/artifact_provenance.json` line 114
- Finding: audit script가 artifact를 `read_bytes()`로 읽고 provenance의 SHA-256과 직접 비교한다. `core.autocrlf=true`인 Windows checkout에서는 LF artifact가 CRLF로 materialize되어 semantic content가 같아도 hash가 달라진다.
- Technical impact: audit 명령은 23개 hash drift를 보고하고, pytest gate는 `1 failed, 18 passed`가 된다. clean checkout 재현성 gate가 통과하지 않는다.
- Reproduction command or code path: `python -m paper.scripts.audit_artifacts`; `python -m pytest -q`
- Is this a blocker for submission? Yes
- Recommended action: artifact hash policy를 LF/Git blob 기준으로 명시하고, Windows fresh checkout에서도 동일하게 검증되도록 audit를 수정하거나 EOL 정책을 고정한 뒤 clean checkout에서 provenance를 재생성한다.
- Confidence: High

### D-01 — Fresh Foundry reproduction unavailable in review environment

- ID: D-01
- Severity: Medium
- File and line: `contracts/foundry.toml`; all requested Foundry commands
- Finding: `forge build`, `forge test -vv`, targeted KAT test가 모두 실행 초기에 다음 panic으로 종료됐다: `could not detect user home directory` (`svm-rs-0.5.30/src/paths.rs:59)).
- Technical impact: 이 검토에서는 Solidity compile/test와 gas benchmark를 fresh dynamic result로 인증할 수 없다.
- Reproduction command or code path: `Set-Location contracts; forge build`; `forge test -vv`; `forge test --match-path test/VeriPQ_MLDSA65_KAT.t.sol -vvvv`
- Is this a blocker for submission? Yes, for claiming fresh dynamic reproduction; No, as evidence of a Solidity defect.
- Recommended action: 정상적인 Windows 11 사용자 환경 또는 CI에서 동일 commit을 clean checkout하여 Foundry build/test와 targeted gas test를 재실행하고 raw logs를 보존한다. home-directory workaround가 필요하면 환경 설정과 버전을 manifest에 기록한다.
- Confidence: High

### C-01 — Negative KAT coverage is incomplete

- ID: C-01
- Severity: Medium
- File and line: `contracts/test/VeriPQ_MLDSA65_KAT.t.sol` lines 37–65
- Finding: vector JSON에는 15개 record가 있고 그중 12개가 `expected=false`지만, Solidity harness는 valid vector 0, 4, 6과 vector 0의 message/signature/public-key 첫 바이트 mutation만 실행한다.
- Technical impact: malformed context, boundary message, structured signature/public-key mutation, 기타 negative vector가 실제 Solidity verifier에서 false/revert로 처리되는지는 확인되지 않는다.
- Reproduction command or code path: `test_valid_kats()`, `test_negative_mutations()`, `test_gas_vector_0/4/6()`
- Is this a blocker for submission? No, if the manuscript explicitly claims only the selected vectors and simple mutations; Yes, for a claim of full vector-file coverage.
- Recommended action: 12개 `expected=false` record를 모두 parameterized Solidity test로 실행하고, wrong length, context length 255/256, empty message, truncated hint, malformed z/t1, high-norm z, duplicate/non-monotone hint cases를 별도 테스트한다.
- Confidence: High

### S-01 — Expensive hashing precedes signature-length rejection

- ID: S-01
- Severity: Low
- File and line: `contracts/lib/veripq/src/mldsa/MLDSA65/MLDSA65Core.sol` lines 56–80
- Finding: public-key length는 먼저 확인하지만, signature length check는 `tr`/`mu` 계산 이후 `verifyCore`에서 수행된다. message에는 명시적 최대 길이 제한이 없다.
- Technical impact: 외부 호출자가 큰 message 또는 잘못된 길이 signature를 반복 제출하면 false로 끝나기 전 hashing/allocation gas를 소비할 수 있다. 이는 acceptance 취약점으로 보이지 않지만 denial-of-service 및 gas griefing 표면이 될 수 있다.
- Reproduction command or code path: `MLDSA65.verify()` → `MLDSA65Core.verify()` → `verifyInternal()` → `verifyCore()`
- Is this a blocker for submission? No, for the local KAT benchmark; assess separately if exposed through a production-facing contract.
- Recommended action: production wrapper에서 signature length와 message/context policy를 먼저 검증하고, 허용 message size를 명시한다. benchmark에서는 현재 범위를 유지하되 limitation으로 기록한다.
- Confidence: Medium

### P-01 — Upstream provenance is not a full source-equivalence proof

- ID: P-01
- Severity: Medium
- File and line: `contracts/lib/veripq/README.md`, `contracts/lib/veripq/src/`, `paper/artifacts/artifact_provenance.json`
- Finding: pinned upstream commit `453ffd627435f5bf5a47d77319d6fc6b39a44897`의 원격 ref 존재는 확인했지만, 이번 review에서 upstream tree와 local vendored files의 per-file hash/diff를 독립적으로 기록하지 못했다.
- Technical impact: “upstream cryptographic logic을 변경하지 않았다”는 강한 provenance 주장을 source-level로 완전히 입증할 수 없다.
- Reproduction command or code path: `git ls-remote https://github.com/itzmeanjan/veripq.git`; local source inspection. Upstream repository: https://github.com/itzmeanjan/veripq
- Is this a blocker for submission? No, if the paper uses “pinned experimental port” and avoids full conformance language; Yes, for an unchanged-upstream or independently verified conformance claim.
- Recommended action: upstream commit을 disposable clone에 checkout하고 vendored source의 per-file SHA-256/tree manifest와 diff를 artifact로 커밋한다. 변경된 wrapper/adapter는 별도로 표시한다.
- Confidence: High

### I-01 — Alternate XOF variants and stale comment need scope clarification

- ID: I-01
- Severity: Informational
- File and line: `contracts/lib/veripq/src/mldsa/MLDSA65.sol` lines 9–30; `contracts/lib/veripq/src/turbomldsa/`; `contracts/lib/veripq/src/keccak256xofctr/`; `MLDSA65Core.sol` line 13
- Finding: tested `MLDSA65` path is SHAKE-based with `SHAKE256.ROUNDS = 24`, while the same library contains TurboSHAKE and custom Keccak256-XOF variants. The core comment says “ML-DSA-64 (FIPS 204)” although constants and entry point are ML-DSA-65.
- Technical impact: readers may confuse the standard SHAKE ML-DSA-65 result with non-standard variants or misread the parameter set.
- Reproduction command or code path: imports in `MLDSA65.sol`; KAT imports in `VeriPQ_MLDSA65_KAT.t.sol`; `rg "ML-DSA-64|Turbo|Keccak" contracts/lib/veripq`
- Is this a blocker for submission? No
- Recommended action: correct the stale comment and explicitly label TurboSHAKE/Keccak variants as separate experimental/non-KAT paths.
- Confidence: High

## 5. 검토자가 저자에게 확인할 질문

다음 질문에 답한 뒤 원고와 artifact provenance를 갱신하는 것을 권장한다.

1. **재현성:** Windows 11 clean checkout에서 `core.autocrlf=true`와 `core.autocrlf=false` 각각 `audit_artifacts`와 pytest가 통과하는가? canonical byte policy는 무엇인가?
2. **Foundry 환경:** `could not detect user home directory` panic을 피하는 정확한 Foundry/SVM 설치 조건과 PowerShell 환경 변수는 무엇인가?
3. **동적 gas:** vector 0, 4, 6의 값은 현재 commit에서 새로 측정한 값인가, 아니면 이전 clean run artifact를 재사용한 것인가? 각 run의 commit, dirty 상태, host, compiler 설정을 어떻게 연결하는가?
4. **KAT coverage:** 12개 `expected=false` vector를 실행하지 않은 이유는 무엇이며, 논문은 “all KAT vectors”라고 표현하고 있지 않은가?
5. **malformed input:** public key/signature/message/context의 wrong length, 256-byte context, empty message, truncated hint, high-norm z에 대한 기대 동작은 모두 `false`인가? revert를 허용하는가?
6. **upstream provenance:** pinned upstream commit과 local vendored source의 파일별 hash/diff manifest를 제공할 수 있는가?
7. **표준 범위:** SHAKE ML-DSA-65와 TurboSHAKE/Keccak 변형을 논문 표·그림에서 명확히 분리했는가?
8. **gas 해석:** direct verifier gas를 transaction gas나 보편적인 “ML-DSA verification gas”로 표현하지 않고, 특정 Solidity port의 in-memory compute gas로 한정했는가?
9. **메시지 크기:** production-facing wrapper가 있다면 message upper bound와 gas griefing 대응을 정의했는가?
10. **manuscript gate:** 모든 논문 수치가 `paper/artifacts/`의 script-generated output이며, fresh run 여부와 extrapolated 여부가 표에 표시되어 있는가?

## 6. 실제 실행 환경과 명령 결과

환경:

- `forge --version`: Forge 1.10.1
- `anvil --version`: Anvil 1.10.1
- `python --version`: Python 3.13.3
- Solidity: `0.8.24`
- optimizer: enabled, `runs = 200`
- via-IR: false (foundry.toml에 설정 없음)
- Git: `core.autocrlf=true`
- 최종 `git status --short`: clean

명령 결과 요약:

| 명령 | 결과 | 원시 요약 |
| --- | --- | --- |
| `Set-Location contracts; forge build` | FAIL | Foundry panic: `could not detect user home directory` |
| `Set-Location contracts; forge test -vv` | FAIL | 동일 panic |
| `Set-Location contracts; forge test --match-path test/VeriPQ_MLDSA65_KAT.t.sol -vvvv` | FAIL | 동일 panic |
| `python -m benchmarks.pqc_gas_robustness` | FAIL | underlying Forge process exit `3221226505`; 새 artifact 기록 전 종료 |
| `python -m benchmarks.pqc_gas_real` | FAIL | underlying Forge process exit `3221226505` |
| `python -m paper.scripts.audit_artifacts` | FAIL | artifact provenance hash drift 23건 |
| `python -m pytest -q` | FAIL | `1 failed, 18 passed` |
| `git ls-remote https://github.com/itzmeanjan/veripq.git` | PASS | pinned commit ref `453ffd627435f5bf5a47d77319d6fc6b39a44897` 존재 확인 |
| `git status --short` | PASS | 변경 없음 |

검토한 Windows 작업 트리의 SHA-256:

| 파일 | 현재 작업 트리 hash | provenance에 기록된 expected hash |
| --- | --- | --- |
| `paper/artifacts/pqc_gas_real.csv` | `5c553f595c5175879073ce50cdd5e6f632d606b366adf22e3133d91a9afa4a54` | `c6d0de74cbc43aeeb991ed0168f79fec351b303888a60ac4e3ea93cc2fcdbe20` |
| `paper/artifacts/pqc_gas_robustness.json` | `0af70697b971c848501cbdc20db68404706ac79aef6b221b1092070a2e2566e0` | `e571210d90296a9716996dbf6a19f257c963cf10c9471265cd0f683747e99c26` |
| `paper/artifacts/artifact_provenance.json` | `5597fdf530f4f1715164b146d5616e172bc6eef8f00e4163767d4e146ffb1430` | provenance self-entry |

관찰된 차이는 CRLF 작업 트리와 LF Git blob의 raw-byte 차이로 해석된다. 이는 semantic JSON/CSV 값이 다르다는 뜻은 아니지만, 현재 audit 구현의 provenance gate는 통과하지 못한다.

## 7. 논문에서 안전하게 주장할 수 있는 것

- frozen artifact가 보고한 vector 0/4/6의 gas 값은 각각 31,050,059 / 29,081,997 / 28,537,768이다.
- 측정 경계는 `gasStart = gasleft(); verify(...); gasUsed = gasStart - gasleft()`이며, vector loading/assertion/event emission은 경계 밖이다.
- 결과는 특정 vendored Solidity ML-DSA-65 SHAKE verifier와 특정 compiler/optimizer 설정에 대한 implementation-specific compute-gas 관측값이다.
- 검토한 SHAKE 경로의 context encoding, `tr`, `mu`, matrix expansion, challenge, hint 및 norm-bound 흐름은 FIPS 204의 high-level data flow와 구조적으로 일치한다.
- 공개된 테스트 범위에서는 valid KAT와 세 가지 단순 mutation이 expected result를 확인한다.
- 본 실험은 local synthetic testbed이며, 실제 자금·실제 고객·mainnet RPC를 사용하지 않는다.

## 8. 논문에서 주장하면 안 되는 것

- 새 Windows 환경에서 gas/test가 이번 review에서 재현되었다는 주장.
- “모든 ML-DSA-65 KAT vector를 통과했다”는 주장.
- “ML-DSA 검증은 항상 약 29.6M gas” 또는 모든 Solidity/EVM 구현에 일반화하는 주장.
- transaction base gas, calldata gas, external call overhead를 포함한 total settlement gas라는 주장.
- vendored source가 upstream과 byte-for-byte 동일하다는 주장.
- full FIPS 204 conformance, formal verification, 또는 독립 암호학적 correctness proof라는 주장.
- TurboSHAKE/Keccak 변형도 표준 SHAKE ML-DSA-65 결과와 동일하다는 주장.
- provenance audit와 pytest가 Windows `core.autocrlf=true` fresh checkout에서 통과한다는 주장.

## 9. 권장 후속 실험 순서

1. canonical LF/provenance 정책을 고정하고 clean checkout에서 `audit_artifacts`와 pytest를 통과시킨다.
2. Foundry가 정상 실행되는 Windows/CI 환경에서 build, 전체 test, targeted KAT test를 재실행한다.
3. 15개 JSON record 전체를 Solidity harness에서 실행하고 negative vector별 결과를 보존한다.
4. upstream pinned commit과 vendored files의 per-file hash/diff manifest를 생성한다.
5. fresh run의 `run_manifest.json`, gas artifact, SHA-256, compiler/optimizer/via-IR 설정을 함께 갱신한다.
6. 원고에서 direct verifier gas의 범위를 “implementation-specific in-memory compute gas”로 명시한다.
