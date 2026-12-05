# Claude independent pre-submission cryptographic code review

This document is the full written output of one AI-assisted pre-submission
review summarized in [`paper/ai_review_provenance.md`](../ai_review_provenance.md).
It is **review metadata and findings only** — not a formal audit, certification,
or proof of cryptographic security.

- **Repository:** `leeyonsei78/open_x402_pqc_bottleneck`
- **Frozen review commit:** `b2bca23b6f0c68fced47b69392b440b685ad488a`
- **Tool / model:** Claude Code, Claude Opus 4.8
- **Posture:** Read-only review. No source files were modified, and no fix was
  silently applied, as part of the review. Prior AI conclusions were not
  trusted; every claim below was re-derived from source or from execution.

---

## 1. Review questions (as posed)

**Review targets**

- `contracts/lib/veripq/`
- `contracts/test/VeriPQ_MLDSA65_KAT.t.sol`
- `contracts/test/vectors/ml_dsa_65_verify.json`
- `benchmarks/pqc_gas_robustness.py`
- `paper/artifacts/pqc_gas_robustness.json`
- `paper/artifacts/pqc_verifier_provenance.json`
- `paper/artifacts/artifact_provenance.json`

**Questions**

1. Does the vendored ML-DSA-65 SHAKE verifier appear consistent with FIPS 204 at
   the algorithmic level?
2. Check SHAKE/domain-separation usage, public-key parsing, signature parsing,
   challenge reconstruction, norm checks, hint handling, rejection conditions,
   and failure behavior.
3. Check malformed or adversarial public keys, signatures, messages, contexts,
   lengths, non-canonical encodings, truncation, trailing bytes, and boundary
   values.
4. Check Solidity integer arithmetic, memory handling, calldata handling, loops,
   array bounds, assembly, and possible denial-of-service behavior.
5. Determine what the three valid KATs and three mutation tests actually prove,
   and what they do not prove.
6. Check whether the code is merely a vendored external implementation or whether
   this repository changed cryptographic logic.
7. Check whether the gas measurement boundary really measures only
   `gasleft_delta_inside_verify_call` and not the complete transaction, event
   emission, vector parsing, or test harness overhead.
8. Check whether the paper correctly limits the result to this concrete Solidity
   implementation and compiler configuration.

---

## 2. Environment (recorded)

| Item | Value |
|---|---|
| `git rev-parse HEAD` | `b2bca23b6f0c68fced47b69392b440b685ad488a` |
| `git status --short` | clean at start |
| `forge --version` | `forge 1.10.1` (commit `7c15a1dd`, 2026-11-26) |
| `anvil --version` | `anvil 1.10.1` (commit `7c15a1dd`, 2026-11-26) |
| `python --version` | `Python 3.13.3` |
| Solidity config | `solc_version = "0.8.24"`, `optimizer = true`, `optimizer_runs = 200`, `via_ir` unset (false); `fs_permissions` read `test/vectors` |
| git `core.autocrlf` | `true`; `core.eol` unset; **no `.gitattributes`** present in the repository |

---

## 3. Findings

Format per finding: ID / Severity / Category / File:line / Finding / Why it
matters / Reproduction or reasoning / Recommended action / Confidence.

### F-C1 — Comment typo "ML-DSA-64"
- **Severity:** Informational — **Category:** cryptographic correctness
- **File:line:** `contracts/lib/veripq/src/mldsa/MLDSA65Core.sol:13`
- **Finding:** Comment reads "the ML-DSA-64 (FIPS 204)". No "ML-DSA-64"
  parameter set exists; should be ML-DSA-65. Label only; no code effect.
- **Why it matters:** Reviewer-facing confusion in a cryptographic file.
- **Reasoning:** Direct read.
- **Recommended action:** Fix the comment, or confirm it is upstream-verbatim.
- **Confidence:** High

