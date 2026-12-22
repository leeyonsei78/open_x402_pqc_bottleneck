# Post-Quantum Signatures in the x402 HTTP Payment Protocol: Transport-Layer Limits, Latency, and On-Chain Verification Cost

**Author:** Jongjae Lee  
**Affiliation:** Independent Researcher, Naebalsan-dong, Gangseo-gu, Seoul 07645, Republic of Korea  
**Corresponding author:** Jongjae Lee  
**Email:** privat@naver.com  
**ORCID:** https://orcid.org/0009-0001-2693-1482  

## Abstract

This paper quantifies the transport-layer and settlement-layer performance
boundaries of the x402 HTTP payment protocol when ECDSA-secp256k1 authorization
is replaced by post-quantum signatures in a reproducible testbed.
Five schemes are evaluated: ECDSA-secp256k1, ML-DSA-44, ML-DSA-65,
Falcon-512, and an ECDSA+ML-DSA-65 hybrid. The measurements cover serialized
wire objects, HTTP 402 header and body transport, EVM gas, commitment
architectures, fee-to-value ratios, break-even batches, and latency
distributions.

The measured v1 `X-PAYMENT` header occupies 577 B for ECDSA-secp256k1, 7,033 B for
ML-DSA-44, 9,745 B for ML-DSA-65, 3,157 B for Falcon-512, and 9,917 B for the
hybrid. At the configured 8,192-B boundary, ML-DSA-65 header requests achieved
0/1,000 successes while the body path achieved 1,000/1,000; Nginx 1.27
rejected oversized header lines with HTTP 400 under the tested buffers. The
local EVM baseline records 26,993 gas for ECDSA verification and 107,194 gas
for settlement. Direct known-answer-test calls in three vendored,
experimental, unaudited Solidity ports consume 8,330,558 gas for ML-DSA-44,
31,050,059 gas for ML-DSA-65, and 3,896,364 gas for Falcon-512. These inlined
in-memory figures are lower bounds that exclude transaction, calldata, and
call overhead, and three valid ML-DSA-65 vectors span 28,537,768–31,050,059 gas.
The measured V2 leaf commitment costs 46,097 gas, and V3 ML-DSA-65 at `N=100`
costs 81,983 batch gas (819.83 gas per payment). At `p_gas=0.01` gwei and
`P_ETH=$3,000`, V3 reaches the 1% fee-to-value target at `$0.01` and `N=50`
for all four PQC schemes. Transport fails first, and body transport with off-chain
verification and commitment is the lower-gas path. Direct gas values are not
standardized claims, and V4 precompile values are assumptions.

**Keywords:** x402, post-quantum cryptography, HTTP 402, HTTP transport,
ML-DSA, EVM gas, fee-to-value ratio

## 1. Introduction

The x402 protocol turns the HTTP `402 Payment Required` response into a
machine-to-machine payment exchange: a client receives a 402 challenge,
repeats the request with payment authorization, and the resource is released
once the authorization is verified ([1, 2]). The
protocol is an emerging application-layer standard that couples two
performance boundaries: the HTTP message transport that carries the
authorization and the distributed-ledger settlement that verifies it. Because
the payment proof travels inside an HTTP request, the protocol shares the
network path with ordinary web traffic, and any intermediary sees the message
that carries the authorization. This paper measures those boundaries in a
reproducible local testbed and asks a narrow question: what breaks first when
the x402 payment authorization signature changes from a compact ECDSA
representation to a post-quantum representation?

Post-quantum migration cost has so far been quantified at other layers of
the network stack. Rubio García et al. [3] integrate quantum key
distribution and post-quantum cryptography inside TLS and report that a
PQC-only handshake improves TLS handshake performance by approximately 9 %
relative to classical methods, while a hybrid PQC-QKD handshake costs
approximately 117 % more during key establishment; their unit of analysis is
the transport-layer handshake, not an HTTP payment envelope and its ledger
settlement. Chamola et al. [4] survey post-quantum threats to
existing cryptography and post-quantum cryptographic approaches for
5G-and-beyond networks, providing the threat context rather than a
protocol-level measurement. Montenegro et al. [5] evaluate
post-quantum TLS handshake throughput and transmitted bytes in a container
testbed; their unit of analysis is the web-transport handshake, not an HTTP
payment envelope and its ledger settlement. Rios and Montenegro
[6] analyze post-quantum bottlenecks across cryptographic, TLS,
and VPN layers; unlike that layered web-stack analysis, this paper follows a
single payment protocol from its HTTP request field to its on-chain
verification and fee boundary. Cruz-Piris et al. [7] measure
post-quantum execution time and power consumption on Industrial IoT hardware,
whereas the boundaries studied here are HTTP header limits and EVM gas rather
than device cost. Melo et al. [8] model Ethereum layer-2 rollup
performance stochastically, but their model does not vary the authorization
signature; this paper measures what changes in transport and settlement gas
when ECDSA is replaced. Asim et al. [9] propose a
quantum-resistant vehicular-network blockchain, which is an architecture
simulated for vehicles rather than a measurement of payment-protocol
verification.

Protocol-level performance studies in this journal provide a second context.
Perna et al. [10] measure HTTP/3 adoption and performance,
and Kempf et al. [11] extend QUIC performance evaluation to high-rate
links; both studies vary the transport protocol or link conditions, whereas
this paper holds a local HTTP exchange fixed and varies the size of the
authorization object that x402 carries. On the settlement side, Mercan et al.
[12] improve transaction success rates in cryptocurrency payment
channel networks, and Aumayr et al. [13] optimize virtual payment
channel establishment against on-path adversaries; payment channels move
settlement off-chain, whereas this paper measures how an HTTP-carried
post-quantum authorization reaches the base-layer verification boundary.

The transport naming requires an explicit scope boundary. The experiment
implements the x402 v1 convention, in which the payment proof is carried in
`X-PAYMENT` and the response in `X-PAYMENT-RESPONSE`. The current x402 v2 HTTP
transport renames these fields to `PAYMENT-SIGNATURE`, `PAYMENT-REQUIRED`, and
`PAYMENT-RESPONSE` [2]. The byte and failure results below therefore describe
the v1-shaped envelope used by the committed runner and are not presented as
v2 measurements.

The study follows four bottlenecks:

1. **Transport:** serialized signature and public-key material in an
   x402 v1 `X-PAYMENT` header or request body. The HTTP status and header
   semantics follow [1], while the 8,192-byte local boundary is motivated by
   the nginx default documented in [14] and is not a universal proxy limit.
2. **Latency:** key generation, signing, verification, and HTTP round trip.
3. **Gas:** the ECDSA baseline, KAT-based ML-DSA/Falcon verifier calls, the
   labelled V1 workload boundary, leaf commitment, and Merkle inclusion,
   interpreted with the calldata-cost context of [15].
4. **Economics:** on-chain cost, settlement-value ratio (SVR), and the
   payment or batch size needed to reach a fee threshold.

The central result is stated within the limits of the measurements. The
repository includes KAT-based ports of the external ZKNOX ML-DSA-44 and
Falcon-512 Solidity implementations and the independent VeriPQ ML-DSA-65
Solidity verifier, and measures their direct verifier-call gas. These are
experimental, unaudited ports rather than a production-ready or standardized
verifier. The V1 economics arm remains a calibrated Solidity **proxy workload**
that exposes the bytes and a hash-loop workload; its rows must not be
substituted for the direct KAT gas rows. V2 and V3 measure commitment and
inclusion boundaries, not the cryptographic verification that precedes them
off-chain.

