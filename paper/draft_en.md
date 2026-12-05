# Quantum-Resistant Signatures in x402 Micropayments: Signature, Gas, and Latency Bottlenecks

**Author:** Jongjae Lee  
**Affiliation:** Yonsei University, AI FinTech doctoral program  
**Status:** M4 draft; all numerical claims in this draft are copied from `paper/artifacts/` or are explicitly labelled as model assumptions.

## Abstract

This paper measures the migration cost of x402 payment authorization from
ECDSA-secp256k1 to post-quantum signature formats in a zero-cost local
testbed. The study covers five schemes: ECDSA-secp256k1, ML-DSA-44,
ML-DSA-65, Falcon-512, and an ECDSA+ML-DSA-65 hybrid. It measures serialized
signatures and keys, x402 HTTP transport, local EVM gas, off-chain commitment
architectures, fee-to-value ratios, break-even batch sizes, and latency
distributions.

The measured `X-PAYMENT` header is 577 bytes for ECDSA-secp256k1, 7,033 bytes
for ML-DSA-44, 9,745 bytes for ML-DSA-65, 3,157 bytes for Falcon-512, and
9,917 bytes for the hybrid. Under the local 8,192-byte header limit, ML-DSA-65
and the hybrid exceed the limit. In the HTTP experiment, ML-DSA-65 header
requests had 0 successful requests out of 1,000 and a header-exceedance rate of
1.000000, while the body path had 1,000 successful requests out of 1,000.

The local EVM V0 settlement row records 26,993 gas for the isolated ECDSA
verification call and 107,194 gas for settlement. V1 rows are **not PQC
verification measurements**: they are explicitly labelled `proxy_workload`.
Therefore, the experiment cannot establish the actual gas cost of ML-DSA or
Falcon verification. V2 leaf commitment records 46,097 settlement gas, and
V3 ML-DSA-65 at `N=100` records 81,983 batch gas, or 819.83 effective gas per
payment in the economics model. At the supplied model parameters
(`p_gas=0.01` gwei and `P_ETH=$3,000`), the best available measured path reaches
the 1% fee-to-value target for a `$0.01` payment at `N=50` for all four PQC
schemes, using V3.

The results support a practical conclusion but not an unconditional security
or gas claim: PQC authorization creates a transport bottleneck before the
on-chain design can be evaluated as a real PQC verifier, while off-chain PQC
verification plus commitment reduces the measured on-chain burden. Falcon and
ML-DSA latency must not be compared across the reported native and Python
backends. V4 precompile results are counterfactual assumptions, not
measurements.

**Keywords:** x402, post-quantum cryptography, ML-DSA, Falcon, ECDSA,
micropayments, EVM gas, Merkle commitment, fee-to-value ratio

## 1. Introduction

x402-style machine-to-machine payment makes an HTTP resource available after a
client answers a `402 Payment Required` response with payment authorization.
The research problem in this paper is narrow: what breaks first when the
authorization signature changes from a compact ECDSA representation to a
post-quantum representation?

The study follows the four bottlenecks fixed in `PLAN.md`:

1. **Transport:** serialized signature and public-key material in an
   `X-PAYMENT` header or request body;
2. **Latency:** key generation, signing, verification, and HTTP round trip;
3. **Gas:** the ECDSA baseline, a labelled V1 workload boundary, leaf
   commitment, and Merkle inclusion;
4. **Economics:** on-chain cost, settlement-value ratio (SVR), and the
   payment or batch size needed to reach a fee threshold.

The central result is deliberately qualified. This repository does not contain
a verified Solidity ML-DSA or Falcon verifier. Writing one would violate the
project rule against implementing new cryptography. Accordingly, V1 is a
calibrated Solidity **proxy workload** that exposes the bytes and a hash-loop
workload; it is not an ML-DSA/Falcon verification result. V2 and V3 measure
commitment and inclusion boundaries, not the cryptographic verification that
precedes them off-chain.

The contributions of this draft are:

- a reproducible comparison of measured wire footprints for five schemes;
- a local HTTP 402 header/body experiment with Wilson intervals for success and
  header exceedance;
- local Anvil gas measurements for V0, V1's explicitly labelled proxy
  boundary, V2, and V3;
- an economics model that preserves measured rows and marks unmeasured
  batching as `extrapolated`;
- a claim audit that separates measured results, backend-confounded latency,
  proxy-workload results, and V4 assumptions.

## 2. Research questions and architecture

The questions are:

- **RQ1:** Which signature formats exceed the measured HTTP header limit?
- **RQ2:** What latency distributions are observed within each backend?
- **RQ3:** What local EVM gas is observed at each architecture boundary?
- **RQ4:** At which payment and batch sizes does the modeled fee-to-value ratio
  reach the target?
- **RQ5:** What trust and engineering trade-off follows from direct verification
  versus off-chain verification and on-chain commitment?

The measured arms are:

| Arm | Authorization | On-chain boundary | Interpretation |
|---|---|---|---|
| V0 | ECDSA-secp256k1 | `ecrecover` plus local settlement | Baseline |
| V1 | Four PQC/hybrid formats | Hash-loop proxy workload | Gas boundary only; not PQC verification |
| V2 | Four PQC/hybrid formats | One leaf commitment | Off-chain verification plus leaf commitment |
| V3 | Four PQC/hybrid formats | Batch root plus inclusion proof | Off-chain verification plus Merkle batch |
| V4 | Counterfactual | Assumed precompile cost | Assumption only |

The architecture makes an important trust trade-off. V1 would make the
on-chain verifier self-contained if a verified cryptographic implementation
were available, but this repository does not claim that implementation. V2
and V3 move PQC verification off-chain and commit a digest or Merkle root
on-chain; this lowers the measured on-chain boundary but introduces reliance
on the facilitator or an equivalent dispute mechanism. V4 asks only what
would follow from assumed precompile costs.

## 3. Cost model

The model uses the following definitions:

```text
cost_onchain = effective_gas × p_gas × 10^-9 × P_ETH
SVR          = cost_onchain / payment_value
V*           = cost_onchain / phi
```

The M3 run uses `p_gas=0.01` gwei, `P_ETH=$3,000`, and the principal target
`phi=0.01`. The economics artifact also contains low and high gas-price
scenarios at `0.001` and `0.1` gwei, respectively, with the same ETH/USD
parameter. Sensitivity rows use `phi=0.001`, `phi=0.01`, and `phi=0.05`.

V0 at `N=1` is measured. V0 rows at `N=10`, `N=50`, and `N=100` are
amortization models and are marked `extrapolated=true`; they are not measured
batched ECDSA transactions. V1 and V2 use their measured `N=1` rows. V3 uses
the measured batch rows at `N=10`, `N=50`, and `N=100`.

## 4. Experimental method

### 4.1 Implementations and artifacts

The numerical evidence is restricted to committed artifacts:

| Evidence | Artifact | Generating path |
|---|---|---|
| Size and wire accounting | `paper/artifacts/size_table.csv` | `benchmarks/size_table.py` |
| Keygen/sign/verify timing | `paper/artifacts/microbench.csv` | `benchmarks/pqc_bench.py` |
| HTTP 402 transport | `paper/artifacts/http402.csv` | `simulator/m2_runner.py` |
| V0–V3 gas | `paper/artifacts/gas_table.csv` | `simulator/m2_runner.py` |
| Economics | `paper/artifacts/economics.csv` | `simulator/runner.py` |
| Break-even | `paper/artifacts/break_even.csv` | `simulator/runner.py` |
| Latency summary | `paper/artifacts/latency.csv` | `simulator/runner.py` |
| Hypothesis audit | `paper/artifacts/hypotheses.json` | `simulator/runner.py` |
| V4 sensitivity | `paper/artifacts/v4_assumptions.json` | `simulator/runner.py` |