### F-C2 — Algorithmic consistency with FIPS 204 (positive result)
- **Severity:** Informational — **Category:** cryptographic correctness
- **File:line:** `MLDSA65Core.sol`, `poly/BitPacking.sol`, `poly/PolyVec.sol`,
  `poly/Sampling.sol`, `math/Rounding.sol`, `math/Field.sol`, `crypto/SHAKE256.sol`,
  `crypto/Sponge.sol`
- **Finding:** At the source-reading level the verifier is consistent with
  FIPS 204 for pure (non-prehash) ML-DSA-65 verification:
  - Parameters correct: `Q=8380417`, `N=256`, `(K,L)=(6,5)`, `TAU=49`,
    `ETA=4`, `OMEGA=55`, `LAMBDA=192`, `GAMMA1=2^19`, `GAMMA2=(Q-1)/32`,
    `BETA=196`, `PK=1952`, `SIG=3309`, `CTILDE=48`.
  - Domain separation: `mPrime = 0x00 ‖ len(ctx) ‖ ctx ‖ message`, reject
    `ctx.length > 255`; `tr = SHAKE256(pk, 64)`, `mu = SHAKE256(tr ‖ mPrime, 64)`;
    SHAKE256 rate 136, pad `0x1F`, 24 rounds.
  - Parsing: `pk.length`, `sig.length`, `mu.length` all checked before use.
  - `z`: 20-bit unpack → `subFromX(GAMMA1)` → reject if `‖z‖∞ ≥ GAMMA1−BETA`.
  - Hint: `decodeHintBits` enforces strictly-increasing indices, cumulative
    bound, `till ≤ OMEGA`, trailing-zero bytes (FIPS 204 Alg. 21), plus a
    redundant `countOnes > OMEGA` guard.
  - `SampleInBall` (Alg. 29), `Decompose`/`UseHint` (Alg. 36/40) match FIPS —
    `UseHint` correctly returns `r1` when centered `r0 == 0`.
  - Challenge check compares all 48 c̃ bytes.
- **Why it matters:** No obvious algorithmic deviation; this does **not** prove
  correctness.
- **Reasoning:** Line-by-line read against FIPS 204; 3 valid KATs verify and 3
  single-bit mutations reject (executed).
- **Recommended action:** None directly; see F-T1/F-T2/F-Q6.
- **Confidence:** Medium (source review + small KAT set; not a differential test
  or proof).

### F-R1 — (Blocking) Provenance/audit gate fails on a fresh Windows checkout
- **Severity:** High — **Category:** provenance / reproducibility
- **File:line:** `paper/scripts/build_artifact_provenance.py` (`_sha256(current_bytes)`),
  `paper/scripts/audit_artifacts.py:445-449` (hashes working-tree bytes),
  `paper/artifacts/artifact_provenance.json` (all records), repo-wide absence of
  `.gitattributes`
- **Finding:** The provenance index stores SHA-256 of the **LF** artifact bytes
  (git blobs). On a fresh checkout with git default `core.autocrlf=true`
  (Windows), text artifacts are materialized with **CRLF**, so their SHA-256 no
  longer matches the index. `python -m paper.scripts.audit_artifacts` exits `1`
  with "artifact provenance hash drifted" for every artifact, and `pytest` fails
  `tests/test_artifact_audit.py::test_committed_evidence_audit_passes`. Every
  drift checked was a **pure line-ending difference with zero content difference**
  (git-blob LF hash and CRLF→LF-normalized working-tree hash both equal the
  recorded value).
- **Why it matters:** This is the project's own M6/M7/M9 evidence gate, and it
  does not pass on the declared #1 platform (Windows 11) straight from
  `git clone`, undermining the "every number is clean-run-linked" claim — even
  though the underlying measurements are reproducible.
