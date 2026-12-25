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

### Status note (2026-12-26)

- `paper/jsuper-submission` carries the submission package prepared on
  2026-12-26 (`paper/jsuper/`, `documents/jsuper-upload-20261226/`).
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