The M1 and M2 latency artifacts contain 1,000 observations per reported
combination. The M1 benchmark uses the required warm-up protocol before
retaining samples. Timing is reported as mean, standard deviation, p50, and
p95 in the CSV artifacts. HTTP success and header-exceedance intervals are
Wilson intervals, not normal-approximation intervals.

### 4.2 Size and wire accounting

The size experiment used a fixed-shape x402 JSON envelope and recorded the
base64-encoded header line and hypothetical bytes-based calldata. The measured
rows are:

| Scheme | Backend | Signature B | Public key B | Header B | Calldata B | Header exceeds 8,192 B |
|---|---:|---:|---:|---:|---:|---:|
| ECDSA-secp256k1 | python | 65 | 33 | 577 | 292 | false |
| ML-DSA-44 | python | 2,420 | 1,312 | 7,033 | 4,068 | false |
| ML-DSA-65 | python | 3,309 | 1,952 | 9,745 | 5,604 | true |
| Falcon-512 | native | 655 | 897 | 3,157 | 1,924 | false |
| Hybrid | python | 3,374 | 1,985 | 9,917 | 5,732 | true |

**Source:** `paper/artifacts/size_table.csv`; no value in this table is a
hand-filled specification value. Falcon's measured signature distribution is
also recorded as mean `655.036` B, p50 `655` B, p95 `659` B, and maximum
`663` B.

### 4.3 HTTP 402 experiment

Each HTTP combination used 1,000 requests. The table below reports the
transport-level p50 and p95; the full artifact additionally records means,
standard deviations, Wilson intervals, byte counts, and fallback counts.

| Scheme | Transport | Backend | Success count / N | HER count / N | p50 µs | p95 µs |
|---|---|---|---:|---:|---:|---:|
| ECDSA-secp256k1 | body | python | 1,000 / 1,000 | 0 / 1,000 | 7,430.950000 | 31,714.025000 |
| ECDSA-secp256k1 | header | python | 1,000 / 1,000 | 0 / 1,000 | 7,811.700000 | 31,854.360000 |
| ECDSA-secp256k1 | header-fallback | python | 1,000 / 1,000 | 0 / 1,000 | 7,681.550000 | 32,037.845000 |
| ML-DSA-44 | body | python | 1,000 / 1,000 | 0 / 1,000 | 8,358.950000 | 32,251.725000 |
| ML-DSA-44 | header | python | 1,000 / 1,000 | 0 / 1,000 | 9,204.850000 | 30,290.140000 |
| ML-DSA-44 | header-fallback | python | 1,000 / 1,000 | 0 / 1,000 | 8,352.700000 | 30,578.830000 |
| ML-DSA-65 | body | python | 1,000 / 1,000 | 0 / 1,000 | 12,330.600000 | 33,901.610000 |
| ML-DSA-65 | header | python | 0 / 1,000 | 1,000 / 1,000 | 1,785.950000 | 3,692.070000 |
| ML-DSA-65 | header-fallback | python | 1,000 / 1,000 | 1,000 / 1,000 | 13,277.850000 | 35,912.090000 |
| Falcon-512 | body | native | 1,000 / 1,000 | 0 / 1,000 | 1,915.350000 | 4,380.940000 |
| Falcon-512 | header | native | 1,000 / 1,000 | 0 / 1,000 | 1,800.300000 | 14,186.185000 |
| Falcon-512 | header-fallback | native | 1,000 / 1,000 | 0 / 1,000 | 1,925.050000 | 8,195.580000 |
| Hybrid | body | python | 1,000 / 1,000 | 0 / 1,000 | 18,306.800000 | 42,843.650000 |
| Hybrid | header | python | 0 / 1,000 | 1,000 / 1,000 | 1,829.350000 | 4,812.300000 |
| Hybrid | header-fallback | python | 1,000 / 1,000 | 1,000 / 1,000 | 21,152.650000 | 45,625.965000 |