- **Reproduction:**
  - `sha256sum paper/artifacts/pqc_gas_real.csv` (worktree) = `5c553f59…`;
    `git show HEAD:…pqc_gas_real.csv | sha256sum` = `c6d0de74…` = provenance value.
  - `python -m paper.scripts.audit_artifacts` → exit 1, ~22 "hash drifted" lines.
  - `python -m pytest -q` → `1 failed, 18 passed` (the committed-evidence audit).
- **Recommended action:** Add a `.gitattributes` pinning artifacts to LF
  (e.g. `*.csv text eol=lf`, `*.json text eol=lf`, `*.svg text eol=lf`),
  `git add --renormalize .`, re-commit; **or** hash line-ending-normalized bytes
  in both scripts. Re-run the audit on a fresh Windows clone before submission.
- **Confidence:** High

### F-T1 — (Blocking) Twelve curated negative KAT vectors are unused
- **Severity:** High — **Category:** test coverage
- **File:line:** `contracts/test/vectors/ml_dsa_65_verify.json` (15 vectors),
  `contracts/test/VeriPQ_MLDSA65_KAT.t.sol:38-65`
- **Finding:** The vector file holds **15** vectors with `expected`/`reason`
  fields: **3 valid** (indices 0, 4, 6) and **12 adversarial** (`expected:false`):
  "modified signature - hint" (1, 8, 13), "modified message" (2, 12, 14),
  "modified signature - z" (3, 10, 11), "modified signature - commitment"
  (5, 7, 9). The harness hardcodes only 0/4/6 as valid and **never reads
  `expected`/`reason`**. `test_negative_mutations` flips only **byte 0** of
  message/sig/pk on vector 0. Flipping `sig[0]` corrupts c̃ (the challenge), so
  it is caught by the final commitment comparison; it does **not** reach the
  z-norm branch (z begins at byte 48) or the hint-decode branch (hint begins at
  byte 3248). The hint, z-norm, and commitment rejection paths are therefore
  **not exercised by any negative KAT**.
- **Why it matters:** The repo ships exactly the negative vectors needed to
  validate `decodeHintBits`, the `‖z‖∞` bound, and w1/commitment reconstruction,
  but validates none of them. Correct rejection is the security-critical half of
  a verifier.
- **Reproduction:** Parsed the JSON (15 vectors with listed reasons); grep
  confirms only this test reads the file and it never references `expected`.
- **Recommended action:** Drive all 15 vectors from the file, asserting
  `verify(...) == expected`.
- **Confidence:** High

### F-T2 — Thin negative/boundary coverage; untested entry points
- **Severity:** Medium — **Category:** test coverage
- **File:line:** `contracts/test/VeriPQ_MLDSA65_KAT.t.sol`
- **Finding:** Only the 4-arg `verify(pk,msg,sig,ctx)` is tested. Untested:
  3-arg `verify` (empty-ctx API), `verifyInternal`, `verifyCore`;
  `ctx.length > 255` rejection; wrong-length pk/sig/mu; trailing/truncated bytes;
  non-canonical `t1`/hint; high-byte (vs byte-0) mutations; and any
  cross-implementation differential across many vectors. The empty-ctx value
  path is incidentally hit by vector 4 (`ctx=0`), but not the 3-arg API.
- **Why it matters:** Length and malformed-input rejection paths are asserted by
  code reading only.
- **Recommended action:** Add length/boundary/`ctx>255`/malformed-encoding
  negatives; exercise the 3-arg API.
- **Confidence:** High

### F-M1 — Gas boundary excludes transaction-level costs; inlined internal call
- **Severity:** Medium — **Category:** measurement / manuscript claim
- **File:line:** `contracts/test/VeriPQ_MLDSA65_KAT.t.sol:67-86`;
  `contracts/lib/veripq/src/mldsa/MLDSA65.sol:8,21` (library with `internal`
  verify); `paper/draft_en.md:509-510`
