# Submission history — `open_x402_pqc_bottleneck`

**Internal repository record (author reference only).**
This file is **not** part of any submission package. Manuscript, cover letter,
declarations and XML metadata must never mention the prior journals,
manuscript IDs or editors recorded here (see the trace-check files in
`documents/jsuper-upload-20261226/jsuper_traces_check.txt`).

**Author metadata used in every version:** Jongjae Lee, Independent Researcher
(no university affiliation), privat@naver.com, ORCID 0009-0001-2693-1482.

---

## 1. Lineage (chronological)

| # | Journal | Manuscript ID | Submitted (KST) | Decision (KST) | Handling editor | Reason | Resubmission restriction | Next step |
|---|---|---|---|---|---|---|---|---|
| 1 | Computer Networks (Elsevier) | `COMNET-D-26-10821` | 2026-12-18 20:00 | 2026-12-21 21:28 desk reject | Tommaso Melodia | Out of scope | none stated | Reframed for a systems/computing journal (FGCS) |
| 2 | Future Generation Computer Systems (Elsevier) | `FGCS-D-26-07260` | 2026-12-22 09:55 | 2026-12-23 01:15 desk reject | Michela Taufer | Out of scope; no reconsideration | no reconsideration | Retargeted to Computer Communications |
| 3 | Computer Communications (Elsevier) | `COMCOM-D-26-05800` | 2026-12-23 07:57 | 2026-12-25 05:01 desk reject | Damla Turgut | "Security is no longer within the journal scope." (scope, not quality) | none stated | Retargeted to a security-journal scope (JISA) the same morning |
| 4 | Journal of Information Security and Applications (Elsevier) | `JISAS-D-26-10736` | 2026-12-25 08:16 | 2026-12-25 22:22 desk reject | Anthony TS Ho | Scope **accepted** ("falls within the aim and scope of this journal"); rejected for "lack of sufficient novelty" and "Paper lacked in-depth technical details and comparative analysis and somewhat superficial in its presentation" | none stated | Technical strengthening branch `paper/jisa-revision-v2`, then reframed for *The Journal of Supercomputing* |
| 5 | *(technical branch, not a submission)* `paper/jisa-revision-v2` | commit `130f7c283dc7f21f67999c035cb6138ed3178cb8` | 2026-12-26 01:36 | — | — | Adds the validated technical material the JISA desk reject asked for (see §2) | — | Basis of `paper/jsuper-submission` |
| 6 | The Journal of Supercomputing (Springer Nature; ISSN 0920-8542 / 1573-0484; SCIE Q2, Scopus Q1; hybrid, subscription route `$0`) | *(not yet submitted)* | — | — | — | Branch `paper/jsuper-submission`: reframed for performance measurement, system bottlenecks, transaction-level gas decomposition and commitment-based migration | — | **Pending**: Springer Nature returned HTTP 503 on 2026-12-26 morning; re-check official scope and the subscription option on `link.springer.com/journal/11227` before SNAPP submission |
| 7 | *(P1 measurement branch, not a submission)* `exp/p1-performance-matrix` | commit `cb210d5fea5be67cc61c2ab95cc19e9824a91ea6` | 2026-12-26 | — | — | Adds the x402 v1/v2 wire comparison, runtime header-threshold matrix and extended-scheme measurements (see §2.1); merged into `paper/jsuper-submission` | — | Integrated in Sections 4.6 and 5.6 (Tables 26–28); package rebuilt and re-verified |

### Status note (2026-12-26, P1 integrated)

- `paper/jsuper-submission` carries the submission package prepared on
  2026-12-26 (`paper/jsuper/`, `documents/jsuper-upload-20261226/`).