For successful ML-DSA-65 body requests, the measured header and body sizes were
9,537 and 7,141 bytes. For the hybrid they were 9,701 and 7,266 bytes. These
values explain the observed header failures. For ML-DSA-65, the Wilson
95% interval for body success was `[0.996173, 1.000000]`; the interval for
header exceedance was `[0.996173, 1.000000]`. The corresponding hybrid
intervals are the same because the counts are the same.

### 4.4 Latency

The M1 microbenchmark results are reproduced below. Each row has 1,000
observations; values are copied without rounding from
`paper/artifacts/microbench.csv`.

| Scheme | Backend | Operation | Mean µs | SD µs | p50 µs | p95 µs |
|---|---|---|---:|---:|---:|---:|
| ECDSA-secp256k1 | python | keygen | 1,561.213500 | 268.683291 | 1,469.200000 | 2,164.250000 |
| ECDSA-secp256k1 | python | sign | 3,601.169200 | 817.985173 | 3,279.950000 | 5,151.075000 |
| ECDSA-secp256k1 | python | verify | 5,531.171300 | 1,191.476877 | 4,993.200000 | 8,058.935000 |
| ML-DSA-44 | python | keygen | 4,843.439700 | 1,209.232484 | 4,293.450000 | 7,450.435000 |
| ML-DSA-44 | python | sign | 27,686.721100 | 18,319.752580 | 22,137.750000 | 65,235.485000 |
| ML-DSA-44 | python | verify | 5,488.228400 | 1,324.681494 | 4,842.750000 | 8,251.355000 |
| ML-DSA-65 | python | keygen | 7,889.945700 | 1,609.713295 | 7,158.550000 | 11,135.670000 |
| ML-DSA-65 | python | sign | 47,900.548600 | 35,444.448106 | 35,989.500000 | 117,966.520000 |
| ML-DSA-65 | python | verify | 8,577.920800 | 1,667.883639 | 7,838.500000 | 11,842.150000 |
| Falcon-512 | native | keygen | 14,977.506400 | 5,465.167255 | 13,730.900000 | 24,846.885000 |
| Falcon-512 | native | sign | 4,453.150700 | 1,105.746218 | 3,968.600000 | 6,874.210000 |
| Falcon-512 | native | verify | 40.676900 | 19.984755 | 36.200000 | 66.025000 |
| Hybrid | python | keygen | 10,353.924900 | 2,323.045019 | 9,565.450000 | 14,847.850000 |
| Hybrid | python | sign | 54,259.636300 | 36,058.798403 | 43,498.400000 | 126,528.350000 |
| Hybrid | python | verify | 15,552.797800 | 2,890.228675 | 14,976.200000 | 21,331.970000 |

The Falcon rows use the native backend while the ML-DSA rows use the Python
backend. In accordance with the experiment protocol, this draft does **not**
interpret the much smaller Falcon latency as an algorithm-only effect. The
latency table reports implementation/backend observations, not a
cross-backend ranking.

## 5. Results

### 5.1 Transport fails before cryptographic migration is complete

The size table establishes a direct infrastructure boundary. ML-DSA-65 and
the hybrid exceed the measured 8,192-byte header limit, while ML-DSA-44 and
Falcon-512 do not. The HTTP experiment reproduces that boundary: ML-DSA-65
and the hybrid fail on the header path in all 1,000 attempts, but complete
successfully through the body path in all 1,000 attempts. The header-fallback
path also completes all 1,000 attempts for both schemes, but it incurs the
additional failed-header round trip represented by its separate latency row.

This result supports a transport design in which the client first attempts the
header only when the measured envelope fits the deployment limit, or uses a
body/negotiated transport for larger authorization objects. It does not imply
that every production proxy has the same limit; the 8,192-byte value is the
configured local experiment boundary.

### 5.2 Latency is backend-specific