- **Finding:** `gasUsed = gasStart - gasleft()` around `MLDSA65.verify(...)`
  measures only the verify region and **excludes vector parsing and event
  emission** (confirmed: inner delta 31,050,059 vs full `test_gas()` 36,222,839 ≈
  5.17M harness overhead). However `MLDSA65.verify` is an **`internal` library
  function → inlined**; there is no `CALL`/`STATICCALL`. The measured delta also
  excludes the 21,000 tx base cost, calldata gas for the ~1,952-B pk + ~3,309-B
  sig, and call/return and memory-expansion overhead. The number is a **lower
  bound on in-memory compute**, not an on-chain verification transaction cost.
  The label and prose "the verifier call" slightly imply an actual call.
- **Why it matters:** A reader could mistake 31.05M for a deployable tx cost; the
  real transaction is strictly larger.
- **Reproduction:** `forge test --match-path … -vvvv` (gas events reproduce
  exactly); compared inner vs function gas; library is `internal`.
- **Recommended action:** State that verify is an inlined internal library
  function and that the boundary excludes tx base, calldata, and call overhead
  (lower-bound framing). The existing "not the complete test transaction"
  sentence is good but under-specifies this.
- **Confidence:** High

### F-M2 — n=3 descriptive spread, correctly scoped
- **Severity:** Informational — **Category:** measurement
- **File:line:** `benchmarks/pqc_gas_robustness.py:41-52`;
  `paper/draft_en.md:552-557`
- **Finding:** `summary` is computed over the **3 distinct vectors** (0,4,6), so
  `stddev_population`/`p50` describe input-to-input spread, not run-to-run noise
  (EVM gas is deterministic; values reproduced identically). The manuscript
  already states this explicitly.
- **Recommended action:** None.
- **Confidence:** High

### F-M3 — Single verification exceeds the mainnet block gas limit (unstated)
- **Severity:** Informational — **Category:** manuscript claim
- **File:line:** `paper/artifacts/pqc_gas_robustness.json` (vector 0 = 31,050,059)
- **Finding:** Vector 0 at 31,050,059 gas exceeds the ~30,000,000 Ethereum
  mainnet block gas limit — before the F-M1 calldata/base costs. The manuscript
  does not state this, though it supports the "bottleneck" thesis.
- **Recommended action:** Optionally note that a single pure-Solidity ML-DSA-65
  verification already exceeds a block's gas budget. Not an error.
- **Confidence:** High

### F-S1 — Unbounded rejection-sampling loops
- **Severity:** Low — **Category:** Solidity safety
- **File:line:** `poly/Sampling.sol:42-48` (`expandA4`), `poly/Sampling.sol:96-107`
  (`sampleInBall`)
- **Finding:** Both loops iterate until enough coefficients are sampled, with no
  explicit iteration cap; termination relies on XOF output statistics and
  ultimately the gas limit. For adversarial input this cannot hang (out-of-gas
  revert), but it is not a fixed-gas verifier.
- **Why it matters:** For any real on-chain deployment this is a potential
  gas-griefing / variable-cost surface; in this KAT harness it is benign.
- **Recommended action:** For deployment, bound iterations defensively; for the
  paper, note verify gas is input-dependent.
- **Confidence:** Medium

### F-S2 — Wide `mload` single-byte reads (memory-safe)
- **Severity:** Informational — **Category:** Solidity safety
- **File:line:** `poly/BitPacking.sol:41,80`, `MLDSA65Core.sol:175-180` (`slice`)
- **Finding:** Byte reads use `shr(248, mload(ptr))`, loading 32 bytes and
  keeping one. This over-reads adjacent zero-extended memory, but the kept byte
  is always the intended in-bounds byte, and all accesses are preceded by exact
  length checks on `pk`/`sig`. `slice` uses `mcopy` into a freshly allocated
  destination. No OOB write; `assembly ("memory-safe")` annotations are
  appropriate.
- **Recommended action:** None.
- **Confidence:** High