The contributions of this paper are:

- **Wire footprint and HTTP transport:** a reproducible comparison of measured
  wire footprints for five schemes, and a local HTTP 402 header/body experiment
  with Wilson intervals for success and header exceedance;
- **On-chain gas:** local Anvil gas measurements for V0, direct KAT-based
  ML-DSA-44/65 and Falcon verifier calls, V1's explicitly labelled proxy
  boundary, V2, and V3;
- **Economics model:** a model that preserves measured rows, adds a separately
  labelled `V1-direct` verifier scenario, and marks unmeasured batching as
  `extrapolated`;
- **Scope audit:** an explicit audit that separates measured results,
  backend-confounded latency, proxy-workload results, and V4 assumptions.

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

### 2.1 Standards and related work

The cryptographic comparison is anchored in FIPS 204 for ML-DSA [16], FIPS
186-5 for the ECDSA baseline [17], and the Falcon specification v1.0 [18].
Falcon is not treated as a finalized FIPS 206 algorithm in this paper:
NIST's status page records FN-DSA/FIPS 206 as still in development [19].
FIPS 205 and FIPS 203 are used only to delimit the scope: SLH-DSA and ML-KEM
are not experimental schemes here, although they matter to hash-based
alternatives and long-term confidentiality respectively [20, 21]. The
Dilithium design paper is cited as historical background, not as a substitute
for the FIPS 204 parameter definitions [22]. NIST IR 8547 (final) supplies the
post-quantum transition-policy context [23].

At the HTTP layer, RFC 9110 supplies the status-code and field semantics
[1]. Post-quantum handshake studies show that larger
authentication objects can affect transport behavior and handshake latency
[24-26], which motivates
but does not replace this local x402 measurement. Rubio García et al.
[3] report that a PQC-only TLS handshake improves handshake
performance by approximately 9 % while a hybrid PQC-QKD handshake adds
approximately 117 % cost during key establishment; their measurement stops at
the TLS handshake, whereas the boundary measured here is the HTTP header-size
limit for a payment token. Chamola et al. [4] survey post-quantum
threats and cryptographic approaches for 5G-and-beyond networks; that survey
motivates migration but does not measure a payment transport path. Montenegro et al.
[5] benchmark post-quantum TLS handshakes and report
handshake throughput and transmitted bytes under controlled network
conditions; unlike that transport-security measurement, this paper measures
an application-layer payment envelope whose rejection threshold is an HTTP
header-size limit. Rios and Montenegro [6] decompose the
post-quantum bottleneck across primitives, TLS, and VPN layers; that analysis
stops at the web-stack boundary, whereas the present study continues from an
HTTP payment request to EVM verification gas and fee economics. Cruz-Piris et
al. [7] measure post-quantum execution time and power on
Industrial IoT devices; their device-level overhead is complementary to, but
not a substitute for, the protocol- and ledger-level boundaries measured
here. HTTP and QUIC transport-performance studies provide the protocol
context: Perna et al. [10] measure HTTP/3 adoption and performance,
and Kempf et al. [11] evaluate QUIC over high-rate links; both vary
the transport protocol or the link, whereas this study fixes the local HTTP
exchange and varies the authorization object carried by x402. The nginx 8 KiB
and Node.js 16 KiB values are deployment reference
points, not protocol limits [14, 27].

At the settlement layer, ERC-3009 and EIP-712 define the authorization
payload and typed-data signing path [28, 29]. ERC-1271 defines a contract
account's signature-validation interface [30]; it does **not** establish that
every existing token deployment accepts ERC-1271 accounts. In particular,
this paper makes no blanket claim about production USDC support. The
MockUSDC testbed and the D2 discussion are therefore illustrative and must
be checked against the exact token deployment and call path. EIP-7623 and
EIP-7825 provide the calldata-floor and transaction-gas-limit context [15, 31]. EIP-4844 provides a blob-transaction context for future bulk-data
variants [32]. EIP-7976 remains a Last Call proposal and is treated only as
future sensitivity context [33].

Recent distributed-systems studies address the surrounding blockchain
performance boundaries without measuring the x402 authorization path. Melo et
al. [8] model Ethereum layer-2 rollup throughput and latency
with stochastic Petri nets; their model does not vary the authorization
signature, whereas this paper measures how replacing ECDSA with a
post-quantum signature changes the HTTP transport and settlement boundary.
Benedetti et al. [34] analyze payment-channel networks for
central bank digital currencies; unlike that channel-layer payment analysis,
this paper measures base-layer verification gas and the fee-to-value
break-even of a single payment. Mercan et al. [12] improve
transaction success rates in cryptocurrency payment channel networks, and
Aumayr et al. [13] optimize virtual payment channel establishment
against on-path adversaries; both target off-chain channel paths, whereas
this paper quantifies the HTTP transport and base-layer verification cost of
a single payment authorization. Hwerbi et al. [35] analyze the
delay of the Narwhal and Bullshark BFT consensus protocols; consensus
ordering delay is a different quantity from the signature-processing and HTTP
round-trip latency measured here. Asim et al. [9] propose a
quantum-resistant vehicular-network blockchain with ML-KEM key exchange and
PoA/PoP consensus; their architecture is evaluated by simulation of vehicular
networks, while this paper measures concrete Solidity verifier and commitment
gas for a payment protocol. Ismayilov and Özturan [36]
implement a zero-knowledge proof-based private token transfer system on
Ethereum and analyze its balance-range privacy; their target is token-transfer
privacy, not the cost of migrating payment-authorization signatures. Jithu
Vijay et al. [37] propose a quantum-secure
signature-based communication protocol for the Internet of Drones; that work
designs a new protocol, whereas this paper measures the cost of deploying
standardized post-quantum signatures in an existing HTTP payment protocol. Li
et al. [38] propose a fog-enabled Internet-of-Vehicles security
architecture with generalized post-quantum signcryption; unlike that
architecture proposal, this paper reports measured transport failures and gas
costs rather than a new scheme. Delgado-von-Eitzen et al. [39]
implement an inter-blockchain communication prototype between Ethereum-based
chains; their work addresses cross-chain interoperability, while this paper
stays within one payment flow and quantifies its transport and verification
boundaries.

