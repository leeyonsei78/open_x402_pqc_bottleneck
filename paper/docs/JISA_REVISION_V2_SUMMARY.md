# JISA revision v2 — change summary and cross-review checklist

**Repository:** `leeyonsei78/open_x402_pqc_bottleneck`
**Branch:** `paper/jisa-revision-v2` (created from `origin/main` at `516065d`; `main` untouched)
**Date:** 2026-12-26 (KST)
**Trigger:** JISA desk reject `JISAS-D-26-10736` (EiC Anthony TS Ho, 2026-12-25 22:22 KST)
**Author metadata (unchanged):** Jongjae Lee · Independent Researcher · privat@naver.com · ORCID 0009-0001-2693-1482 (no Yonsei affiliation)

---

## 1. What the EiC said and where each point is answered

| EiC comment (verbatim) | Interpretation | Change on this branch | File(s) |
|---|---|---|---|
| "Although your manuscript falls within the aim and scope of this journal…" | Scope accepted; no resubmission restriction stated | Keep scope; no scope change | — |
| "lack of sufficient novelty" | The V2/V3 off-chain verification + on-chain commitment idea was only *measured*, never *defined* or *defended* | New contribution framing: PQC migration of x402 is a **three-boundary failure** (HTTP header, EVM gas, ERC-3009 `ecrecover` settlement interface) that forces a **formal optimistic-commitment protocol with an on-demand on-chain PQC dispute**; new evidence: end-to-end EIP-7623 tx decomposition, block-limit / EIP-7825 probe, and the **ML-DSA-65 challenge-gas paradox** (31,319,143 gas > 30M block and > 16,777,216 EIP-7825 cap → a single-tx fraud proof is impossible) | `paper/docs/security_analysis_v2.md` §1, §4; `paper/artifacts/pqc_gas_tx_decompose.csv`, `pqc_gas_tx_decompose.json` |
| "Paper lacked in-depth technical details…" | Missing: threat model, adversary model, protocol algorithms, transaction-level gas accounting, gas-bound fallback | Added: actors & trust assumptions; **Algorithm 1** Optimistic Commitment Batching (domain separator, chainId, epoch, nonce, canonical leaf hash, Merkle root); **Algorithm 2** Single-Leaf PQC Dispute with inclusion proof + bounded verifier call and the explicit gas-bound fallback (restricted challengeable pool / bisection game / split state machine); attack–defence matrix with `enforced_by_contract` / `economic_assumption` / `out_of_scope` classes; EIP-7623 tx decomposition with measured Anvil receipts | `paper/docs/security_analysis_v2.md` §2–§6; `benchmarks/pqc_gas_tx_decompose.py`; `contracts/src/TxGasHarness.sol` |
| "…and comparative analysis…" | Only a qualitative 7-row matrix existed; no numbers side-by-side with Sie / Virani / Kysil / Mikhaiel & Ghadafi / Wang | Quantitative comparison matrix (47 rows, every number verbatim from `paper/references_verified.md` or `paper/draft_en.md`; unrecorded metrics written as `not reported in repo source`) + rendered Markdown tables | `paper/artifacts/related_work_quantitative.csv`; `paper/docs/related_work_comparison_v2.md`; `paper/scripts/related_work_quantitative.py`; condensed table in `security_analysis_v2.md` §5 |
| "…and somewhat superficial in its presentation" | Measured-report style, single gas assumption, no L2 / EIP-7623 sensitivity | Added: L1 gas-price sensitivity (0.001 / 0.01 / 0.1 gwei) and explicitly `_assumed` Base / Optimism / Arbitrum L2 scenarios at N ∈ {1, 10, 50, 100, 500, 1000} and SVR at $0.01 / $0.10 / $1.00; reproducibility metadata (environment, method, source artifact SHA-256, assumptions) | `paper/artifacts/l1_l2_eip7623_sensitivity.csv`; `pqc_gas_tx_decompose.json` |