Within the Python backend, ML-DSA-65 has a signing mean of `47,900.548600` µs
and p95 of `117,966.520000` µs, while the hybrid has a signing mean of
`54,259.636300` µs and p95 of `126,528.350000` µs. The Python ML-DSA-65 HTTP
body path has p50 `12,330.600000` µs and p95 `33,901.610000` µs. The hybrid
body path has p50 `18,306.800000` µs and p95 `42,843.650000` µs.

Falcon's native rows are retained as measurements, but they are not compared
as if they were Python ML-DSA rows. The hypothesis artifact therefore records
H4 as `supported_bytes_insufficient_latency`: the byte part is observed, but
the latency comparison is not identified because the backends differ.

### 5.3 Gas boundary: V0, proxy V1, V2, and V3

The following table reports p50 gas and the p05–p95 interval from
`gas_table.csv`. For V1, both columns refer to the transaction recorded by the
proxy-workload experiment; they must not be read as actual PQC verification and
token-settlement gas.

| Variant | Scheme | N | `G_verify` p50 [p05,p95] | `G_settle` p50 [p05,p95] | Calldata B | Mode |
|---|---|---:|---:|---:|---:|---|
| V0 | ECDSA-secp256k1 | 1 | 26,993 [26,982,26,993] | 107,194 [107,172,137,974] | 356 | ecrecover |
| V1 | ML-DSA-44 | 1 | 69,954 [69,943,69,954] | 69,954 [69,943,69,954] | 4,164 | proxy_workload |
| V1 | ML-DSA-65 | 1 | 89,830 [89,819,89,830] | 89,830 [89,819,89,830] | 5,700 | proxy_workload |
| V1 | Falcon-512 | 1 | 49,757 [49,746,49,757] | 49,757 [49,746,49,757] | 2,020 | proxy_workload |
| V1 | Hybrid | 1 | 92,589 [92,578,92,589] | 92,589 [92,578,92,589] | 5,828 | proxy_workload |
| V2 | ML-DSA-44 | 1 | 0 [0,0] | 46,097 [46,086,46,097] | 68 | offchain_pqc_leaf |
| V2 | ML-DSA-65 | 1 | 0 [0,0] | 46,097 [46,097,46,097] | 68 | offchain_pqc_leaf |
| V2 | Falcon-512 | 1 | 0 [0,0] | 46,097 [46,097,46,097] | 68 | offchain_pqc_leaf |
| V2 | Hybrid | 1 | 0 [0,0] | 46,097 [46,075,46,097] | 68 | offchain_pqc_leaf |
| V3 | ML-DSA-44 | 10 | 31,140 [31,113,31,140] | 47,045 [47,045,47,045] | 132 | Merkle inclusion |
| V3 | ML-DSA-44 | 50 | 33,700 [33,673,33,700] | 47,057 [47,057,47,057] | 132 | Merkle inclusion |
| V3 | ML-DSA-44 | 100 | 34,980 [34,926,34,980] | 47,045 [47,045,47,045] | 132 | Merkle inclusion |
| V3 | ML-DSA-65 | 10 | 31,080 [31,080,31,107] | 47,045 [47,045,47,045] | 132 | Merkle inclusion |
| V3 | ML-DSA-65 | 50 | 33,700 [33,592,33,700] | 47,057 [47,057,47,057] | 132 | Merkle inclusion |
| V3 | ML-DSA-65 | 100 | 34,950 [34,923,34,950] | 47,033 [47,033,47,044] | 132 | Merkle inclusion |
| V3 | Falcon-512 | 10 | 31,110 [31,083,31,137] | 47,045 [47,045,47,045] | 132 | Merkle inclusion |
| V3 | Falcon-512 | 50 | 33,700 [33,700,33,700] | 47,057 [47,057,47,057] | 132 | Merkle inclusion |
| V3 | Falcon-512 | 100 | 34,950 [34,923,34,950] | 47,045 [47,045,47,045] | 132 | Merkle inclusion |
| V3 | Hybrid | 10 | 31,110 [31,110,31,137] | 47,033 [47,033,47,044] | 132 | Merkle inclusion |
| V3 | Hybrid | 50 | 33,670 [33,643,33,670] | 47,057 [47,057,47,057] | 132 | Merkle inclusion |
| V3 | Hybrid | 100 | 34,950 [34,923,34,950] | 47,045 [47,034,47,045] | 132 | Merkle inclusion |