### F-P1 — Falcon-512 provenance repository likely mislabeled
- **Severity:** Low — **Category:** provenance
- **File:line:** `paper/artifacts/pqc_verifier_provenance.json` (falcon-512 entry)
- **Finding:** The `falcon-512` entry lists
  `source_repository: https://github.com/ZKNoxHQ/ETHDILITHIUM`. ZKNox's Falcon
  verifier normally lives in `ETHFALCON`, not `ETHDILITHIUM`. (Falcon is outside
  the primary review targets, but this artifact is in scope.)
- **Why it matters:** A provenance mislabel could misdirect verification of the
  Falcon source pin.
- **Recommended action:** Confirm the correct upstream repo/commit for the
  Falcon-512 verifier and correct the field if wrong.
- **Confidence:** Medium

### F-MS1 — Negative-test wording overstates coverage
- **Severity:** Medium — **Category:** manuscript claim
- **File:line:** `paper/draft_en.md:30-31, 528-529`;
  `paper/artifacts/pqc_verifier_provenance.json` (`negative_tests: 3`)
- **Finding:** "pass three mutation-based negative tests covering message,
  signature, and public-key changes" is literally true but, read with the 12
  unused curated negatives (F-T1) and the fact that the signature mutation only
  perturbs c̃, overstates the breadth of rejection testing.
- **Recommended action:** State that the three negatives are single-byte flips
  exercising the commitment-comparison path, and that the file's curated
  hint/z/commitment negative vectors are (currently) not executed — or execute
  them and update the count.
- **Confidence:** High

### F-MS2 — Reproducibility section silent on the Windows audit failure
- **Severity:** Low (elevates with F-R1) — **Category:** manuscript claim
- **File:line:** `paper/draft_en.md:764-806`
- **Finding:** Section 9 presents the artifact map and clean-run linkage as
  authoritative but does not disclose that, as committed, the SHA-256 audit only
  validates on LF checkouts and fails on the #1 platform (F-R1).
- **Recommended action:** Fix F-R1, then the section can stand; otherwise
  disclose the `.gitattributes`/line-ending requirement.
- **Confidence:** High

### F-Q6 — Upstream byte-equivalence not verified
- **Severity:** Informational — **Category:** cryptographic correctness / provenance
- **File:line:** `contracts/lib/veripq/README.md`, SPDX headers,
  `paper/artifacts/pqc_verifier_provenance.json`
- **Finding:** In-repo evidence (MIT SPDX headers, README pinning upstream
  `itzmeanjan/veripq@453ffd6…`, provenance commit) indicates a vendored upstream
  with a **documented pragma-only lowering to `^0.8.24`, "without logic
  changes."** A byte-level diff of the vendored files against upstream
  `453ffd6…` (and the referenced ml-dsa C++ reference) was **NOT EXECUTED** — it
  requires cloning the upstream repositories over the network, outside this
  offline read-only review. I cannot cryptographically confirm "no logic change";
  I report only that the in-repo code reads as FIPS-consistent (F-C2). The
  repository's own authored layer is the test harness,
  `benchmarks/pqc_gas_robustness.py`, and the `paper/artifacts/*` provenance.
- **Recommended action:** Run and record a diff against upstream `453ffd6…` to
  substantiate the "pragma-only" claim.
- **Confidence:** High (about the limitation)

---

## 4. Summary verdicts

- **CRYPTOGRAPHIC_CORRECTNESS:** CONDITIONAL — reads as FIPS 204-consistent at the
  algorithmic level (F-C2) and passes 3 valid KATs, but upstream byte-equivalence
  was not diffed (F-Q6) and the security-critical rejection paths are not covered
  by negative KATs (F-T1). Not a proof.
- **SOLIDITY_SAFETY:** PASS (with low-severity notes F-S1, F-S2) — bounded-by-
  constant loops, `addmod`/`mulmod` field arithmetic, length checks before
  indexing, memory-safe assembly; only caveat is input-dependent gas via
  rejection sampling.