The closest Ethereum PQC gas studies are Sie [40], Virani [41], and Kysil
et al. [42]. They measure different verifier implementations, data formats,
and execution boundaries; the comparison with Sie is made explicitly in
Section 5.3.1 rather than treating the present V1 proxy as a PQC verifier.
Batch-signature and optimistic/naysayer work motivates the commitment trust
trade-off in V2/V3 [43, 44]. x402 security and agent-payment studies [45-49]
address attacks, spending behavior, facilitator correctness, or authorization
policy rather than the full signature-size/gas/economics chain measured here.
The cross-chain comparison in [50] evaluates signature size, timing, and ledger
growth but does not measure x402 HTTP transport or Solidity verifier gas.
Odlyzko's classic micropayment analysis [51] provides the broader adoption
context, while Ethereum Research discussions [52, 53] motivate
account-abstraction alternatives without being protocol standards.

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
| Same-process C-native timing | `paper/artifacts/microbench_native.csv` | `benchmarks/microbench_native.py` |
| HTTP 402 transport | `paper/artifacts/http402.csv` | `simulator/m2_runner.py` |
| Live HTTP replication | `paper/artifacts/http402_live.csv` | `benchmarks/http402_live.py` |
| Nginx limit sensitivity | `paper/artifacts/http402_proxy_sensitivity.csv` | `benchmarks/http402_proxy.py` |
| V0–V3 gas | `paper/artifacts/gas_table.csv` | `simulator/m2_runner.py` |
| KAT verifier gas | `paper/artifacts/pqc_gas_real.csv` | `benchmarks/pqc_gas_real.py` |
| Verifier provenance | `paper/artifacts/pqc_verifier_provenance.json` | `benchmarks/pqc_gas_real.py` |
| Artifact provenance | `paper/artifacts/artifact_provenance.json` | `paper/scripts/build_artifact_provenance.py` |
| Related-work comparison | `paper/artifacts/related_work_matrix.csv` | `paper/scripts/related_work_matrix.py` |
| Evidence consistency audit | committed files, no regenerated measurements | `paper/scripts/audit_artifacts.py` |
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
The dependency-free `paper/scripts/audit_artifacts.py` gate checks retained
sample counts, interval bounds, HTTP status-count conservation, gas-scenario
coverage, KAT provenance, the explicit non-measurement label for V4, and the
headline numeric claims copied into this manuscript and its Korean summary.
`artifact_provenance.json` additionally records SHA-256 hashes and the clean
run manifest entry associated with each measured artifact. Because a benchmark
writes its output after reading the source commit, the artifact is normally
committed later; the index does not falsely claim that the source commit
already contained the output bytes.

The principal runs use seed `42`, 50 warm-up observations, and 1,000 retained
observations per combination. The clean provenance records Windows 11
(`10.0.26200`), Python 3.13.3, Foundry/Anvil 1.10.1, and the CPU identifier;
the exact commit, dirty flag, parameters, and artifact paths are accumulated
in `paper/artifacts/run_manifest.json`. The matched C-native control is a
separate Docker/Linux execution and is not pooled with the Windows/Python
timings.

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

### 4.3.1 Live-server replication

To check that the in-process result was not an artifact of
`http.server`, the same payment fixtures were sent to a real FastAPI/Uvicorn
server with signer verification enabled and to a Dockerized Node.js HTTP
server with an 8,192-byte parser limit. `T1` is the unauthenticated request
that returns 402; `T2` is the paid request, including the failed header
attempt and body retry for `header-fallback`. Each row contains 1,000 samples,
and the live runner also records the actual 431 count separately from the
final fallback status.

| Server | Scheme | Transport | T1 p50/p95 µs | T2 success | Header 431 | T2 p50/p95 µs |
|---|---|---|---:|---:|---:|---:|
| FastAPI/Uvicorn | ECDSA-secp256k1 | body | 463.700000 / 774.300000 | 1,000/1,000 | 0/1,000 | 6,777.550000 / 10,226.085000 |
| FastAPI/Uvicorn | ML-DSA-44 | body | 460.850000 / 825.020000 | 1,000/1,000 | 0/1,000 | 6,938.800000 / 11,008.725000 |
| FastAPI/Uvicorn | ML-DSA-65 | header | 1,020.250000 / 22,853.775000 | 0/1,000 | 1,000/1,000 | 447.900000 / 886.720000 |
| FastAPI/Uvicorn | ML-DSA-65 | header-fallback | 598.600000 / 948.880000 | 1,000/1,000 | 1,000/1,000 | 14,766.650000 / 37,169.820000 |
| FastAPI/Uvicorn | ML-DSA-65 | body | 438.950000 / 847.250000 | 1,000/1,000 | 0/1,000 | 9,868.000000 / 15,335.820000 |
| FastAPI/Uvicorn | Falcon-512 | body | 259.600000 / 374.455000 | 1,000/1,000 | 0/1,000 | 380.100000 / 547.810000 |
| FastAPI/Uvicorn | Hybrid | header-fallback | 466.550000 / 863.715000 | 1,000/1,000 | 1,000/1,000 | 19,826.450000 / 40,917.540000 |
| Node.js/http (Docker) | ML-DSA-65 | header | 1,593.750000 / 16,974.160000 | 0/1,000 | 1,000/1,000 | 1,035.200000 / 1,724.020000 |
| Node.js/http (Docker) | ML-DSA-65 | body | 654.500000 / 962.755000 | 1,000/1,000 | 0/1,000 | 798.100000 / 1,158.745000 |

**Source:** `paper/artifacts/http402_live.csv`. FastAPI rows use
`verification_mode=signer_verify`; Node rows use
`verification_mode=transport_only`, so the Node server is evidence about
HTTP parser behavior rather than PQC verification latency.

### 4.3.2 Reverse-proxy sensitivity

The live experiment was extended with a Dockerized Nginx 1.27 reverse proxy
between the client and the Node backend. The proxy was rerun at 4,096, 8,192,
and 16,384 bytes using `large_client_header_buffers 4 <limit>k`; each
scheme/transport/limit combination contains 1,000 requests. Body requests
completed 1,000/1,000 at every limit. In these Nginx runs, oversized
`X-PAYMENT` header-line requests returned HTTP 400—not HTTP 431—for ML-DSA-44,
ML-DSA-65, and the
hybrid at 4,096 bytes; at 8,192 bytes only ML-DSA-65 and the hybrid returned
HTTP 400; at 16,384 bytes all five schemes completed 1,000/1,000.
Falcon-512 and ECDSA completed on the header path at all three limits.

**Source:** `paper/artifacts/http402_proxy_sensitivity.csv`, generated by
`benchmarks/http402_proxy.py`. These are configured Nginx boundaries, not
universal proxy defaults; the artifact records exact 400/431 status counts and
header-rejection counts separately.

### 4.3.3 Reviewer-risk repetition experiments

Three additional checks were run against likely reviewer objections. First,
the Python timing benchmark was repeated at seeds 42, 7, and 123. The three
runs share 12 scheme/operation rows, each with `n=1,000`; every verification
row reports 1,000 successful verifications. The run-level mean ranges are
descriptive rather than pooled confidence intervals: the maximum/minimum
ratio across the 12 rows ranges from 1.232 to 1.771 after rounding to three
decimals.

Second, the same Docker C measurement layer was repeated for ECDSA/OpenSSL
and ML-DSA/Falcon/liboqs. The two runs share 12 rows, each with `n=1,000`,
and every verification row reports 1,000 successes. Their descriptive
maximum/minimum mean ratio ranges from 1.001 to 1.316. This is a repeatability
check within the native layer, not a comparison between native and Python
latencies.

Third, the Nginx 1.27 experiment was repeated at seeds 42, 7, and 123. Across
the 4,096/8,192/16,384-byte limits and all five schemes, the HTTP status
counts and header-rejection counts were identical across the three runs.
Thus the boundary classifications above were not observed in only one seeded
fixture. The repetitions remain same-host measurements and do not establish
cross-machine or production-proxy generalization.

**Source:** `paper/artifacts/reviewer_risk_summary.json`, generated by
`paper/scripts/reviewer_risk_analysis.py` from the three baseline CSVs and
five additional repetition CSVs listed in the artifact map below.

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
backend. In accordance with the experiment protocol, this paper does **not**
interpret the much smaller Falcon latency as an algorithm-only effect. The
latency table reports implementation/backend observations, not a
cross-backend ranking. Figure 1 plots the p50/p95 verification summaries
together with the M2 HTTP body latency, with the backend labels retained.

![Figure 1. Latency summaries for signature verification and successful HTTP body round trips.](Figure_1.png)