**Source:** `paper/artifacts/gas_table.csv`; values are p50 with the artifact's
p05/p95 columns shown in brackets. V1 is a proxy boundary and not an actual
PQC verification result.

The measured V2 row removes the large signature and public-key payload from
the on-chain leaf commitment: its calldata is 68 bytes and its measured
settlement row is 46,097 gas. V3 adds the inclusion boundary and shows how
batch gas changes with proof length and batch size. The experiment therefore
supports an architectural comparison between direct on-chain workload and
commitment boundaries, but not a claim that the proxy gas is the gas of any
standardized PQC verifier.

### 5.4 Economics and break-even

The principal economics scenario is the base row at `p_gas=0.01` gwei and
`P_ETH=$3,000`. For a `$0.10` payment, the measured and modeled rows are:

| Variant | Scheme | N | Cost USD | SVR | SVR % | `V*` at phi=0.01 USD | Extrapolated |
|---|---|---:|---:|---:|---:|---:|---|
| V0 | ECDSA-secp256k1 | 1 | 0.00321582 | 0.0321582 | 3.21582 | 0.321582 | false |
| V1 | ML-DSA-65 | 1 | 0.0026949 | 0.026949 | 2.6949 | 0.26949 | false |
| V2 | ML-DSA-65 | 1 | 0.00138291 | 0.0138291 | 1.38291 | 0.138291 | false |
| V3 | ML-DSA-65 | 10 | 0.000234375 | 0.00234375 | 0.234375 | 0.0234375 | false |
| V3 | ML-DSA-65 | 50 | 4.84542e-05 | 0.000484542 | 0.0484542 | 0.00484542 | false |
| V3 | ML-DSA-65 | 100 | 2.45949e-05 | 0.000245949 | 0.0245949 | 0.00245949 | false |

**Source:** `paper/artifacts/economics.csv`, filtered to
`gas_scenario=base`, `value_usd=0.1`, and `scheme=ml-dsa-65` except for the V0
baseline. V1 cost is based on the proxy-workload row and must not be
interpreted as actual PQC gas.

The break-even artifact reports the first available measured or explicitly
modelled path whose SVR is at most `phi=0.01`:

| Scheme | `$0.01`: N / path | `$0.10`: N / path | `$1`: N / path | `$10`: N / path |
|---|---|---|---|---|
| ECDSA-secp256k1 | 50 / V0 | 10 / V0 | 1 / V0 | 1 / V0 |
| ML-DSA-44 | 50 / V3 | 10 / V3 | 1 / V2 | 1 / V2 |
| ML-DSA-65 | 50 / V3 | 10 / V3 | 1 / V2 | 1 / V2 |
| Falcon-512 | 50 / V3 | 10 / V3 | 1 / V2 | 1 / V2 |
| Hybrid | 50 / V3 | 10 / V3 | 1 / V2 | 1 / V2 |

**Source:** `paper/artifacts/break_even.csv`, filtered to
`gas_scenario=base` and `phi=0.01`. For the `$0.01` case, the selected V3
SVRs are `0.00484542` for ML-DSA-44, ML-DSA-65, and Falcon-512, and
`0.00484362` for the hybrid. The artifact also provides a model-only
V3-from-`N=100` extrapolation of `25` for `$0.01`, `3` for `$0.10`, and `1`
for `$1` and `$10`; those extrapolated values are not used to replace the
measured break-even batch rows.

The table demonstrates the trade-off rather than a universal price quote.
The same economics artifact contains low and high gas-price scenarios, and
the break-even artifact contains `phi=0.001`, `phi=0.01`, and `phi=0.05`.
Changing those parameters changes the break-even result.

### 5.5 V4 is a counterfactual sensitivity analysis