What this branch deliberately does **not** do: `paper/draft_en.md` is not rewritten (manuscript restructuring is the next step, P2 of the strengthening plan). The new material is a self-contained technical appendix ready to be lifted into §3 (threat model), §4 (method), §5 (results), and the related-work section.

---

## 2. Changes on `paper/jisa-revision-v2`

### 2.1 New files

| Path | What it is |
|---|---|
| `benchmarks/pqc_gas_tx_decompose.py` | Clean, deterministic CLI. Detects `forge`/`anvil` (PATH, `FOUNDRY_BIN`, `~/.foundry/bin`, `/workspace/.foundry/bin`); if available, runs real end-to-end transactions on local Anvil (`--hardfork prague`), reads receipts, re-applies the EIP-7623 formula as a consistency check, probes 30M / 36M block limits and the EIP-7825 tx cap; if not available, emits the modeled EIP-7623 rows only (`foundry_available=false`). Also supports `--skip-foundry`. |
| `contracts/src/TxGasHarness.sol` | Benchmark-only wrapper (not audited, not a verifier): calls the vendored ZKNOX ML-DSA-44 / VeriPQ ML-DSA-65 verifiers with calldata inputs, plus a view helper deriving Falcon-512 `(salt, cs2, ntth, message)` from the committed KAT vector. |
| `paper/artifacts/pqc_gas_tx_decompose.csv` | 10 rows: measured end-to-end tx per scheme (ECDSA, ML-DSA-44 + its one-time `setKey` tx, ML-DSA-65, Falcon-512) and modeled wire-calldata EIP-7623 rows for all five schemes (incl. hybrid). |
| `paper/artifacts/pqc_gas_tx_decompose.json` | Metadata: `environment`, `method`, `foundry_available`, `source_artifacts` (with SHA-256), `assumptions`, `constants`, measured transaction evidence, block-limit probes, sensitivity assumptions, wire reference. |
| `paper/artifacts/l1_l2_eip7623_sensitivity.csv` | 396 rows: 4 architectures (V0 settle, V1 direct verify tx, V2 leaf commitment, V3 commitment batch) × schemes × N ∈ {1, 10, 50, 100, 500, 1000} × {Ethereum L1 (3 scenarios), Base, Optimism, Arbitrum} × payment values ($0.01 / $0.10 / $1.00). Every gas-price, ETH-price and L1 data-fee-scalar input is in an `_assumed` column. |
| `paper/docs/security_analysis_v2.md` | Formal threat model, actors, adversary model, trust assumptions, Algorithm 1 (Optimistic Commitment Batching), Algorithm 2 (Single-Leaf PQC Dispute), the ML-DSA-65 challenge-gas paradox, attack–defence matrix with enforcement classes, scope boundary with `open_x402_insurance_guard`. |
| `paper/artifacts/related_work_quantitative.csv` | 47-row quantitative comparison (Sie [26], Virani [27], Kysil et al. [28], Mikhaiel & Ghadafi [40], Wang et al. [39], This study) with provenance columns. |
| `paper/docs/related_work_comparison_v2.md` | Rendered Markdown tables generated from the CSV. |
| `paper/scripts/related_work_quantitative.py` | Generator for the CSV + Markdown (rows transcribed from `references_verified.md` / `draft_en.md`; no invented numbers). |
| `tests/test_pqc_gas_tx_decompose.py` | 4 unit tests for `byte_stats`, `eip7623_tx_gas` (floor-binding and execution-dominant cases), `expected_zero_bytes`. |

### 2.2 Modified files

| Path | Change |
|---|---|
| `benchmarks/common.py` | Registered the three new artifact names in `GENERATED_ARTIFACT_NAMES` (so `git_state()` ignores them when computing the dirty flag). |
| `paper/artifacts/run_manifest.json` | One appended run record (`…-pqc-gas-tx-decompose`, commit `516065d`, dirty=true, artifacts list). No existing artifact or existing manifest entry was modified. |

