# Upstream byte-level provenance diff (2026-12-18)

This note records a per-file comparison of the vendored Solidity verifier
sources against their pinned upstream commits. It resolves the pre-submission
review finding F-Q6 / P-01 ("upstream byte-equivalence not verified"). The
machine-readable per-file hashes are in
[`upstream_provenance_diff_20261218.json`](upstream_provenance_diff_20261218.json).

## Scope

| Vendored directory | Upstream repository | Pinned commit |
|---|---|---|
| `contracts/lib/veripq` | `https://github.com/itzmeanjan/veripq` | `453ffd627435f5bf5a47d77319d6fc6b39a44897` |
| `contracts/lib/zknox-ethdilithium` | `https://github.com/ZKNoxHQ/ETHDILITHIUM` | `f9f4fe1d84e68304b425e054c273c276fe44ba11` |
| `contracts/lib/zknox-ethfalcon` | `https://github.com/ZKNoxHQ/ETHFALCON` | `5d60fa17f98fc1ca5f1791d9145c5d81a18b6152` |

## Method

1. Downloaded the GitHub archive tarball for each pinned commit
   (`https://github.com/<owner>/<repo>/archive/<commit>.tar.gz`).
2. Matched every vendored `.sol` file to the upstream file at the same relative
   path under `src/`.
3. Normalised line endings and a leading UTF-8 BOM, then computed SHA-256 over
   the raw bytes of both files and a unified diff of the text.
4. Classified each file as `identical`, `pragma_only_change` (exactly one
   `-pragma solidity ...` / `+pragma solidity ...` pair, no other change), or
   `other_difference`.

## Result

| Vendored directory | `.sol` files | Identical | Pragma-only change | Other difference |
|---|---:|---:|---:|---:|
| `veripq` | 22 | 0 | 22 (`^0.8.30` → `^0.8.24`) | 0 |
| `zknox-ethdilithium` | 8 | 2 (`ZKNOX_SampleInBall.sol`, `ZKNOX_keccak_prng.sol`) | 6 (`^0.8.25` → `^0.8.24`) | 0 |
| `zknox-ethfalcon` | 8 | 0 | 8 (`^0.8.25` → `^0.8.24`) | 0 |

- The only text difference between the vendored sources and the pinned
  upstream sources is the Solidity pragma version lowered to `^0.8.24` for the
  repository's pinned compiler; no other line differs (consistent with the
  `contracts/lib/veripq/README.md` compiler note).
- `contracts/lib/veripq/LICENSE` is byte-identical to the upstream `LICENSE`.
- `contracts/lib/veripq/src/mldsa/MLDSA65Core.sol` line 13 contains the comment
  "ML-DSA-64 (FIPS 204)". That comment is present verbatim in the upstream
  source at the pinned commit and was retained unchanged (review finding
  F-C1 is therefore an upstream comment typo, not a local edit).
- The local `README.md` files in the three vendored directories are local
  provenance notes and are not upstream files.

## Reproduction

```bash
mkdir -p /tmp/updiff && cd /tmp/updiff
curl -sSL -o veripq.tar.gz https://github.com/itzmeanjan/veripq/archive/453ffd627435f5bf5a47d77319d6fc6b39a44897.tar.gz
curl -sSL -o ethdilithium.tar.gz https://github.com/ZKNoxHQ/ETHDILITHIUM/archive/f9f4fe1d84e68304b425e054c273c276fe44ba11.tar.gz
curl -sSL -o ethfalcon.tar.gz https://github.com/ZKNoxHQ/ETHFALCON/archive/5d60fa17f98fc1ca5f1791d9145c5d81a18b6152.tar.gz
# then compare each contracts/lib/<dir>/src/**.sol with the corresponding
# upstream src/**.sol at the pinned commit (sha256 + unified diff).
```

## Scope note

This is a source-diff provenance record, not a cryptographic audit or a proof
of correctness. It confirms that the vendored code was not modified beyond the
pragma line at the pinned commits; whether that upstream code is correct is
outside this check.