The V4 artifact is explicitly labelled `assumption_not_measurement`. At the
base model parameters and `phi=0.01`, its `$0.01` rows are:

| Assumed precompile gas | Cost USD | SVR | Break-even USD |
|---:|---:|---:|---:|
| 3,000 | 9e-05 | 0.009 | 0.009 |
| 10,000 | 0.0003 | 0.03 | 0.03 |
| 100,000 | 0.003 | 0.3 | 0.3 |
| 1,000,000 | 0.03 | 3 | 3 |

These values answer a sensitivity question only: what would the economics
look like if a precompile had the assumed cost? No V4 transaction was
measured, and none of these rows is evidence that an EVM precompile exists.

## 6. Hypothesis audit

The hypothesis decisions are copied from
`paper/artifacts/hypotheses.json`:

| ID | Artifact verdict | Evidence | Interpretation |
|---|---|---|---|
| H1 | supported | ML-DSA-65 header `9,745` B versus limit `8,192` B | The measured header exceeds the configured limit. |
| H2 | insufficient | V1/V0 verification ratio `3.3278998258807837`; V1 mode `proxy_workload` | The proxy cannot confirm or reject actual PQC gas. |
| H3 | supported | V3 N=100 to V1 ratio `0.009126461093175999`; ML-DSA-65 V3 N=100 SVR at `$0.10` is `0.000245949` | The measured commitment path meets the stored criterion under the supplied model. |
| H4 | supported_bytes_insufficient_latency | Falcon signature `655` B versus ML-DSA-65 `3,309` B; same latency backend false | Byte evidence supports the size part; latency is not identified across backends. |
| H5 | supported | ML-DSA-65 header exceedance `1,000`; body successes `1,000` | Header failure and body recovery are both observed. |

The H2 status is intentionally not upgraded to “supported” merely because the
proxy produces a larger number than V0. The proxy is a workload boundary, not
a cryptographic verifier. Similarly, H4 is not presented as a Falcon latency
win because its latency backend is `native` while ML-DSA-65 is `python`.

## 7. Discussion

### 7.1 What breaks first?

The first unambiguous failure is transport. ML-DSA-65 and the hybrid exceed the
measured header limit, and the corresponding header requests fail in all
observed attempts. A body or fallback path restores successful requests in the
local experiment. This finding is independent of the unresolved question of
how an EVM would implement PQC verification.

The second conclusion is architectural. EIP-3009-style settlement is bounded
by an ECDSA recovery interface, while PQC signatures require a different
authorization boundary. The measured V2/V3 paths show the cost of committing
to a leaf or root after off-chain verification. They also make the trust
assumption visible: the facilitator, or a future dispute mechanism, becomes
part of the design.

### 7.2 Direct verification versus commitment

V1 is the self-contained design boundary but is not cryptographically
implemented in this repository. V2 and V3 are honest measurements of the
on-chain commitment and inclusion operations. Under the base economics
scenario, V2 has a measured settlement row of 46,097 gas, while ML-DSA-65 V3
at `N=100` has a measured batch basis of 81,983 gas and an economics effective
gas of 819.83 per payment. The latter is why the fee-to-value model reaches
the 1% target at a smaller payment or batch combination than V2.

This is not a claim that commitment is free. It exchanges cryptographic
verification cost for facilitator trust, operational integrity, and the need
for an inclusion or dispute story. The appropriate choice depends on whether
the application values self-contained verification or low on-chain cost.

### 7.3 Practical migration sequence

The measured evidence suggests a staged migration:

1. keep ECDSA as the baseline for existing EIP-3009 paths;
2. negotiate or select a body-capable transport for signatures whose measured
   headers exceed the deployment limit;
3. use a verified off-chain PQC implementation and commit only an auditable
   leaf or root on-chain;
4. treat a precompile as a future sensitivity case, not as an available
   implementation;
5. repeat the gas experiment when a verified on-chain PQC implementation
   becomes available.