**Unchanged (verified):** `paper/artifacts/size_table.csv`, `pqc_gas_real.csv`, `gas_table.csv`, `http402.csv`, `economics.csv`, `related_work_matrix.csv`, `artifact_provenance.json` and every other committed measurement; `tests/` existing files; `main` branch.

---

## 3. `measured` vs `modeled` / `assumption` register

### 3.1 `measured` (Foundry/Anvil was available)

Environment: local `anvil 1.10.1` / `forge 1.10.1`, `--hardfork prague`, chain id 31337, block gas limit 100,000,000; solc 0.8.24, optimizer 200; Python 3.12.16. Transactions signed with `eth_account` (Anvil's public dev key only; never a real key).

| Scheme | Measured end-to-end tx (receipt gasUsed) | Tx input bytes (z / nz) | EIP-7623 floor | Execution component | Formula = receipt? | > 16,777,216 (EIP-7825) | > 30M block | > 36M block |
|---|---:|---|---:|---:|---|---|---|---|
| ECDSA-secp256k1 (`ECDSAVerifier.verify`) | 26,993 | 164 (43 / 121) | 5,270 | 3,885 | true | false | false | false |
| ML-DSA-44 (`ZKNOX_dilithium.verify`, 4-arg, SSTORE2 pk pointer) | 8,384,643 | 2,756 (284 / 2,472) | 101,720 | 8,322,955 | true | false | false | false |
| ML-DSA-44 one-time `setKey` (22,400-B expanded pk upload) | 4,927,663 | 22,468 (7,030 / 15,438) | 687,820 | 4,631,535 | true | false | false | false |
| ML-DSA-65 (`TxGasHarness.verifyMLDSA65`, VeriPQ) | **31,319,143** | 8,548 (354 / 8,194) | 331,300 | 31,165,623 | true | **true** | **true** | false |
| Falcon-512 (`ZKNOX_falcon.verify`, 4-arg) | 3,935,714 | 2,436 (538 / 1,898) | 81,300 | 3,882,194 | true | false | false | false |

Cross-checks against committed artifacts (`measured`):
- ECDSA end-to-end tx 26,993 gas = `gas_table.csv` V0 `g_verify` 26,993 gas (identical).
- ML-DSA-44 8,384,643 − (21,000 + calldata) = 8,322,955 vs KAT `gasleft` delta 8,330,558 (`pqc_gas_real.csv`); difference ≈ wrapper/call overhead.
- ML-DSA-65 31,319,143 − (21,000 + calldata) = 31,165,623 vs KAT 31,050,059; difference ≈ 115k (wrapper + calldata-to-memory copies; the KAT vector 0 message is 2,793 B and ctx 183 B).
- Falcon-512 3,935,714 − (21,000 + calldata) = 3,882,194 vs KAT 3,896,364.

Block-limit probes (`measured`, fresh Anvil nodes):
- 30M block: gas-limit request above block limit is **rejected** (`tx.gas_limit > env.block.gas_limit`); a 29.9M attempt for the ML-DSA-65 tx **runs out of gas** (receipt gasUsed 29,900,000, status 0).
- 36M block: the same ML-DSA-65 tx **succeeds** (gasUsed 31,319,143).
- Osaka + `--enable-tx-gas-limit` (EIP-7825): a 16,777,216-gas-limit request **runs out of gas**; 16,777,217 is **refused** (`tx.gas_limit > resolved tx gas limit cap`).

### 3.2 `modeled` (derived, formula + committed artifacts)

| Row (scheme) | Calldata bytes (from `size_table.csv`) | Execution gas | Source of execution gas | Modeled total tx gas (EIP-7623) | > 16.78M | > 30M | > 36M |
|---|---:|---:|---|---:|---|---|---|
| ECDSA-secp256k1 | 292 | 26,993 | `gas_table.csv` V0 verify (measured) | 52,653 | false | false | false |
| ML-DSA-44 | 4,068 | 8,330,558 | `pqc_gas_real.csv` (measured_upstream_kat) | 8,416,454 | false | false | false |
| ML-DSA-65 | 5,604 | 31,050,059 | `pqc_gas_real.csv` (measured_upstream_kat) | 31,160,459 | **true** | **true** | false |
| Falcon-512 | 1,924 | 3,896,364 | `pqc_gas_real.csv` (measured_upstream_kat) | 3,948,052 | false | false | false |
| Hybrid | 5,732 | 31,077,052 | modeled sum: ecrecover 26,993 + VeriPQ ML-DSA-65 31,050,059 | 31,189,500 | **true** | **true** | false |

Modeled items and their explicit assumptions (also in `pqc_gas_tx_decompose.json → assumptions`):
- zero-byte count for modeled rows = uniform-distribution expectation `round(calldata/256)`;
- hybrid has **no** Solidity verifier in the repository → execution gas is a labeled sum of two measured components;
- EIP-7623 constants: `STANDARD_TOKEN_COST = 4`, `TOTAL_COST_FLOOR_PER_TOKEN = 10`; refunds not modelled;
- V3 `N = 500 / 1000` in the sensitivity CSV = linear Merkle-depth extrapolation from measured N = 10 / 50 / 100 (`gas_basis_status = modeled_extrapolation_from_measured_N10_50_100`);
- V3 per-payment gas follows the repository's existing convention `(g_verify + g_settle)/N` (one batch-root commit + one inclusion verification shared by N payments).

### 3.3 `assumption` (scenario inputs, never observations)

- L1 gas prices 0.001 / 0.01 / 0.1 gwei (same low/base/high as `economics.csv`), ETH price $3,000.
- L2 model: Base 0.001 gwei, Optimism 0.001 gwei, Arbitrum 0.01 gwei L2 execution gas price (`_assumed` columns); L1 gas price for the data fee 0.01 gwei; L1 data-fee scalar 1.0; linear `4·tokens·l1_price·scalar` model (no blob DA, no compression, no L2 block limits).
- Challenge-cost dollar figures in `security_analysis_v2.md` §4.3.1 are scenario arithmetic with the stated gas price and ETH price.

---

## 4. Key quantitative highlights

1. **Full-transaction gas (measured, Prague, EIP-7623 applied):** ML-DSA-65 **31,319,143** gas; ML-DSA-44 **8,384,643**; Falcon-512 **3,935,714**; ECDSA verify **26,993**; ML-DSA-44 one-time key registration 4,927,663. Every measured receipt satisfies `21000 + max(4·tokens + execution, 10·tokens)` exactly (`formula_matches_receipt = true`); the floor never binds for a verifier transaction.
2. **Block-limit flags (measured probes):** ML-DSA-65 exceeds the 30M block limit (out-of-gas at 30M; success at 36M) and the EIP-7825 16,777,216 tx cap (out-of-gas at the cap). ML-DSA-44 and Falcon-512 fit both. Hybrid (modeled 31,189,500) inherits the ML-DSA-65 flags.
3. **ML-DSA-65 challenge-gas paradox:** an optimistic commitment over ML-DSA-65 leaves cannot be refuted by a single transaction fraud proof on a 30M-gas block or under EIP-7825. Resolution options specified: (i) restrict the challengeable pool to Falcon-512 / ML-DSA-44 (recommended; 23% / 50% of the cap), or hybrid dispute bond; (ii) interactive bisection verification game; (iii) split multi-transaction state-machine verification.
4. **Commitment architectures (measured, unchanged from `gas_table.csv`):** V2 leaf 46,097 gas; V3 N=100 total 81,983 gas → **819.83 gas/payment**; V3 N=1000 modeled 85,841 gas (85.84 gas/payment). At 0.01 gwei / $3,000, V3 N=100 reaches SVR 0.246% at $0.01 and 0.0246% at $0.10 on L1; on Base (assumed 0.001 gwei L2 gas, 1.0 scalar) SVR 0.051% at $0.01 and 0.0051% at $0.10.
5. **Direct verification economics (measured gas, L1 base 0.01 gwei / $3,000, $0.10 payment):** ML-DSA-65 SVR **9.40** (fee $0.9396/payment), ML-DSA-44 SVR 2.52, Falcon-512 SVR 1.18 — none meets the 1% target; V3 batching is required. On Base the ML-DSA-65 direct SVR is 9.79 at $0.01 (fee $0.0979) — still far above target.
6. **Related work (verbatim, verified sources):** Sie [26] ML-DSA-44 1,192,929–8,128,360 gas, Falcon-512 4,818,843 / 1,547,336; Virani [27] ML-DSA-44 1.78–1.84M, Falcon-512 965–990k, SLH-DSA-128f 349–621k, ECDSA precompile 3,000; Kysil et al. [28] W-OTS+ 222,114, XMSS 4.36M, SPHINCS+ 11.6M (Keccak-based); Mikhaiel & Ghadafi [40] 13 configurations (no Solidity verifier gas); Wang et al. [39] 15 facilitators (no PQC gas). Missing metrics are marked `not reported in repo source`.

---

## 5. Reproducibility and verification

```bash
# regenerate gas decomposition + sensitivity (starts local anvil; ~20 s)
python3 benchmarks/pqc_gas_tx_decompose.py
# modeled-only path (no Foundry needed)
python3 benchmarks/pqc_gas_tx_decompose.py --skip-foundry --out-dir /tmp/out
# regenerate related-work CSV + Markdown
python3 paper/scripts/related_work_quantitative.py
# tests
python3 -m pytest -q
# existing evidence audit (must still pass)
python3 -m paper.scripts.audit_artifacts
```

Test result on this branch (Linux container):
- **Before changes (baseline on `origin/main`):** `1 failed, 17 passed, 1 skipped` — the failure is `tests/test_environment.py::test_supported_python_runtime`, which asserts `platform.system() == "Windows"` (a Windows-only guard; fails on Linux by design).
- **After changes:** `1 failed, 21 passed, 1 skipped` — same Windows-only failure, 4 new tests added and passing. No existing test was broken.

Note on `forge`/`anvil`: Foundry 1.10.1 was available in `/workspace/.foundry/bin` (not on `PATH`); the script discovers it there. On the home PC, `forge`/`anvil` on `PATH` is found automatically; if absent, the script writes modeled-only rows with `foundry_available=false`.

---

## 6. Remaining P1 optional experiments (home PC; not in this branch)

1. **x402 v2 wire format (`PAYMENT-SIGNATURE` / `PAYMENT-REQUIRED` / `PAYMENT-RESPONSE`)** — byte, header overhead and HPACK/QPACK comparison against v1 `X-PAYMENT`.
2. **Multi-proxy / runtime matrix** — Nginx, Apache, HAProxy, Envoy, Node.js, FastAPI/Uvicorn header-limit thresholds (configured limit vs measured failure threshold).
3. **SLH-DSA (FIPS 205) and ML-DSA-87 (NIST L5)** — size, local latency, modeled calldata/EIP-7623 cost (SLH-DSA hash-based alternative is currently cited only via Sie [26] and Virani [27]).
4. Optional: an audited verifier / precompile status update (all four PQC precompile EIPs remain Draft as of 2026-12-05).

---

## 7. Cross-review checklist (for the second reviewer tool)

Branch: `paper/jisa-revision-v2`. Files to review first: `paper/docs/security_analysis_v2.md`, `paper/artifacts/pqc_gas_tx_decompose.csv`, `paper/artifacts/pqc_gas_tx_decompose.json`, `paper/artifacts/l1_l2_eip7623_sensitivity.csv`, `paper/artifacts/related_work_quantitative.csv`, `paper/docs/related_work_comparison_v2.md`, `benchmarks/pqc_gas_tx_decompose.py`, `contracts/src/TxGasHarness.sol`.

1. **Author & metadata integrity.** Confirm every new file keeps `Jongjae Lee`, `Independent Researcher`, `privat@naver.com`, ORCID `0009-0001-2693-1482`; no Yonsei affiliation was introduced.
2. **No fabricated numbers.** Spot-check every number in `security_analysis_v2.md` against the CSVs/JSON: measured tx gas (26,993 / 8,384,643 / 4,927,663 / 31,319,143 / 3,935,714), floor values (5,270 / 101,720 / 687,820 / 331,300 / 81,300), modeled sums (52,653 / 8,416,454 / 31,160,459 / 3,948,052 / 31,189,500), V2/V3 values (46,097 / 81,983 / 819.83), ratios (308.62×, 1,150.30×), challenge-cost dollars.
3. **EIP-7623 correctness.** Verify `tx.gasUsed = 21000 + max(4·tokens + execution, 10·tokens)`, `tokens = zero + 4·nonzero`; confirm `formula_matches_receipt = true` for all measured rows and that the floor does not bind for any verifier tx; confirm no artifact treats the floor as a saving.
4. **Measured vs modeled labels.** Confirm measured rows carry `evidence_source = local_anvil_receipt` and `tx_hash`; modeled rows carry `execution_gas_source = measured_upstream_kat_pqc_gas_real_csv` or the hybrid sum label; L1/L2 assumptions appear only in `_assumed` columns; L2 is never described as measured.
5. **Block-limit probes.** Confirm the JSON records: 30M → rejected above limit / out-of-gas at 29.9M; 36M → success at 31,319,143; Osaka + EIP-7825 cap → out-of-gas at 16,777,216 and refusal at 16,777,217.
6. **ML-DSA-65 challenge-gas paradox.** Check the argument in `security_analysis_v2.md` §4.3.1: 31,319,143 > 30M and > 16,777,216 → single-tx fraud proof impossible → three options (challengeable-pool restriction to Falcon-512 / ML-DSA-44, interactive bisection, split state machine); check that option 1 is the only one supported by measured gas and that options 2–3 are labelled design-only.
7. **Algorithms 1–2 completeness.** Check that Algorithm 1 binds `DOMAIN_SEPARATOR` (chainId, verifyingContract, version), `epoch`, `nonce`, canonical leaf hash, root, bond, challenge window; Algorithm 2 checks inclusion (Merkle proof), nullifier/`spent`, verifier call with gas bound, availability challenge, slashing.
8. **Attack–defence matrix.** Verify every row carries exactly one of `enforced_by_contract` / `economic_assumption` / `out_of_scope` (with combinations marked), and that ML-DSA-65 single-tx challenge, HNDL confidentiality, and transport reliability are marked `out_of_scope` where appropriate.
9. **Related-work extraction rule.** Confirm `related_work_quantitative.csv` contains only numbers found in `paper/references_verified.md` / `paper/draft_en.md` / `related_work_matrix.csv`, and that missing metrics say `not reported in repo source`. Specifically check Sie [26] (1,192,929 / 8,128,360 / 4,818,843 / 1,547,336 / 112,490 / 319,585; Falcon 666 B), Virani [27] (1.78–1.84M / 965–990k / 349–621k / 18–40× / 3,000 / 59,712), Kysil [28] (222,114 / 4.36M / 11.6M), Mikhaiel & Ghadafi [40] (13 configurations), Wang [39] (15 facilitators).
10. **Scope boundary.** Confirm the `open_x402_insurance_guard` comparison section claims no overlap: policy gate (S1–S4 business-state predicates, BR/FPR/latency) vs signature-suite migration cost (bytes/gas/commitment/economics).
11. **Artifact provenance hygiene.** Confirm existing artifacts' hashes are unchanged (`python3 -m paper.scripts.audit_artifacts` passes), only `run_manifest.json` gained one entry and `benchmarks/common.py` gained the three new artifact names.
12. **Test status.** Confirm `python3 -m pytest -q` reports the same single Windows-only failure (`tests/test_environment.py::test_supported_python_runtime`) with no new failures, and that the 4 new decomposition tests pass.
13. **Branch hygiene.** Confirm `paper/jisa-revision-v2` was branched from `origin/main` (`516065d`) and that `main` was not modified or pushed.