**Figure 1.** Latency summaries (µs; p50 and p95). Top: M1 signature-verification
latency with backend labels retained. Bottom: M2 successful HTTP body
round-trip latency. Generated by `simulator/runner.py` from
`paper/artifacts/fig_latency.svg`; the figure is descriptive and preserves the
backend mismatch discussed in Section 4.4.

### 4.4.1 Matched C-native benchmark

As a backend-control check, a single Linux C executable measured OpenSSL
secp256k1 ECDSA and liboqs 0.14.0 ML-DSA/Falcon through C APIs in the same
Docker process. These rows are copied from the separate artifact and are not
combined with the Python timings above.

| Scheme | C implementation | Operation | Mean µs | SD µs | p50 µs | p95 µs | Verify OK |
|---|---|---|---:|---:|---:|---:|---:|
| ECDSA-secp256k1 | OpenSSL 3.0 C API | keygen | 670.096761 | 637.244976 | 542.649500 | 1,379.668400 | — |
| ECDSA-secp256k1 | OpenSSL 3.0 C API | sign | 441.631010 | 211.517585 | 398.669500 | 648.759400 | — |
| ECDSA-secp256k1 | OpenSSL 3.0 C API | verify | 352.118194 | 112.721839 | 283.481500 | 546.563800 | 1,000 |
| ML-DSA-44 | liboqs 0.14.0 C API | keygen | 23.311719 | 2.507680 | 23.485000 | 25.676800 | — |
| ML-DSA-44 | liboqs 0.14.0 C API | sign | 69.050921 | 58.662112 | 53.469500 | 157.941650 | — |
| ML-DSA-44 | liboqs 0.14.0 C API | verify | 22.761897 | 5.631892 | 20.372500 | 38.570700 | 1,000 |
| ML-DSA-65 | liboqs 0.14.0 C API | keygen | 39.475961 | 15.092236 | 38.871500 | 46.945450 | — |
| ML-DSA-65 | liboqs 0.14.0 C API | sign | 143.603926 | 105.356531 | 114.263000 | 334.202700 | — |
| ML-DSA-65 | liboqs 0.14.0 C API | verify | 45.396309 | 20.820481 | 38.465500 | 70.765700 | 1,000 |
| Falcon-512 | liboqs 0.14.0 C API | keygen | 6,431.831889 | 2,504.387461 | 5,746.677000 | 10,886.518850 | — |
| Falcon-512 | liboqs 0.14.0 C API | sign | 202.314322 | 62.815238 | 175.331500 | 307.558650 | — |
| Falcon-512 | liboqs 0.14.0 C API | verify | 45.073392 | 26.131724 | 35.170500 | 66.215350 | 1,000 |

**Source:** `paper/artifacts/microbench_native.csv`; generated by
`benchmarks/microbench_native.py` from liboqs commit
`94b421ebb82405c843dba4e9aa521a56ee5a333d`. Falcon signatures are variable
length; the artifact records the observed serialized length rather than
turning it into a fixed parameter.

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

### 5.3.1 Direct KAT verifier measurements

The repository also measures three direct cryptographic verifier calls using
vendored ZKNOX implementations, the independent VeriPQ ML-DSA-65
implementation, and valid ACVP/NIST KAT vectors. The scope is the `gasleft`
delta inside the verifier call, not the complete test transaction. Because the
verifier is invoked as an inlined internal library function over in-memory
inputs, this delta excludes the transaction base cost, the calldata gas for the
public key and signature, and any external-call and memory-expansion overhead;
it is therefore a lower bound on an on-chain verification transaction rather
than a deployable transaction cost. The implementations are experimental and
unaudited; the rows are therefore evidence about these concrete Solidity
implementations, not a universal gas constant for ML-DSA or Falcon.

| Scheme | Parameter set | Gas used | Verification mode | Valid KAT |
|---|---|---:|---|---:|
| ML-DSA-44 | ML-DSA-44 | 8,330,558 | ZKNOX full KAT verifier | true (3 vectors) |
| ML-DSA-65 | ML-DSA-65 | 31,050,059 | VeriPQ ML-DSA-65 SHAKE verifier | true (3 vectors) |
| Falcon-512 | Falcon-512 | 3,896,364 | ZKNOX full NIST KAT verifier | true (3 vectors) |

**Source:** `paper/artifacts/pqc_gas_real.csv`, generated by
`benchmarks/pqc_gas_real.py`. The ZKNOX ML-DSA-44 source is pinned to
`f9f4fe1d84e68304b425e054c273c276fe44ba11`, the VeriPQ ML-DSA-65 source to
`453ffd627435f5bf5a47d77319d6fc6b39a44897`, and the ZKNOX Falcon source to
`5d60fa17f98fc1ca5f1791d9145c5d81a18b6152`. Relative to the measured V0
`ecrecover` call of 26,993 gas, the ML-DSA-44 and ML-DSA-65 rows are 308.62 and
1,150.30 times larger, respectively (rounded to two decimals). All verifier
suites also pass three mutation-based negative tests, which are single
first-byte flips of the message, signature, and public key and therefore
exercise the challenge/commitment comparison. The ML-DSA-65 suite additionally
drives all 15 ACVP-style vectors in `ml_dsa_65_verify.json` against their
`expected` flag (3 accept, 12 reject), covering the hint, z-norm, and
commitment rejection paths named in each vector's `reason`. A separate boundary
suite adds six tests with 48 boundary checks: explicit wrong-length and
`ctx > 255` rejections; a valid maximum-length `ctx = 255` signature accepted by
the 4-argument API and rejected at `ctx = 256`; acceptance and rejection through
the 3-argument (empty-context) API; the internal `verifyInternal` and
`verifyCore` entry points; trailing-byte rejection on signature, public key, and
message; non-canonical hint encodings and out-of-range `z` coefficients; and
mutations outside byte 0. The two additional valid fixtures (`ctx = 255` and
empty context) were signed by an external ML-DSA-65 reference implementation
(`cryptography` 50.0.2) and are committed in `ml_dsa_65_boundary_vectors.json`;
the curated 15-vector file is unchanged, and the boundary suite is a separate
test contract so the reported gas values are unaffected. This direct result is
separate from the V1 proxy rows; its economic effect is modelled in a labelled `V1-direct` arm
below rather than silently replacing the proxy workload.

### 5.3.1.1 ML-DSA-65 valid-vector gas robustness

To test whether the direct result was an artifact of one KAT input, the three
valid ML-DSA-65 vectors used by the KAT suite (indices 0, 4, and 6) were
measured individually. Each measurement uses the same
`gasleft_delta_inside_verify_call` boundary and the same Solidity compiler
configuration as the direct-gas table. The results are:

| Vector index | Gas used |
|---:|---:|
| 0 | 31,050,059 |
| 4 | 29,081,997 |
| 6 | 28,537,768 |
| **Mean** | **29,556,608.00** |
| **Population standard deviation** | **1,079,148.81** |
| **p50** | **29,081,997** |
| **Min / max** | **28,537,768 / 31,050,059** |

**Source:** `paper/artifacts/pqc_gas_robustness.json`, generated by
`benchmarks/pqc_gas_robustness.py`. The three observations are distinct valid
inputs, not 1,000 repeated executions; therefore this experiment characterizes
KAT-input sensitivity and does not provide a confidence interval for runtime
noise. The maximum-to-minimum ratio is approximately 1.09, so the conclusion
that direct ML-DSA-65 verification is a tens-of-millions-of-gas workload is
stable across the selected valid vectors. The artifact retains the raw
vector-level values. At 31,050,059 gas for vector 0, one direct verification
also exceeds the 16,777,216-gas (2^24) per-transaction cap introduced by
EIP-7825 [31], even before calldata and transaction overhead are included;
under that rule this direct path could not be submitted as a single mainnet
transaction.