The sequence is an engineering interpretation of the measured boundaries. It
does not claim that the local facilitator is production-ready.

## 8. Limitations and threats to validity

1. **V1 cryptographic validity:** V1 is `proxy_workload`; it is not ML-DSA,
   Falcon, or hybrid verification. H2 is therefore `insufficient`.
2. **Backend confounding:** Falcon uses `native`, while ML-DSA and the hybrid
   use `python`. Latency across those backend labels is not an algorithm-only
   comparison.
3. **Batch extrapolation:** V0 N>1 economics rows are explicitly
   `extrapolated`. The measured ECDSA settlement row is N=1.
4. **V4 counterfactual:** all precompile rows are assumptions and are labelled
   `assumption_not_measurement`.
5. **Local chain:** the gas experiment uses the local Anvil boundary and does
   not measure public-chain inclusion or network confirmation latency.
6. **Synthetic data:** the testbed uses synthetic payment requests and local
   contracts, not customer data, real accounts, real funds, or a production
   facilitator.
7. **Infrastructure limit:** the 8,192-byte header boundary is the configured
   experiment limit. Other proxies may use other limits.
8. **External validity:** L2 data fees, production HSMs, network variability,
   and facilitator availability are outside the measured artifact set.

## 9. Reproducibility and artifact map

The tables and figures in this draft are not hand-filled inputs. They are
copied from the following committed artifacts:

- `paper/artifacts/size_table.csv`
- `paper/artifacts/microbench.csv`
- `paper/artifacts/http402.csv`
- `paper/artifacts/gas_table.csv`
- `paper/artifacts/economics.csv`
- `paper/artifacts/break_even.csv`
- `paper/artifacts/latency.csv`
- `paper/artifacts/hypotheses.json`
- `paper/artifacts/v4_assumptions.json`
- `paper/artifacts/fig_fee_to_value.svg`
- `paper/artifacts/fig_latency.svg`

The figure sources are generated by `simulator/runner.py`. The gas and HTTP
source tables are generated by `simulator/m2_runner.py`; the size and
microbenchmark tables are generated by `benchmarks/size_table.py` and
`benchmarks/pqc_bench.py`. Values in the manuscript are rounded only where the
source table already supplies a displayed decimal representation; the
artifact remains authoritative.

## 10. Conclusion

Replacing ECDSA authorization with PQC authorization changes the x402 problem
at multiple boundaries. In the measured testbed, ML-DSA-65 and the hybrid
cross the configured header boundary, while body transport recovers
successful requests. V2 and V3 provide measured commitment boundaries that
reduce the on-chain payload and amortize the commitment cost across a batch.

The strongest gas conclusion is intentionally limited: the repository
measures ECDSA, commitment, inclusion, and an explicitly labelled V1 proxy
workload. It does not measure a real Solidity ML-DSA or Falcon verifier.
Within those boundaries, the base economics artifact reaches the 1% target for
a `$0.01` payment at `N=50` through V3 for all four PQC schemes. V4 suggests
how a future precompile could be evaluated, but its values remain assumptions.

The resulting design choice is a trust-versus-gas trade-off. Direct PQC
verification would reduce facilitator trust if implemented and verified, but
its actual EVM cost remains an open measurement in this repository. Off-chain
verification plus commitment is measurable today in the local testbed, but it
must be paired with facilitator governance, auditability, and a dispute
mechanism.

## Appendix A. Claims that remain unresolved

- Actual ML-DSA, Falcon, and hybrid Solidity verification gas:
  `TODO(measure)`; V1 is only `proxy_workload`.
- Cross-backend latency comparison:
  `TODO(measure)` with matched implementations; current H4 explicitly records
  the backend mismatch.
- Public-chain or L2 fee behavior:
  `TODO(measure)`; current economics are local-EVM gas converted with the
  supplied model parameters.
- External references and standards bibliography:
  `TO-VERIFY` according to `PLAN.md` Appendix A. No DOI, arXiv identifier,
  author list, or publication year is invented in this draft.
