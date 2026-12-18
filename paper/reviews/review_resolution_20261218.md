# Review-finding resolution record (2026-12-18)

This note tracks how the findings of the Claude Code / Opus 4.8 pre-submission
review (`paper/reviews/claude_pqc_review_b2bca23.md`, frozen commit `b2bca23`)
and the Codex CLI experiment review (`paper/experiment_review_reference.md`)
were resolved on the `paper/comnet-submission` branch before submission to
*Computer Networks*.

## Verification environment (2026-12-18)

- Linux workspace container, Python 3.12.16
- Foundry `forge` 1.10.1 (commit `7c15a1dd`), solc 0.8.24 (local svm cache)
- Working checkout is LF; a separate fresh clone with `core.autocrlf=true` was
  used to emulate a Windows line-ending checkout.

## Command results

| Command | Result |
|---|---|
| `cd contracts && forge build` | Success (lint warnings only in `MockUSDC.sol`, `ECDSAVerifier.sol`, outside review scope) |
| `cd contracts && forge test -vv` | **18 passed, 0 failed** (6 suites); VeriPQ suite 7 passed |
| `forge test --match-path test/VeriPQ_MLDSA65_KAT.t.sol -vvvv` | `RealPQCGasVector` 0 = 31,050,059; 4 = 29,081,997; 6 = 28,537,768; `test_all_expected_vectors` emits `KATVectorsVerified 3` and `NegativePQCTests 12`; `test_negative_mutations` emits `NegativePQCTests 3` |
| `python -m paper.scripts.audit_artifacts` | **PASS**, exit 0 |
| `python -m pytest -q tests/test_artifact_audit.py tests/test_pqc_gas_robustness.py tests/test_cost_model.py` | 5 passed |
| `python -m pytest -q` (all) | 11 passed, 4 skipped, 4 failed — all 4 failures are environment-only (`test_environment` asserts `platform.system() == "Windows"`; `eth-account`/`eth_keys`, `dilithium-py`, `pqcrypto` are not installed in this container) |
| Fresh clone with `core.autocrlf=true`: `python -m paper.scripts.audit_artifacts` | **PASS**, exit 0; artifact files stay LF |
| GitHub API commit existence | `ZKNoxHQ/ETHFALCON@5d60fa17…` exists; `ZKNoxHQ/ETHDILITHIUM@5d60fa17…` does not; `ZKNoxHQ/ETHDILITHIUM@f9f4fe1d…` exists; `itzmeanjan/veripq@453ffd62…` exists |
| Upstream archive per-file diff | 38 `.sol` files: 36 pragma-only change, 2 byte-identical, 0 other differences |

## Finding-by-finding status

| ID | Severity | Status | Evidence |
|---|---|---|---|
| F-R1 | High (blocking) | Resolved | `.gitattributes` pins `*.csv`, `*.json`, `*.svg` to `eol=lf`; fresh `core.autocrlf=true` clone passes `audit_artifacts` and its pytest gate |
| F-T1 | High (blocking) | Resolved | `test_all_expected_vectors` drives all 15 JSON vectors against `expected` (3 accept, 12 reject); `forge test` passes; provenance JSON records `curated_kat_vectors=15`, `curated_kat_valid=3`, `curated_kat_negative=12`; audit enforces these fields |
| F-MS1 | Medium (blocking) | Resolved | Abstract and Section 5.3.1 now describe the three first-byte mutation tests precisely and state the 15-vector (3 accept / 12 reject) coverage |
| F-M1 | Medium | Resolved | Abstract and Section 5.3.1 state the inlined internal-library boundary, the excluded transaction base, calldata, call and memory-expansion overhead, and the lower-bound reading |
| F-T2 | Medium | Partially resolved | `test_boundary_rejections` adds wrong public-key length, truncated signature, and `ctx` length 256 rejection. Not added: 3-arg empty-context API, `verifyInternal`/`verifyCore` entry points, `ctx` length 255 accept case, trailing bytes, non-canonical hint/z encodings. The manuscript claims only the coverage that is executed |
| F-S1 | Low | Resolved (stated) | Section 8 item 10 notes input-dependent verification gas from rejection-sampling loops; summary updated |
| F-P1 | Low | Resolved | `benchmarks/pqc_gas_real.py` and `pqc_verifier_provenance.json` now give `https://github.com/ZKNoxHQ/ETHFALCON` for `falcon-512` (verified via GitHub API); audit checks the source repository of all three schemes; `artifact_provenance.json` re-indexed for the edited metadata file |
| F-MS2 | Low | Resolved | Section 9 documents the LF `.gitattributes` policy and platform-stable hash audit |
| F-C1 | Info | Resolved (documented) | The "ML-DSA-64" comment is verbatim in the pinned upstream `veripq` source; retained unchanged and recorded in `upstream_provenance_diff_20261218.md` |
| F-M3 | Info | Resolved | Section 5.3.1.1 notes that 31,050,059 gas exceeds the EIP-7825 per-transaction cap of 16,777,216 gas (2^24) even before calldata/transaction overhead. Note: the review's "~30,000,000 mainnet block gas limit" is outdated; the mainnet block limit has been 60M since late 2025, and EIP-7825 is the binding per-transaction limit. Summary updated |
| F-Q6 | Info | Resolved | `upstream_provenance_diff_20261218.md` + `.json`: 36 pragma-only changes (`^0.8.25`/`^0.8.30` → `^0.8.24`), 2 byte-identical files, 0 other differences; `veripq` LICENSE byte-identical |
| R-01 (Codex) | Medium (blocking) | Resolved | Same fix and verification as F-R1 |
| D-01 (Codex) | Medium | Resolved in this environment | Foundry re-executed here: `forge build` succeeds; 18 tests pass; gas events reproduce the committed 31,050,059 / 29,081,997 / 28,537,768 exactly |
| C-01 (Codex) | Medium | Resolved | Same fix and verification as F-T1 |
| S-01 (Codex) | Low | Not changed (scoped) | Signature-length check occurs after `tr`/`mu` hashing; this is a production-wrapper DoS concern outside the local KAT harness scope and is left as a residual limitation |
| P-01 (Codex) | Medium | Resolved | Same record as F-Q6 |
| I-01 (Codex) | Info | Scoped | Only the ML-DSA-65 SHAKE path is measured and recorded in provenance; the stale comment is confirmed upstream verbatim |

## Remaining items and non-executed checks

- A native Windows fresh-checkout run of `forge build` / `forge test` was not
  executed here (Linux only); the `.gitattributes` LF behavior was validated
  with a fresh `core.autocrlf=true` clone on Linux.
- The full `pytest` suite is not green in this container only because it is
  Linux without the optional signing dependencies (`eth-account`,
  `dilithium-py`, `pqcrypto`); the evidence-gate tests pass.
- F-T2 remainder: 3-arg API, `verifyInternal`/`verifyCore`, `ctx=255` accept,
  trailing bytes, and non-canonical encodings are still untested.
- No new gas measurement was performed; the committed gas values come from
  the original clean Windows run (`f8ac2e3`) in `run_manifest.json` and were
  reproduced byte-identically by the local Forge test events.
- Upstream diff used GitHub archive tarballs at the pinned commits rather than
  `git clone`; the archive content is the tree at that commit.