### 5.3.2 Comparison with Sie (2026) and other PQC gas studies

Sie [40] is the closest external comparison, but it measures a different
application boundary: IoT data authentication and Merkle-root anchoring rather
than x402 authorization and settlement. Sie reports the following published
or reproduced verifier rows:

| External study and mode | Scheme | Reported gas | Status in this paper |
|---|---|---:|---|
| Sie, optimized branch, KAT | ML-DSA-44 | 1,192,929 | External result, not this repository |
| Sie, main branch | ML-DSA-44 | 8,128,360 | External result, not this repository |
| Sie, NIST-compliant Solidity | Falcon-512 | 4,818,843 | External result, not this repository |
| Sie, EVM-friendly variant | Falcon-512 | 1,547,336 | External result, not this repository |
| Sie, EIP-8355 precompile assumption | ML-DSA-44 record | 112,490 | Counterfactual external result |

The present V1 values (69,954--92,589 gas, depending on scheme) are
`proxy_workload` values and are therefore not evidence that PQC verification
is cheaper than the rows above. The comparison instead has two limited uses:
it prevents the V1 proxy from being mistaken for a cryptographic verifier, and
it shows why implementation, encoding, and calldata-floor choices must be
reported alongside any PQC gas number. Virani's independent measurements
[41] and the `poqeth` results [42] point to the same comparability warning:
different verifier constructions and hash choices cannot be collapsed into one
unqualified “PQC gas” number.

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

The separately labelled direct-verifier arm uses the measured KAT verifier plus
the measured V0 non-verifier settlement tail. At the same base parameters and
`$0.10` payment, its rows are:

| Variant | Scheme | Effective gas | Cost USD | SVR | `V*` at phi=0.01 USD | Status |
|---|---|---:|---:|---:|---:|---|
| V1-direct | ML-DSA-44 | 8,410,759 | 0.25232277 | 2.5232277 | 25.232277 | modeled_from_measured_verifier |
| V1-direct | ML-DSA-65 | 31,130,260 | 0.9339078 | 9.339078 | 93.39078 | modeled_from_measured_verifier |
| V1-direct | Falcon-512 | 3,976,565 | 0.11929695 | 1.1929695 | 11.929695 | modeled_from_measured_verifier |

These values are model outputs, not complete direct-verifier transactions.
`paper/artifacts/break_even.csv` preserves the corresponding direct-verifier
cost, SVR, and break-even columns alongside the winner-only measured-path
columns.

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
Changing those parameters changes the break-even result. Figure 2 plots the
fee-to-value ratio of the best available measured path across payment values
for batch sizes `N=1`, `N=10`, `N=50`, and `N=100`.

![Figure 2. Fee-to-value ratio (SVR) across payment values for batch sizes N=1, 10, 50, and 100.](Figure_2.png)

**Figure 2.** Fee-to-value ratio (SVR) of the best available measured path
across payment values (`$0.01`, `$0.1`, `$1`, `$10`) for `N=1`, `N=10`,
`N=50`, and `N=100` (base scenario, `p_gas=0.01` gwei, `P_ETH=$3,000`). The
`N=1` panel uses its own vertical scale because unamortized paths dominate
it. Generated by `simulator/runner.py` from
`paper/artifacts/fig_fee_to_value.svg`.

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
| H2 | supported | Direct ML-DSA-65 KAT gas `31,050,059`, or `1,150.30` times the V0 verifier call (rounded to two decimals); all three valid vectors remain at or above `28,537,768` gas | The independently sourced ML-DSA-65 direct verifier meets the stored `10^3`-times threshold, and the order of magnitude persists across the selected vectors. |
| H3 | supported | V3 N=100 to V1 ratio `0.009126461093175999`; ML-DSA-65 V3 N=100 SVR at `$0.10` is `0.000245949` | The measured commitment path meets the stored criterion under the supplied model. |
| H4 | supported_bytes_insufficient_latency | Falcon signature `655` B versus ML-DSA-65 `3,309` B; same latency backend false | Byte evidence supports the size part; latency is not identified across backends. |
| H5 | supported | ML-DSA-65 header exceedance `1,000`; body successes `1,000` | Header failure and body recovery are both observed. |

H2 is evaluated against the direct KAT measurement rather than the V1 proxy:
the measured ML-DSA-65 verifier is millions of gas and exceeds the artifact's
predefined `10^3`-times criterion. The result is `supported`, but it remains
an implementation-specific observation rather than a universal gas constant.
The proxy remains a separate economics boundary. Similarly, H4 is not presented
as a Falcon latency win because its latency backend is `native` while ML-DSA-65
is `python`.

## 7. Discussion

### 7.1 What breaks first?

The first unambiguous failure is transport. ML-DSA-65 and the hybrid exceed the
measured header limit, and the corresponding header requests fail in all
observed attempts. A body or fallback path restores successful requests in the
local experiment. This finding is independent of the unresolved question of
how an EVM would implement PQC verification.

The second conclusion is architectural. ERC-3009-style settlement is bounded
by an ECDSA recovery interface [28], while PQC signatures require a different
authorization boundary. The measured V2/V3 paths show the cost of committing
to a leaf or root after off-chain verification. They also make the trust
assumption visible: the facilitator, or a future dispute mechanism, becomes
part of the design. This is consistent with batch-signature and naysayer
approaches that exchange repeated on-chain verification for an auditable
commitment and an adjudication path [43, 44].

These findings extend the post-quantum performance literature from the web
stack to the payment-protocol layer. Post-quantum TLS [5], quantum-resistant
TLS [3], and Industrial IoT measurements [7] show that larger
authentication objects raise handshake or device cost; here the first failure
occurs earlier in the stack, when the authorization object does not fit an
HTTP header at all. The multi-layer analysis of Rios and Montenegro
[6] and the layer-2 rollup model of Melo et al. [8]
do not cover the payment-authorization boundary; the results above show that
this boundary must be measured separately, because a signature that fits the
HTTP layer can still exceed the per-transaction gas limit at the settlement
layer.

### 7.2 Direct verification versus commitment

The direct KAT measurements make the self-contained verification boundary
explicit, but they are concrete unaudited ports rather than a production
implementation. V2 and V3 are honest measurements of the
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
   headers exceed the deployment limit, using the v1 names in this experiment
   or the v2 names in the current HTTP transport [2];
3. use a verified off-chain PQC implementation and commit only an auditable
   leaf or root on-chain;
4. treat a precompile as a future sensitivity case, not as an available
   implementation; the candidate EIPs [54-57] are drafts, not activated
   protocol facilities;
5. repeat the gas experiment when a verified on-chain PQC implementation
   becomes available.

The sequence is an engineering interpretation of the measured boundaries. It
does not claim that the local facilitator is production-ready.

## 8. Limitations and threats to validity

1. **Verifier implementation status:** the direct ML-DSA/Falcon KAT rows use
   vendored, experimental, unaudited Solidity ports, including the
   independently sourced VeriPQ ML-DSA-65 port. They are concrete gas
   measurements, not a standardized or production-verifier claim; V1 remains
   `proxy_workload`.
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
   and facilitator availability are outside the measured artifact set. PQC
   TLS studies [5, 25, 26], quantum-resistant TLS [3],
   and Industrial IoT measurements [7] show why production
   network conditions may matter, and layer-2 payment studies
   [8, 34] show that off-chain settlement
   cost is not captured by base-layer gas alone.
