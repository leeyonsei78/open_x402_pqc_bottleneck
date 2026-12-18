# AI-assisted pre-submission review provenance

This file records two independent AI-assisted pre-submission reviews of the
PQC measurement package. It is review metadata, not a cryptographic audit,
formal verification result, or measurement artifact.

## Frozen scope

- Repository: `leeyonsei78/open_x402_pqc_bottleneck`
- Frozen commit: `b2bca23b6f0c68fced47b69392b440b685ad488a`
- Review target: frozen PQC commit
- Review date/time: not recorded

## Claude review

- Tool: Claude Code
- Version: `v2.1.337`
- Model: Claude Opus 4.8
- Account/plan: Claude Pro
- Workspace: `C:\Users\user\AppData\Local\Temp\x402-pqc-claude-review`
- Dynamic execution: completed
- Reported verdict: `NEEDS_FIXES`
- Full report: [`paper/reviews/claude_pqc_review_b2bca23.md`](reviews/claude_pqc_review_b2bca23.md)
  (review questions, per-finding detail, verdicts, recommended tests, and raw
  observed results)

## Codex review

- Tool: Codex CLI
- CLI version: `0.174.0`
- Model: GPT-5.6-Luna
- Reasoning mode: `xhigh`
- Workspace: `C:\Users\user\AppData\Local\Temp\x402-pqc-codex-review`
- Dynamic execution: not completed; Foundry reported that it could not detect
  the user home directory in that review environment
- Reported verdict: `NEEDS_FIXES`

## Common findings

Both reviews independently identified the following limitations:

1. A fresh Windows checkout with `core.autocrlf=true` can materialize CRLF
   artifact bytes while `artifact_provenance.json` records LF Git-blob hashes.
   The evidence audit and its pytest gate therefore require a line-ending fix
   and a fresh-checkout re-run.
2. The ML-DSA-65 vector file contains 12 `expected=false` vectors that are not
   currently exercised by the Solidity harness. The current harness executes
   three valid vectors and three simple byte-mutation tests.
3. The direct gas result is scoped to the `gasleft` delta around an inlined
   internal verifier over in-memory inputs. It excludes transaction base gas,
   calldata gas, and external call overhead and must be described as
   implementation-specific lower-bound compute gas.
4. Exact byte/tree equivalence between all vendored files and the pinned
   upstream repository was not independently recorded.

## Positive findings

- The selected SHAKE path was judged structurally consistent with ML-DSA-65
  verification at the source-review level.
- No evident unintended acceptance or unsafe out-of-bounds access was found in
  the reviewed path.
- The gas boundary and the committed vector values were judged internally
  consistent.

## Interpretation

The reviews strengthen the submission package but do not constitute an
external human expert audit, formal verification, or proof of cryptographic
correctness. The unresolved findings must be fixed or explicitly bounded in
the manuscript before claiming a fully reproducible submission package.

## Resolution status (2026-12-18)

- Finding-by-finding status and verification commands:
  [`paper/reviews/review_resolution_20261218.md`](reviews/review_resolution_20261218.md)
- Upstream per-file byte comparison for the vendored sources:
  [`paper/reviews/upstream_provenance_diff_20261218.md`](reviews/upstream_provenance_diff_20261218.md)
- Full Claude review report:
  [`paper/reviews/claude_pqc_review_b2bca23.md`](reviews/claude_pqc_review_b2bca23.md)
- Codex experiment review reference:
  [`paper/experiment_review_reference.md`](experiment_review_reference.md)