- On 2026-12-26 the P1 measurement branch `exp/p1-performance-matrix`
  (`cb210d5`) was merged into `paper/jsuper-submission` without touching
  `main`, `paper/jisa-revision-v2` or `exp/p1-performance-matrix`. The JSuper
  manuscript, cover letter, declarations and checklist were updated and
  re-verified (`jsuper_traces_check.txt` PASS, forbidden strings 0, abstract
  149 words, 29 tables, 57 references).
- The Springer Nature site (`link.springer.com/journal/11227`) was returning
  **HTTP 503** during the preparation window, so the live aim-and-scope text,
  article types and the subscription publishing option could not be confirmed
  from the official page that morning. The scope wording and the 100–150-word
  abstract / 4–6 keyword requirements were checked through public mirrors; the
  official page check remains open before the SNAPP submission.
- No SNAPP draft was created and no submit button was pressed.

---

## 2. What `paper/jisa-revision-v2` (`130f7c2`) added

| Addition | Where | Evidence label |
|---|---|---|
| Measured end-to-end transaction gas receipts on local Anvil 1.10.1 (`--hardfork prague`): ECDSA 26,993; ML-DSA-44 8,384,643 (plus one-time `setKey` 4,927,663); ML-DSA-65 31,319,143; Falcon-512 3,935,714; EIP-7623 formula matches every receipt | `paper/artifacts/pqc_gas_tx_decompose.csv`, `.json`; `benchmarks/pqc_gas_tx_decompose.py`; `contracts/src/TxGasHarness.sol` | measured |
| Modeled wire-calldata EIP-7623 rows: ECDSA 52,653; ML-DSA-44 8,416,454; ML-DSA-65 31,160,459; Falcon-512 3,948,052; hybrid 31,189,500 | same | modeled |
| Block-limit and EIP-7825 probes: 30M block out-of-gas (29.9M fail), 36M block success (31,319,143), Osaka + EIP-7825 cap (16,777,216) out-of-gas | `pqc_gas_tx_decompose.json → block_limit_probes` | measured |
| **ML-DSA-65 challenge-gas paradox**: 31,319,143 > 30M block and > 16,777,216 EIP-7825 cap → single-transaction fraud proof impossible → restricted challengeable pool (Falcon-512, ML-DSA-44) / bisection / split state machine | `paper/docs/security_analysis_v2.md` §4.3.1 | measured + design options |
| Threat model: actors, adversary classes, trust assumptions; Algorithm 1 (Optimistic Commitment Batching), Algorithm 2 (Single-Leaf PQC Dispute); 12-row attack–defence matrix (`enforced_by_contract` / `economic_assumption` / `out_of_scope`) | `security_analysis_v2.md` §2–§6 | specification |
| 47-row quantitative related-work comparison (Sie, Virani, Kysil, Mikhaiel & Ghadafi, Wang et al.) | `paper/artifacts/related_work_quantitative.csv`, `paper/docs/related_work_comparison_v2.md` | verbatim from sources, NR for unreported |
| L1 (0.001 / 0.01 / 0.1 gwei, $3,000 ETH) and `_assumed` L2 (Base / Optimism / Arbitrum) sensitivity, 396 rows | `paper/artifacts/l1_l2_eip7623_sensitivity.csv` | measured/modeled gas × assumed prices |

---

## 2.1 P1 performance matrix integrated into `paper/jsuper-submission` (2026-12-26)

Source branch `exp/p1-performance-matrix` (`cb210d5fea5be67cc61c2ab95cc19e9824a91ea6`;
commits `f4cae5e`, `2ff6eda`, `6574727`, `cb210d5`), merged into
`paper/jsuper-submission` as commit
`ff663a659cbc0bc4217df811b3a554e0231f278e`; protocol
`paper/p1_experiment_protocol.md` (`P1-performance-matrix/v1.0`,
SHA-256 `33f7ee19dc8c01139387111d059f9b6bf824d30ecade4700b0f476585ac65a3b`),
manifest `paper/artifacts/p1_run_manifest.json` (Windows 11
`10.0.26300`, Python 3.13.3, Foundry/Anvil 1.10.1).