9. **Account/token interface:** ERC-1271 is a contract-account validation
   standard [30], not proof that a particular USDC deployment accepts a
   contract authorization. The D2 discussion is consequently deployment-
   specific; this paper does not assert a blanket “USDC supports” or “USDC
   does not support” result.
10. **Input-dependent verification gas:** the vendored verifiers use
    rejection-sampling loops whose iteration count depends on the input, so
    verification gas is not a fixed constant; the three valid ML-DSA-65
    vectors already span 28,537,768–31,050,059 gas, and other inputs could
    cost more before rejection.

## 9. Reproducibility and artifact map

The tables and figures in this paper are not hand-filled inputs. They are
copied from the following committed artifacts:

- `paper/artifacts/size_table.csv`
- `paper/artifacts/microbench.csv`
- `paper/artifacts/microbench_replication_seed7.csv`
- `paper/artifacts/microbench_replication_seed123.csv`
- `paper/artifacts/microbench_native.csv`
- `paper/artifacts/microbench_native_replication2.csv`
- `paper/artifacts/http402.csv`
- `paper/artifacts/http402_live.csv`
- `paper/artifacts/http402_proxy_sensitivity.csv`
- `paper/artifacts/http402_proxy_sensitivity_seed7.csv`
- `paper/artifacts/http402_proxy_sensitivity_seed123.csv`
- `paper/artifacts/gas_table.csv`
- `paper/artifacts/pqc_gas_real.csv`
- `paper/artifacts/pqc_gas_robustness.json`
- `paper/artifacts/pqc_verifier_provenance.json`
- `paper/artifacts/related_work_matrix.csv`
- `paper/artifacts/economics.csv`
- `paper/artifacts/break_even.csv`
- `paper/artifacts/latency.csv`
- `paper/artifacts/hypotheses.json`
- `paper/artifacts/v4_assumptions.json`
- `paper/artifacts/fig_fee_to_value.svg`
- `paper/artifacts/fig_latency.svg`
- `paper/artifacts/reviewer_risk_summary.json`

The figure sources are generated by `simulator/runner.py`. The gas and
in-process HTTP source tables are generated by `simulator/m2_runner.py`; the
live HTTP, Nginx sensitivity, native C, and direct KAT gas artifacts are
generated by `benchmarks/http402_live.py`, `benchmarks/http402_proxy.py`,
`benchmarks/microbench_native.py`, `benchmarks/pqc_gas_real.py`, and
`benchmarks/pqc_gas_robustness.py`. The
related-work matrix is generated by
`paper/scripts/related_work_matrix.py`. The size and Python microbenchmark
tables are generated by `benchmarks/size_table.py` and
`benchmarks/pqc_bench.py`; reviewer-risk repetitions are summarized by
`paper/scripts/reviewer_risk_analysis.py`. Values in the manuscript are
rounded only where the source table already supplies a displayed decimal
representation; the artifact remains authoritative. An independent per-file
comparison against the pinned upstream commits (recorded on 2026-12-18 in
`paper/reviews/upstream_provenance_diff_20261218.md`) shows that every
vendored Solidity source differs from upstream only by the pragma-version
lowering to `^0.8.24` (two ZKNOX files are byte-identical), with no other
line changes.

The clean-run provenance index records SHA-256 hashes over the LF bytes of each
artifact. A repository `.gitattributes` pins these files to LF on checkout, so
`python -m paper.scripts.audit_artifacts` and its pytest gate verify the hashes
identically on every platform, including a fresh Windows checkout under git's
default `core.autocrlf=true`.

### 9.1 Data availability and research ethics

All numerical results are available in the committed CSV/JSON/SVG artifacts
listed above, with their generating scripts and run metadata. The repository
uses synthetic payment requests, a local Anvil chain, a local mock token, and
no production keys, real funds, customer records, or human-participant data.
On that stated scope, the experiment does not involve human-subject research
and required no ethics approval. The project repository is public on GitHub at
`https://github.com/leeyonsei78/open_x402_pqc_bottleneck` (branch `main`,
commit `516065d`), where all code, benchmark scripts, measurement artifacts,
and verification scripts can be used immediately.

## 10. Conclusion

Replacing ECDSA authorization with PQC authorization changes the x402 problem
at several boundaries. In the measured testbed, ML-DSA-65 and the hybrid
cross the configured header boundary, whereas body transport restores
successful requests. V2 and V3 provide measured commitment boundaries that
reduce the on-chain payload and amortize the commitment cost across a batch.

The gas conclusions are limited to what the repository measures: ECDSA,
commitment, inclusion, an explicitly labelled V1 proxy workload, and direct KAT
calls for three concrete vendored Solidity ports. The direct rows are not
universal or production-verifier claims. Within those boundaries, the base
economics artifact reaches the 1% target for a `$0.01` payment at `N=50`
through V3 for all four PQC schemes. V4 indicates how a future precompile
could be evaluated, but its values remain assumptions. The external comparison
with Sie [40] reinforces the need to keep verifier implementations and data
boundaries separate; it does not convert this repository's V1 proxy into a PQC
verification measurement.

The resulting design choice is a trade-off between trust and gas. Direct PQC
verification can reduce reliance on the facilitator if it is implemented and
verified, but the measured direct cost is very high in these concrete
experimental ports. Off-chain verification with commitment is measurable today
in the local testbed, but it must be paired with facilitator governance,
auditability, and a dispute mechanism.

## CRediT authorship contribution statement

**Jongjae Lee:** Conceptualization, Methodology, Software, Validation, Formal
analysis, Investigation, Data curation, Writing – original draft, Writing –
review & editing, Visualization.

## Declaration of competing interest

The author declares no known competing financial interests or personal
relationships that could have appeared to influence the work reported in this
paper.

## Funding

This research did not receive any specific grant from funding agencies in the
public, commercial, or not-for-profit sectors.

## Data availability

All synthetic testbed code, benchmark scripts, raw measurement artifacts, and
run manifests are publicly available in the GitHub repository
`https://github.com/leeyonsei78/open_x402_pqc_bottleneck` (branch `main`,
commit `516065d`; artifacts under `paper/artifacts/`). All code, artifacts,
and verification scripts can be used immediately.

## Declaration of generative AI and AI-assisted technologies in the manuscript preparation process

During the preparation of this work the author used AI-assisted coding and
language-editing tools (including Claude Code and Codex CLI for pre-submission
review) to organize reproducibility scripts, format tables, and polish
English phrasing. After using these tools, the author reviewed and verified
all numerical artifacts and manuscript text and takes full responsibility for
the content of the published article.
## References