- **TEST_COVERAGE:** CONDITIONAL — valid-vector + gas coverage is adequate;
  negative/adversarial and boundary coverage is materially incomplete (F-T1, F-T2).
- **GAS_MEASUREMENT:** PASS — the boundary measures only the verify region
  (excludes parsing/events, reproduces exactly), subject to the scope caveat that
  it is an inlined internal call excluding tx/calldata/call overhead (F-M1);
  descriptive stats correctly scoped (F-M2).
- **REPRODUCIBILITY:** FAIL — forge/pytest build and the gas numbers reproduce
  exactly, but the committed-evidence audit
  (`audit_artifacts` / `test_committed_evidence_audit_passes`) fails on a fresh
  Windows checkout due to CRLF line-ending drift on 22/23 artifacts (F-R1).
- **MANUSCRIPT_SCOPE:** CONDITIONAL — generally careful and well-hedged, but
  negative-test wording overstates coverage (F-MS1) and the reproducibility
  section omits the Windows audit failure (F-MS2).

---

## 5. Blocking findings (resolve before submission)

1. **F-R1** (High) — Clean-run provenance audit fails on a fresh Windows checkout
   (line endings). The project's own evidence gate is red on its primary platform.
2. **F-T1** (High) — 12 curated negative KAT vectors (hint/z/commitment/message)
   present but unused; the hint, z-norm, and commitment rejection branches are
   untested.
3. **F-MS1** (Medium) — Correct the negative-test claim to match what is actually
   executed (or execute the curated negatives).

## 6. Non-blocking findings

- **F-M1** (Medium) — Document the inlined-internal-call nature and exclusion of
  tx base/calldata/call overhead (lower-bound framing).
- **F-T2** (Medium) — Add length/boundary/`ctx>255`/malformed-encoding negatives;
  exercise the 3-arg API.
- **F-S1** (Low) — Note input-dependent verify gas (rejection sampling).
- **F-P1** (Low) — Verify/correct the Falcon-512 `source_repository`.
- **F-MS2** (Low) — Disclose or fix the line-ending reproducibility requirement.
- **F-C1** (Info) — "ML-DSA-64" comment typo.
- **F-M3** (Info) — Note that 31.05M gas already exceeds a mainnet block.
- **F-Q6** (Info) — Record an upstream byte-diff to back the "pragma-only" claim.

## 7. Missing tests recommended before submission

1. Drive **all 15 vectors** from `ml_dsa_65_verify.json` asserting
   `verify == expected` (covers hint/z/commitment/message rejection).
2. Length/boundary negatives: wrong-length pk/sig, `ctx.length == 255` (accept)
   and `== 256` (reject), truncation, trailing bytes.
3. Non-canonical-encoding negatives: non-increasing / over-count hint, trailing
   nonzero hint bytes, out-of-range `z` at the `GAMMA1−BETA` boundary.
4. Exercise the 3-arg (empty-ctx) `verify` API and, ideally,
   `verifyInternal`/`verifyCore`.
5. A differential / round-trip check against the Python ML-DSA backend across
   many vectors (beyond 3).
6. A CI assertion that `audit_artifacts` passes on a clean **Windows** checkout
   (guards F-R1 from regressing).

## 8. Exact wording limitations recommended for the paper

- "The reported gas is the `gasleft` delta across an **inlined internal library**
  verification over in-memory inputs. It **excludes** the 21,000-gas transaction
  base cost, calldata gas for the public key and signature, and inter-contract
  call overhead, and is therefore a **lower bound** on an on-chain verification
  transaction, not a deployable transaction cost."
- "For ML-DSA-65, the three reported figures are **three distinct valid KAT
  inputs, not repeated executions**; the standard deviation describes input
  sensitivity, not runtime noise or a confidence interval." (already present —
  keep.)
- "The ML-DSA-65 KAT suite verifies **three valid vectors** and **three
  single-byte (first-byte) mutations** of message, signature, and public key,
  which exercise the challenge/commitment comparison. The curated adversarial
  vectors targeting hint, z-norm, and commitment rejection are
  [executed / not executed]." (state truthfully.)