| Addition | Where | Evidence label |
|---|---|---|
| x402 v1→v2 serialized envelope (n=100, 50 warm-up, seed 42): ECDSA 836→1,949 B; ML-DSA-44 7,289→8,394 B (v2 total over 8,192 B; signature line alone 7,552 B under it); ML-DSA-65 10,006→11,111 B; Falcon-512 3,414→4,520 B (stays under); Hybrid 10,177→11,278 B; HPACK v2 1,585 / 6,858 / 9,069 / 3,692 / 9,208 B | `paper/artifacts/x402_v2_wire_compare.csv`; `benchmarks/x402_v2_wire_compare.py`; §4.6, §5.6 Table 26 | measured (body totals `modeled_from_measured_json`, HPACK measured encoder output) |
| Local runtime header thresholds (`X-PAYLOAD`, exponential + binary search, max probe 1,048,576 B): Node.js http v22.15.1 HTTP 431 at 16,351-B line (last success 16,350 B; config 16,384); Python http.server 3.13.3 HTTP 431 at 65,537-B line (last success 65,536 B; config 65,536); FastAPI/Uvicorn 0.51.0 / fastapi 0.115.6 `measured_no_failure` to the probe ceiling (last success 1,048,589 B; introspected h11 default 16,384); Go, Nginx, Apache httpd, HAProxy, Envoy `not_run` (executable unavailable) | `paper/artifacts/multi_proxy_matrix.csv`; `benchmarks/multi_proxy_matrix.py`; §5.6 Table 27 | measured / configuration / not_run |
| Extended schemes (native `pqcrypto`, n=100, 50 warm-up): ML-DSA-87 sig 4,627 B, sign mean 1,157.635 µs, verify mean 348.764 µs, calldata 7,556 B, EIP-7623 floor 300,500 → lower bound 321,500 gas; SLH-DSA-SHA2-128s sig 7,856 B, sign 795,046.330 µs, verify 723.982 µs, calldata 8,228 B, floor 327,440 → 348,440 gas; SLH-DSA-SHA2-128f sig 17,088 B, sign 38,036.812 µs, verify 2,225.050 µs, calldata 17,444 B, floor 695,720 → 716,720 gas | `paper/artifacts/pqc_extended_schemes.csv`; `benchmarks/pqc_extended_schemes.py`; §5.6 Table 28 | size/latency measured; EIP-7623 calldata-only lower bound `modeled` (execution gas assumed 0; not a transaction measurement) |
| Existing sealed artifacts: SHA-256 mismatch 0 of 23 provenance records after the merge; `audit_artifacts` PASS; `pytest` 24 passed, 1 skipped, 1 failed (Windows-only `tests/test_environment.py::test_supported_python_runtime`) | `paper/artifacts/artifact_provenance.json`; `tests/test_p1_benchmarks.py` (3 new tests) | verification record |

Manuscript changes: abstract (149 words), Introduction scope paragraph and
contributions, §2.1, §2.2 (Tables 2–3), §2.3, Table 8, §4.2, new §4.6, §5.1,
new §5.6 (Tables 26–28), hypothesis table renumbered to Table 29, §7.1, §7.4,
Limitations items 15–17, §9 artifact list, §9.1, Statements Data availability,
§10 Conclusion, Appendix A; cover letter (P1 bullet and limits), declarations,
checklist.

---

## 3. Lessons learned

1. **Check journal scope before packaging, every time.** Three network
   journals (Computer Networks, FGCS, Computer Communications) removed
   security-oriented topics from scope within one week in December 2026.
   A scope desk reject wastes one to two days of packaging and queue time.
2. **A measurement-only contribution reads as "superficial" to security
   journals.** The JISA desk reject accepted the scope but asked for depth
   (novelty, technical detail, comparative analysis). The answer was a formal
   threat model, protocol algorithms, an attack–defence matrix, transaction-level
   decomposition and a quantitative related-work comparison — all added on
   `paper/jisa-revision-v2` before re-gating.