1. Fielding, R., Nottingham, M., & Reschke, J. (Eds.). (2022). *RFC 9110: HTTP Semantics*. IETF. https://www.rfc-editor.org/rfc/rfc9110
2. Coinbase. (2025–2026). *x402 Protocol Specification (v1)* and *Transport: HTTP (v2)*. GitHub, `coinbase/x402`. https://github.com/coinbase/x402
3. Rubio García, C., Rommel, S., Takarabt, S., Vegas Olmos, J. J., Guilley, S., Nguyen, P., & Tafur Monroy, I. (2024). Quantum-resistant Transport Layer Security. *Computer Communications*, 213, 345–358. https://doi.org/10.1016/j.comcom.2023.11.010
4. Chamola, V., Jolfaei, A., Chanana, V., Parashari, P., & Hassija, V. (2021). Information security in the post quantum era for 5G and beyond networks: Threats to existing cryptography, and post-quantum cryptography. *Computer Communications*, 176, 99–118. https://doi.org/10.1016/j.comcom.2021.05.019
5. Montenegro, J. A., Rios, R., & Lopez-Cerezo, J. (2026). A performance evaluation framework for post-quantum TLS. *Future Generation Computer Systems*, 175, 108062. https://doi.org/10.1016/j.future.2025.108062
6. Rios, R., & Montenegro, J. A. (2026). Post-Quantum Cryptography: A Multi-layer Bottleneck Analysis. *International Journal of Information Security*, 25(3), 89. https://doi.org/10.1007/s10207-026-01242-0
7. Cruz-Piris, L., Marín-López, A., Álvarez-Campana, M., Sanz, M., Moreno, J. I., & Arroyo, D. (2025). Measuring the impact of post quantum cryptography in Industrial IoT scenarios. *Internet of Things*, 34, 101793. https://doi.org/10.1016/j.iot.2025.101793
8. Melo, C., Miqueias, J., Messias, J., Gonçalves, G., Silva, F. A., Soares, A., & Araujo, J. (2026). A stochastic performance model for evaluating Ethereum layer-2 rollups. *Future Generation Computer Systems*, 179, 108316. https://doi.org/10.1016/j.future.2025.108316
9. Asim, M., Wu, J., Li, W., Lin, Z., Zhang, P., He, H., Wei, D., & Mohi-ud-Din, G. (2026). Quantum-resistant blockchain architecture for secure vehicular networks: A ML-KEM-enabled approach with PoA and PoP consensus. *Future Generation Computer Systems*, 180, 108391. https://doi.org/10.1016/j.future.2026.108391
10. Perna, G., Trevisan, M., Giordano, D., & Drago, I. (2022). A first look at HTTP/3 adoption and performance. *Computer Communications*, 187, 115–124. https://doi.org/10.1016/j.comcom.2022.02.005
11. Kempf, M., Jaeger, B., Zirngibl, J., Ploch, K., & Carle, G. (2024). QUIC on the Fast Lane: Extending Performance Evaluations on High-rate Links. *Computer Communications*, 223, 90–100. https://doi.org/10.1016/j.comcom.2024.04.038
12. Mercan, S., Erdin, E., & Akkaya, K. (2021). Improving transaction success rate in cryptocurrency payment channel networks. *Computer Communications*, 166, 196–207. https://doi.org/10.1016/j.comcom.2020.12.009
13. Aumayr, L., Ceylan, E., Kopyciok, Y., Maffei, M., Moreno-Sanchez, P., Salem, I., & Schmid, S. (2025). Optimizing virtual payment channel establishment in the face of on-path adversaries. *Computer Communications*, 238, 108155. https://doi.org/10.1016/j.comcom.2025.108155
14. nginx. *Module ngx_http_core_module — `large_client_header_buffers`*. https://nginx.org/en/docs/http/ngx_http_core_module.html#large_client_header_buffers
15. Ethereum Improvement Proposals. *EIP-7623: Increase calldata cost* (Final). https://eips.ethereum.org/EIPS/eip-7623
16. National Institute of Standards and Technology. (2024). *Module-Lattice-Based Digital Signature Standard* (FIPS 204). U.S. Department of Commerce. https://doi.org/10.6028/NIST.FIPS.204
17. National Institute of Standards and Technology. (2023). *Digital Signature Standard (DSS)* (FIPS 186-5). U.S. Department of Commerce. https://doi.org/10.6028/NIST.FIPS.186-5
18. Fouque, P.-A., Hoffstein, P., Kirchner, P., Lyubashevsky, V., Pornin, T., Prest, T., Ricosset, T., Seiler, G., Whyte, W., & Zhang, Z. (2018). *Falcon: Fast-Fourier Lattice-based Compact Signatures over NTRU — Specifications v1.0*. https://www.falcon-sign.info/
19. National Institute of Standards and Technology. (in development). *FIPS 206: FN-DSA (Falcon)*. NIST PQC standardization status page. https://csrc.nist.gov/projects/post-quantum-cryptography/post-quantum-cryptography-standardization
20. National Institute of Standards and Technology. (2024). *Stateless Hash-Based Digital Signature Standard* (FIPS 205). U.S. Department of Commerce. https://doi.org/10.6028/NIST.FIPS.205
21. National Institute of Standards and Technology. (2024). *Module-Lattice-Based Key-Encapsulation Mechanism Standard* (FIPS 203). U.S. Department of Commerce. https://doi.org/10.6028/NIST.FIPS.203
22. Ducas, L., Kiltz, E., Lepoint, T., Lyubashevsky, V., Schwabe, P., Seiler, G., & Stehlé, D. (2018). CRYSTALS-Dilithium: A Lattice-Based Digital Signature Scheme. *IACR Transactions on Cryptographic Hardware and Embedded Systems*, 2018(1), 238–268. https://doi.org/10.46586/tches.v2018.i1.238-268
23. Moody, D., Perlner, R., Regenscheid, A., Robinson, A., & Cooper, D. (2026). *Transition to Post-Quantum Cryptography Standards* (NIST IR 8547, final). National Institute of Standards and Technology. https://doi.org/10.6028/NIST.IR.8547
24. Rescorla, E. (2018). *RFC 8446: The Transport Layer Security (TLS) Protocol Version 1.3*. IETF. https://www.rfc-editor.org/rfc/rfc8446
25. Paquin, C., Stebila, D., & Tamvada, G. (2020). Benchmarking Post-Quantum Cryptography in TLS. In *Post-Quantum Cryptography (PQCrypto 2020)*, LNCS 12100, 72–91. Springer. https://doi.org/10.1007/978-3-030-44223-1_5
26. Sikeridis, D., Kampanakis, P., & Devetsikiotis, M. (2020). Post-Quantum Authentication in TLS 1.3: A Performance Study. *Proceedings of the 2020 Network and Distributed System Security Symposium*. https://doi.org/10.14722/ndss.2020.24203
27. Node.js. *CLI options — `--max-http-header-size`*. https://nodejs.org/api/cli.html#--max-http-header-sizesize
28. Ethereum Improvement Proposals. *ERC-3009: Transfer With Authorization* (Draft). https://eips.ethereum.org/EIPS/eip-3009
29. Ethereum Improvement Proposals. *EIP-712: Typed structured data hashing and signing* (Final). https://eips.ethereum.org/EIPS/eip-712
30. Ethereum Improvement Proposals. *ERC-1271: Standard Signature Validation Method for Contracts* (Final). https://eips.ethereum.org/EIPS/eip-1271
31. Ethereum Improvement Proposals. *EIP-7825: Transaction Gas Limit Cap* (Final). https://eips.ethereum.org/EIPS/eip-7825
32. Ethereum Improvement Proposals. *EIP-4844: Shard Blob Transactions* (Final). https://eips.ethereum.org/EIPS/eip-4844
33. Ethereum Improvement Proposals. *EIP-7976: Increase Calldata Floor Cost* (Last Call). https://eips.ethereum.org/EIPS/eip-7976
34. Benedetti, M., De Sclavis, F., Favorito, M., Galano, G., Giammusso, S., Muci, A., & Nardelli, M. (2025). An analysis of pervasive payment channel networks for Central Bank Digital Currencies. *Computer Communications*, 240, 108199. https://doi.org/10.1016/j.comcom.2025.108199
35. Hwerbi, K., Amdouni, I., Adjih, C., Saidane, L. A., & Laouiti, A. (2025). Delay analysis of BFT consensus: Case study of Narwhal and Bullshark protocols. *Computer Communications*, 242, 108278. https://doi.org/10.1016/j.comcom.2025.108278
36. Ismayilov, G., & Özturan, C. (2025). PTTS: Zero-knowledge proof-based private token transfer system on Ethereum blockchain and its network flow based balance range privacy attack analysis. *Journal of Network and Computer Applications*, 233, 104045. https://doi.org/10.1016/j.jnca.2024.104045
37. Jithu Vijay, V. P., Shahanas, I. N., Thampi, S. M., & Nair, A. S. (2026). A quantum-secure digital signature-based communication protocol for the Internet of Drones (IoD). *Journal of Network and Computer Applications*, 245, 104398. https://doi.org/10.1016/j.jnca.2025.104398
38. Li, J., Nong, Q., & Liu, Z. (2025). A resilient fog-enabled IoV architecture: Adaptive post-quantum security framework with generalized signcryption and blockchain-enhanced trust management. *Journal of Network and Computer Applications*, 244, 104367. https://doi.org/10.1016/j.jnca.2025.104367
39. Delgado-von-Eitzen, C., Anido-Rifón, L., Ruiz-Molina, M., & Fernández-Iglesias, M. J. (2025). Bridging the Gap: Achieving Seamless Interoperability Between Ethereum-Based Blockchains Using Inter-Blockchain Communication Protocols. *Software: Practice and Experience*, 55(11), 1749–1772. https://doi.org/10.1002/spe.70008
40. Sie, M.-F. (2026). *Post-Quantum Authentication of IoT Data on Ethereum: Signatures, the Calldata Floor, and Device-Signed Merkle Roots*. arXiv:2611.08108. https://arxiv.org/abs/2611.08108
41. Virani, A. (2026). *PQSigAbstract: A Modular Post-Quantum Signature Verification Architecture for Ethereum* (v1.0). Zenodo. https://doi.org/10.5281/zenodo.20506933
42. Kysil, R., Seres, I. A., Kutas, P., & Kelecsényi, N. (2025). *poqeth: Efficient, post-quantum signature verification on Ethereum*. IACR Cryptology ePrint Archive 2025/091; ACM ASIA CCS '25, 327–343. https://doi.org/10.1145/3708821.3736193
43. Aguilar-Melchor, C., Albrecht, M. R., Bailleux, T., Bindel, N., Howe, J., Hülsing, A., Joseph, D., & Manzano, M. (2024). Batch Signatures, Revisited. In *Topics in Cryptology — CT-RSA 2024*, LNCS, 163–186. Springer. https://doi.org/10.1007/978-3-031-58868-6_7
44. Seres, I. A., Glaeser, N., & Bonneau, J. (2024). Short Paper: Naysayer Proofs. In *Financial Cryptography and Data Security (FC 2024)*, LNCS, 22–32. Springer. https://doi.org/10.1007/978-3-031-78679-2_2
45. Li, Z., Wang, Q., & Wang, Z. (2026). *Five Attacks on x402 Agentic Payment Protocol*. arXiv:2605.11781. https://arxiv.org/abs/2605.11781
46. Xiang, Y., Perešíni, M., Lei, Y., Li, Y., Zhang, Y., Deppeler, A., Yuen, T. H., Chen, S., Wang, Q., & Stiller, B. (2026). *AgentBank: Banking on Blockchain Agentic Payments*. arXiv:2611.32389. https://arxiv.org/abs/2611.32389
47. Chen, Z., Hsieh, E., & Fu, V. (2026). *Agent Money Benchmark: Can AI Agents Be Trusted to Spend Money?* arXiv:2611.28610. https://arxiv.org/abs/2611.28610
48. x402spendguard. (2026). *x402-spendguard — a spend firewall for AI agents that pay via x402*. GitHub. https://github.com/x402spendguard/x402-spendguard
49. Wang, Q., Yang, Y., Chen, Y., Ji, S., & Payer, M. (2026). When HTTP 402 Meets the Blockchain: Risks on Emerging x402 Payments. In *35th USENIX Security Symposium (USENIX Security 26)*, 653–672. USENIX Association. https://www.usenix.org/conference/usenixsecurity26/presentation/wang-qinying
50. Mikhaiel, A., & Ghadafi, E. (2026). *Evaluating Post-Quantum and Hybrid Signatures for Blockchains: Performance, Storage and Ledger Growth*. arXiv:2611.34229. https://arxiv.org/abs/2611.34229
51. Odlyzko, A. (2003). The Case Against Micropayments. In *Financial Cryptography (FC 2003)*, LNCS 2742, 77–83. Springer. https://doi.org/10.1007/978-3-540-45126-6_6
52. WizardOfMenlo. (2024-12-19). *Tasklist for post-quantum ETH*. Ethereum Research. https://ethresear.ch/t/tasklist-for-post-quantum-eth/21296
53. asanso (Nomadu27). (2025-02-18). *The road to Post-Quantum Ethereum transaction is paved with Account Abstraction (AA)*. Ethereum Research. https://ethresear.ch/t/the-road-to-post-quantum-ethereum-transaction-is-paved-with-account-abstraction-aa/21783
54. Ethereum Improvement Proposals. *EIP-8051: Precompile for ML-DSA signature verification* (Draft). https://eips.ethereum.org/EIPS/eip-8051
55. Ethereum Improvement Proposals. *EIP-8052: Precompile for Falcon support* (Draft). https://eips.ethereum.org/EIPS/eip-8052
56. Ethereum Improvement Proposals. *EIP-8355: Precompiles for ML-DSA Verification* (Draft). https://eips.ethereum.org/EIPS/eip-8355
57. Ethereum Improvement Proposals. *EIP-7619: Precompile Falcon512 generic verifier* (Draft). https://eips.ethereum.org/EIPS/eip-7619