- "These gas and KAT results are specific to the pinned vendored, experimental,
  unaudited Solidity implementations (`veripq@453ffd6…`, ZKNox at the pinned
  commits) built with solc 0.8.24, optimizer on (200 runs), `via_ir` off. They
  are **not** standardized, production-verifier, or universal ML-DSA/Falcon gas
  constants." (already present — keep.)
- "No formal verification or proof of cryptographic correctness is claimed;
  algorithmic consistency with FIPS 204 was checked by source review and a small
  KAT set only."

---

## 9. Commands and raw observed results

```
git rev-parse HEAD                      -> b2bca23b6f0c68fced47b69392b440b685ad488a
git status --short                      -> (clean at start)
forge --version                         -> forge 1.10.1 (7c15a1dd, 2026-11-26)
anvil --version                         -> anvil 1.10.1 (7c15a1dd, 2026-11-26)
python --version                        -> Python 3.13.3
foundry.toml                            -> solc 0.8.24, optimizer=true, runs=200, via_ir unset(false)

cd contracts; forge build               -> success (lint warnings only, in MockUSDC.sol; out of scope)
forge test                              -> 16 passed; 0 failed (6 suites)
forge test --match-path test/VeriPQ_MLDSA65_KAT.t.sol -vvvv:
    test_gas            RealPQCGasVector(ml-dsa-65, 0, 31050059)   [test fn gas 36,222,839]
    test_gas_vector_4   RealPQCGasVector(ml-dsa-65, 4, 29081997)
    test_gas_vector_6   RealPQCGasVector(ml-dsa-65, 6, 28537768)
    test_negative_mutations  NegativePQCTests(ml-dsa-65, 3)        -> PASS
    test_valid_kats          KATVectorsVerified(ml-dsa-65, 3)      -> PASS
    Suite: 5 passed; 0 failed

python -m benchmarks.pqc_gas_robustness -> vector0=31050059, vector4=29081997, vector6=28537768
    summary: count=3, min=28537768, max=31050059, mean=29556608,
             stddev_population=1079148.8059765745, p50=29081997
    (identical to committed pqc_gas_robustness.json)

python -m paper.scripts.audit_artifacts -> exit 1
    "artifact provenance hash drifted" for the committed artifacts on a CRLF working tree
    Classification: pure line-ending drift (git-blob LF hash == provenance); content diffs: none

python -m pytest -q                     -> 1 failed, 18 passed
    FAILED tests/test_artifact_audit.py::test_committed_evidence_audit_passes

SHA-256 — git blob (LF, == provenance) vs fresh Windows working tree (CRLF):
  pqc_gas_robustness.json   blob/prov e571210d90296a9716996dbf6a19f257c963cf10c9471265cd0f683747e99c26
                            CRLF      0af70697b971c848501cbdc20db68404706ac79aef6b221b1092070a2e2566e0
  pqc_gas_real.csv          blob/prov c6d0de74cbc43aeeb991ed0168f79fec351b303888a60ac4e3ea93cc2fcdbe20
                            CRLF      5c553f595c5175879073ce50cdd5e6f632d606b366adf22e3133d91a9afa4a54
  pqc_verifier_provenance.json blob/prov 4552c013b87ff2a9246a7e5bc6679e036c2431dee0e9faa2af4cf02f2f1274e8
                            CRLF      3eaf826aa005114dfd18ab50b4cbcf2ce9c68c50e551156d58bf9d35c6fce37d

NOT EXECUTED:
  - anvil settlement round-trip (not required by any finding).
  - Byte-level diff of vendored sources vs upstream pinned commits (F-Q6): requires
    network clone of upstream repos; outside this offline, read-only review.
```

---

*Generated as review documentation. The findings above are observations for the
author's consideration; none has been applied to the codebase by this review.*