3. **Speak the target journal's scope vocabulary.** For *The Journal of
   Supercomputing* the abstract, title and contributions are framed around
   performance measurement, system bottlenecks, transaction-level gas
   decomposition and commitment-based batching (not a generic security claim);
   the introduction opens with the three system boundaries (HTTP header limit,
   EVM transaction/block gas limits, settlement interface).
4. **Formatting differs per journal.** JSuper expects an abstract of 100–150
   words (JISA allowed 250) and 4–6 keywords; Springer Nature expects a
   "Statements and Declarations" block before the reference list (Funding,
   Competing interests, Ethics approval, Consent to participate, Consent for
   publication, Data availability, Code availability, Author contributions,
   Acknowledgements, AI declaration) and a Data availability statement.
5. **Keep rejection history out of the submission documents.** Prior journals,
   IDs and editors appear only in this internal file; the package is scanned by
   `paper/jsuper/verify_submission.py` (all XML parts) and the result is stored
   in `jsuper_traces_check.txt`. Journal names in the reference list are normal
   bibliographic citations and are classified separately.
6. **Never overwrite the clean baseline.** Each journal gets its own branch;
   `main` stays the canonical, clean baseline. Technical strengthening lives
   on a `paper/<topic>-revision-vN` branch and is merged into the journal
   branch only when that journal is the chosen target.
7. **Do not reuse an old abstract word count across journals.** The 213-word
   JISA abstract had to be rewritten to the 138-word JSuper abstract; re-count
   after every edit.
8. **Verify the official journal page before submitting.** On 2026-12-26
   Springer Nature was returning HTTP 503; the official scope/subscription
   confirmation remains a pre-submit gate.
9. **Label wire-level, runtime-level and calldata-only results separately.**
   The P1 v1/v2 comparison is a serialized-byte measurement, not an HTTP
   replay; FastAPI/Uvicorn's introspected 16,384-B limit is a configuration
   value that did not coincide with an observed failure; and the extended
   schemes' EIP-7623 gas is a calldata-only lower bound with execution gas 0
   (no Solidity verifier exists for them). Five runtimes were not installed
   and are recorded `not_run`; no number is estimated for them.

---

## 4. Branching convention for future submissions

| Branch | Purpose | Rules |
|---|---|---|
| `main` | Canonical clean baseline (latest verified evidence + reference text) | Never push journal-specific packaging directly to `main` |
| `paper/<journal>-submission` (e.g. `paper/jsuper-submission`) | Journal-specific manuscript, cover letter, declarations, checklist, trace check (`paper/<journal>/`) | Cut from the chosen baseline branch; single-journal scope; clean of prior-journal traces |
| `paper/<topic>-revision-vN` (e.g. `paper/jisa-revision-v2`) | Technical strengthening / benchmark additions before re-gating | Keep measurements, artifacts and docs in one commit; do not modify `main` or older journal branches |

### Do / don't checklist for the next retarget

- [ ] Re-gate the journal: scope, article type, abstract limit, keyword count, APC/subscription route (`$0`), official site reachable.
- [ ] Cut `paper/<journal>-submission` from the latest strengthened branch.
- [ ] Reframe title, abstract, keywords and contributions to the journal's scope vocabulary.
- [ ] Keep every measured number verbatim from `paper/artifacts/`; keep the `measured` / `modeled` / `assumption` labels.
- [ ] Run `python3 -m paper.scripts.audit_artifacts` and `python3 -m pytest -q` (Linux: 1 Windows-only failure expected).
- [ ] Build the `.docx` package and run the journal-specific trace check; confirm 0 forbidden strings.
- [ ] Never write the prior-journal lineage into manuscript, cover letter, declarations or XML.
- [ ] Record the new submission row (ID, date, decision) in this file after submitting.