## Appendix A. Open items and scope boundaries

- Direct ML-DSA-44, ML-DSA-65, and Falcon-512 Solidity verification gas is
  measured in `pqc_gas_real.csv` using valid KATs. ML-DSA-65 vector-level
  sensitivity is measured in `pqc_gas_robustness.json`; production-grade
  audited verification and a direct hybrid verifier measurement remain open
  measurements; V1 economics remains `proxy_workload`.
- Cross-backend latency comparison is not measured; it requires matched
  implementations. Current H4 explicitly records the backend mismatch.
- Public-chain or L2 fee behavior is not measured; current economics are
  local-EVM gas converted with the supplied model parameters.
- The external reference audit is **resolved for this paper**: all 57 entries
  are listed above; the original 40 were cross-checked against
  `paper/references_verified.md` (2026-12-05), the 11 references added on
  2026-12-22 were verified against Crossref metadata, and the 6 Computer
  Communications references added on 2026-12-23 were verified against
  Crossref metadata. No external
  unverified-reference item remains in the manuscript. This does not turn the
  remaining open measurements into completed measurements.
- x402 header scope is resolved: the artifacts measure v1-style
  `X-PAYMENT`/`X-PAYMENT-RESPONSE`; v2 names are documented in [2] but were
  not measured.
- ERC-1271/USDC compatibility remains deployment-specific and is not asserted:
  [30] defines the interface, while acceptance by a particular token contract
  must be verified from that deployment's source and call path.
