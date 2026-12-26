# Measuring the Post-Quantum Bottleneck in x402 Payments: HTTP Transport Limits, Transaction-Level EVM Gas Decomposition, and Commitment-Based Batching

**Author:** Jongjae Lee  
**Affiliation:** Independent Researcher, Naebalsan-dong, Gangseo-gu, Seoul 07645, Republic of Korea  
**Corresponding author:** Jongjae Lee  
**Email:** privat@naver.com  
**ORCID:** https://orcid.org/0009-0001-2693-1482  

## Abstract

x402 agentic payments authorize an HTTP 402 request with an ECDSA signature that is later settled on-chain. This paper measures the system bottlenecks when that signature is replaced by ML-DSA-44, ML-DSA-65, Falcon-512, a hybrid, or extended ML-DSA-87 and SLH-DSA schemes. In a reproducible local testbed the x402 v1 header grows from 577 B to 9,745 B; at an 8,192-B limit all 1,000 ML-DSA-65 header requests fail while body transport succeeds 1,000/1,000. The v2 envelope moves ML-DSA-44 over the boundary (7,289 B to 8,394 B), leaving Falcon-512 within it (4,520 B). Measured Prague-receipt transaction gas is 26,993 for ECDSA, 3,935,714 for Falcon-512, 8,384,643 for ML-DSA-44 and 31,319,143 for ML-DSA-65, which exceeds the 30-million gas block limit and the 16,777,216 EIP-7825 cap. Optimistic commitment batching with a single-leaf PQC dispute resolves this through a challengeable-pool restriction, costing 819.83 gas per payment at N=100 and meeting a 1% target at $0.01 payments.

**Keywords:** x402 payment protocol, post-quantum cryptography, HTTP transport, EVM gas, transaction gas decomposition, commitment batching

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

Post-quantum migration cost is increasingly being quantified across the computing stack: TLS handshakes [3, 5, 24-26], layered web-stack bottlenecks [6, 7], HTTP/3 and QUIC transport [10, 11], payment channels [12, 13, 34], layer-2 rollups [8], and consensus protocols [35]. Section 2.1 reviews these studies and Section 2.2 compares their reported numbers with ours. Their unit of analysis is the handshake, link, channel, or rollup, not the HTTP payment envelope and its ledger settlement, and none of them measures what happens when the x402 authorization signature itself is replaced. For x402, a larger signature is not merely a longer message: it meets three hard system boundaries at once. First, the HTTP header-size limit of proxies and servers (the nginx 8 KiB and Node.js 16 KiB values are deployment reference points [14, 27]). Second, the EVM transaction-gas budget, where EIP-7623 imposes a calldata floor [15] and EIP-7825 caps a single transaction at 16,777,216 gas (2^24) inside a 30-million-gas block [31]. Third, the settlement interface: ERC-3009 `transferWithAuthorization` is an `ecrecover` path [28], so replacing the signature replaces the verification interface, not only a field.

The transport naming requires an explicit scope boundary. The HTTP 402 replay
experiment implements the x402 v1 convention, in which the payment proof is
carried in `X-PAYMENT` and the response in `X-PAYMENT-RESPONSE`. The current
x402 v2 HTTP transport renames these fields to `PAYMENT-SIGNATURE`,
`PAYMENT-REQUIRED`, and `PAYMENT-RESPONSE` and adds an accepted-requirements
object [2]. Section 5.6 therefore adds a separate wire-level v1/v2 envelope
comparison: it measures the serialized protocol header lines of both versions
(it is not an HTTP replay of v2 requests) and shows that the v2 envelope pushes
ML-DSA-44 over the same 8,192-byte boundary. The HTTP status and failure results
below remain v1-shaped.

The study follows four bottlenecks:

1. **Transport:** serialized signature and public-key material in an
   x402 v1 `X-PAYMENT` header or request body. The HTTP status and header
   semantics follow [1], while the 8,192-byte local boundary is motivated by
   the nginx default documented in [14] and is not a universal proxy limit.
2. **Latency:** key generation, signing, verification, and HTTP round trip.
3. **Gas:** the ECDSA baseline, KAT-based ML-DSA/Falcon verifier calls, the
   labelled V1 workload boundary, measured end-to-end verification
   transactions decomposed under EIP-7623, leaf commitment, and Merkle
   inclusion, interpreted with the calldata-cost context of [15] and the
   transaction-gas cap of [31].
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

At the transaction level, the measured receipts close the loop with the EVM's own accounting rules. On a local Anvil node at the Prague hard fork, the measured end-to-end receipt is 26,993 gas for ECDSA, 3,935,714 gas for Falcon-512, 8,384,643 gas for ML-DSA-44 (plus a one-time 4,927,663-gas key-registration transaction) and 31,319,143 gas for ML-DSA-65; the EIP-7623 formula reproduces every receipt exactly. The ML-DSA-65 transaction exceeds both the 30,000,000-gas block limit and the 16,777,216-gas EIP-7825 transaction cap: a 30M-gas node runs out of gas, a 36M-gas node succeeds, and an Osaka node with EIP-7825 enabled runs out of gas at the cap. This produces the ML-DSA-65 challenge-gas paradox: in an optimistic commitment architecture the on-chain fraud proof for a committed ML-DSA-65 leaf cannot fit in a single transaction, so an “optimistic” batch over ML-DSA-65 leaves would be unrefutable and therefore trust-based. The protocol must choose an explicit remedy: restrict the challengeable pool to schemes that fit a bounded transaction (Falcon-512, ML-DSA-44), require an accompanying dispute-bond signature from a challengeable scheme, or verify interactively by bisection or a split state machine.

The contributions of this paper are:

- **Joint performance measurement:** a reproducible comparison of measured
  wire footprints, HTTP 402 header/body transport, latency, EVM gas, and
  fee-to-value economics for five signature schemes in one local testbed,
  with Wilson intervals for success and header exceedance;
- **Transaction-level gas decomposition:** measured Anvil (Prague)
  end-to-end transaction receipts for ECDSA, Falcon-512, ML-DSA-44
  (including a one-time key-registration transaction) and ML-DSA-65,
  verified against the EIP-7623 formula, together with modeled
  wire-calldata rows for all five schemes;
- **Gas-bound analysis and probes:** block-limit (30M / 36M) and EIP-7825
  (16,777,216-gas cap) probes of the ML-DSA-65 transaction, and the
  resulting ML-DSA-65 challenge-gas paradox with three explicit protocol
  fallbacks;
- **Transport-version, runtime and extended-scheme matrix (P1):** a serialized
  x402 v1/v2 envelope comparison for the five schemes (the v2 protocol header
  lines total 8,394 B for ML-DSA-44, above the 8,192-B boundary, while
  Falcon-512 stays within it at 4,520 B); measured header-rejection thresholds
  for three local HTTP runtimes (Node.js v22.15.1 returns HTTP 431 at a
  16,351-B header line, Python http.server at 65,537 B, and FastAPI/Uvicorn
  showed no failure up to the 1,048,576-B probe ceiling) with five uninstalled
  runtimes recorded as `not_run`; and measured sizes and latencies for
  ML-DSA-87 and SLH-DSA-SHA2-128s/128f (n=100) with `modeled` calldata-only
  EIP-7623 lower bounds whose execution gas is assumed zero (not transaction
  measurements);
- **Threat model and protocol specification:** actors, adversary model and
  trust assumptions; Optimistic Commitment Batching (Algorithm 1) and the
  Single-Leaf PQC Dispute (Algorithm 2); and a 12-row attack–defence matrix
  classifying each defence as contract-enforced, economic assumption, or
  out of scope;
- **Economics and sensitivity:** a model that preserves measured rows, adds a
  separately labelled `V1-direct` verifier scenario and the measured
  transaction arm, marks unmeasured batching as `extrapolated`, and reports
  L1 (0.001 / 0.01 / 0.1 gwei) and explicitly assumed L2 (Base, Optimism,
  Arbitrum) fee-to-value sensitivity;
- **Quantitative comparison and scope audit:** a metric-by-metric comparison
  with five related studies (unreported metrics marked NR) and an explicit
  audit that separates measured results, backend-confounded latency,
  proxy-workload results, and V4 assumptions.

The rest of the paper is organised as follows. Section 2 states the research questions, the measured arms and the related work, compares reported numbers with ours, and specifies the threat model and protocol. Section 3 gives the cost model and the EIP-7623/EIP-7825 accounting rules. Section 4 describes the experimental method. Section 5 reports results, Section 6 audits the hypotheses, Section 7 discusses the implications, Section 8 lists limitations, Section 9 maps the reproducibility artifacts, and Section 10 concludes.

## 2. Research questions and architecture

The questions are:

- **RQ1:** Which signature formats exceed the measured HTTP header limit?
- **RQ2:** What latency distributions are observed within each backend?
- **RQ3:** What local EVM gas is observed at each architecture boundary?
- **RQ4:** At which payment and batch sizes does the modeled fee-to-value ratio
  reach the target?
- **RQ5:** What trust and engineering trade-off follows from direct verification
  versus off-chain verification and on-chain commitment?
- **RQ6:** Under a 30-million gas block limit and the 16,777,216-gas EIP-7825
  transaction cap, which signature schemes admit a single-transaction on-chain
  fraud proof for a committed leaf, and what protocol fallback follows when
  they do not?

The measured and modeled arms are listed in Table 1.

**Table 1.** Measured and modeled arms, with the interpretation of each on-chain boundary.

| Arm | Authorization | On-chain boundary | Interpretation |
|---|---|---|---|
| V0 | ECDSA-secp256k1 | `ecrecover` plus local settlement | Baseline |
| V1 | Four PQC/hybrid formats | Hash-loop proxy workload | Gas boundary only; not PQC verification |
| V1-direct | ML-DSA-44/65, Falcon-512 | Measured KAT verifier gas plus measured settlement tail | Modeled direct-verification economics |
| V1-tx | ECDSA, ML-DSA-44/65, Falcon-512 | Measured end-to-end verification transaction (Anvil, Prague) | Receipt-level transaction gas under EIP-7623 |
| V1-tx-wire | Five schemes | Modeled wire-calldata transaction (EIP-7623) | Payment-shaped calldata, modeled |
| V2 | Four PQC/hybrid formats | One leaf commitment | Off-chain verification plus leaf commitment |
| V3 | Four PQC/hybrid formats | Batch root plus inclusion proof | Off-chain verification plus Merkle batch |
| V4 | Counterfactual | Assumed precompile cost | Assumption only |

V1 is a proxy workload and is never used as a PQC verification measurement. V1-direct, V1-tx and V1-tx-wire are three distinct direct-verification views: a modeled economics arm, a measured receipt, and a modeled payment-shaped transaction.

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
FIPS 205 [20] is the parameter reference for the extended SLH-DSA signatures
measured in Section 5.6, and FIPS 203 delimits the remaining scope: ML-KEM is
not an experimental scheme here, although it matters to long-term
confidentiality [21]. The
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
Section 5.3.4 rather than treating the present V1 proxy as a PQC verifier.
Batch-signature and optimistic/naysayer work motivates the commitment trust
trade-off in V2/V3 [43, 44]. x402 security and agent-payment studies [45-49]
address attacks, spending behavior, facilitator correctness, or authorization
policy rather than the full signature-size/gas/economics chain measured here.
The cross-chain comparison in [50] evaluates signature size, timing, and ledger
growth but does not measure x402 HTTP transport or Solidity verifier gas.
Odlyzko's classic micropayment analysis [51] provides the broader adoption
context, while Ethereum Research discussions [52, 53] motivate
account-abstraction alternatives without being protocol standards.

### 2.2 Quantitative comparison with related work

Table 2 and Table 3 condense a 47-row metric-by-metric extraction
(`paper/artifacts/related_work_quantitative.csv`) into a study-level view and a
verifier-gas view. Every external number is copied verbatim from
`paper/references_verified.md`, which records the original source table or
section; a metric that the source does not report is written NR (not reported
in the compared source) and is never estimated. A dash (—) marks a quantity
that does not apply to that study's boundary.

**Table 2.** Study-level comparison of measurement boundaries (NR = not reported in the compared source; — = not applicable).

| Study | Measurement boundary | PQC verifier gas | x402 HTTP transport | Economics | Trust model |
|---|---|---|---|---|---|
| Sie [40] | IoT data authentication and Merkle-root anchoring | ML-DSA-44 1,192,929 / 8,128,360 gas; Falcon-512 4,818,843 / 1,547,336 gas; EIP-8355 precompile assumption 112,490 gas | NR | calldata and precompile sensitivity; no numeric fee-to-value value reported | NR |
| Virani [41] | Modular Ethereum PQC signature verification architecture | ML-DSA-44 1.78–1.84M; Falcon-512 965–990k; SLH-DSA-128f 349–621k gas; precompile projection 18–40× | NR | not x402-specific | NR |
| Kysil et al. [42] | poqeth on-chain verifier study | W-OTS+ 222,114; XMSS 4.36M; SPHINCS+ 11.6M gas | NR | not x402-specific | optimistic (naysayer) mode is cheapest but adds a trust assumption |
| Mikhaiel and Ghadafi [50] | Cross-chain PQC and hybrid signature comparison (13 configurations) | NR (scheme-level timing only) | NR | ledger-growth projections | NR |
| Wang et al. [49] | Facilitator-mediated x402 security (15 facilitators) | — (security study; no PQC verifier gas) | x402 protocol attacks; no byte-level PQC measurement | ecosystem and gas-abuse analysis | NR |
| This study | x402 authorization and settlement (v1 HTTP replay; v1/v2 envelope bytes measured) | measured end-to-end tx 26,993 / 3,935,714 / 8,384,643 / 31,319,143 gas (ECDSA / Falcon-512 / ML-DSA-44 / ML-DSA-65); extended ML-DSA-87 and SLH-DSA: modeled calldata-only lower bounds only | measured headers 577–9,917 B (v1) and 836–11,278 B (v2 totals); 0/1,000 header vs 1,000/1,000 body at the 8,192-B limit; runtime thresholds Node.js 16,351 B / Python http.server 65,537 B / FastAPI none to 1,048,576 B; Nginx 1.27 sensitivity | measured commitment plus SVR / break-even; L1 and assumed-L2 sensitivity | contract-enforced checks plus bond assumption |

**Table 3.** Reported on-chain post-quantum verifier gas and ECDSA baseline (external rows as reported by the cited study; "this study" rows are measured or explicitly labeled).

| Study | Scheme / construction | Verifier gas | Basis | ECDSA baseline / ratio |
|---|---|---|---|---|
| Sie [40] | ML-DSA-44 | 1,192,929 (optimized branch) / 8,128,360 (main branch) | external, reported | NR |
| Sie [40] | Falcon-512 | 4,818,843 (NIST-compliant) / 1,547,336 (EVM-friendly) | external, reported | NR |
| Sie [40] | ML-DSA-44 record, EIP-8355 precompile | 112,490 | external, assumption | 8.7× ECDSA (as reported) |
| Virani [41] | ML-DSA-44 | 1,780,000–1,840,000 | external, reported | 307× ECDSA; 3,000-gas precompile |
| Virani [41] | Falcon-512 | 965,000–990,000 | external, reported | 165× ECDSA |
| Virani [41] | SLH-DSA-128f | 349,000–621,000 | external, reported | 104× ECDSA |
| Kysil et al. [42] | W-OTS+ | 222,114 | external, reported | NR |
| Kysil et al. [42] | XMSS | 4.36M | external, reported | NR |
| Kysil et al. [42] | SPHINCS+ | 11.6M | external, reported | NR |
| Mikhaiel and Ghadafi [50] | 13 PQC/hybrid configurations | NR (scheme-level timing only) | — | NR |
| This study | ECDSA-secp256k1 (V0 verify) | 26,993 (measured tx receipt) | measured | baseline |
| This study | Falcon-512 (ZKNOX KAT verifier) | 3,896,364 (gasleft delta) / 3,935,714 (tx) | measured | 144.35× (KAT); 145.80× (tx) |
| This study | ML-DSA-44 (ZKNOX KAT verifier) | 8,330,558 (gasleft delta) / 8,384,643 (tx; one-time setKey 4,927,663) | measured | 308.62× (KAT) |
| This study | ML-DSA-65 (VeriPQ SHAKE verifier) | 31,050,059 (gasleft delta) / 31,319,143 (tx) | measured | 1,150.30× (KAT) |
| This study | Hybrid ECDSA + ML-DSA-65 | 31,189,500 (modeled wire tx) | modeled | — |
| This study | ML-DSA-87 (pqcrypto; no Solidity verifier) | 321,500 (calldata-only EIP-7623 lower bound; execution gas 0) | modeled from measured fixture | — |
| This study | SLH-DSA-SHA2-128s (pqcrypto; no Solidity verifier) | 348,440 (calldata-only EIP-7623 lower bound; execution gas 0) | modeled from measured fixture | — |
| This study | SLH-DSA-SHA2-128f (pqcrypto; no Solidity verifier) | 716,720 (calldata-only EIP-7623 lower bound; execution gas 0) | modeled from measured fixture | — |

Ratios shown for this study are derived from the two measured values listed in
the same row (the KAT ratios 308.62× and 1,150.30× are quoted in Section
5.3.1; the transaction ratios are computed against the 26,993-gas ECDSA
receipt); external ratios are as reported by the cited source. The three
extended-scheme rows (ML-DSA-87, SLH-DSA-SHA2-128s, SLH-DSA-SHA2-128f) are
EIP-7623 calldata-only lower bounds computed from measured fixtures with
execution gas set to zero; they are not verifier gas and exclude all
cryptographic execution cost.

Reading note. The lowest absolute verifier number in the literature (Kysil et
al. [42]: W-OTS+ 222,114 gas) comes from a different hash construction and a
different trust model (naysayer), and none of the external studies measures
the x402 round trip, the HTTP 402 byte boundary, or a fee-to-value ratio.
Conversely, this study does not claim the lowest verifier gas: its V1-proxy
rows are explicitly not a verifier, and its V4 precompile rows are assumptions.

### 2.3 Three-layer failure and system actors

The measured result of this paper is that replacing ECDSA-secp256k1 with a
post-quantum signature breaks the x402 payment flow at three layers at once:
the HTTP 402 header boundary (`measured`: ML-DSA-65 header 9,745 B > 8,192 B
local limit; 0/1,000 header success; in the serialized v2 envelope ML-DSA-44
reaches 8,394 B, Section 5.6), the EVM gas boundary (`measured`: direct
verifier call 8,330,558 / 31,050,059 / 3,896,364 gas vs 26,993 gas
`ecrecover`), and the settlement interface (ERC-3009
`transferWithAuthorization` is an `ecrecover` interface [28]). The cheaper
architectures (V2 leaf commitment, V3 Merkle batch) remove PQC verification
from the on-chain hot path and therefore introduce a new trust surface: the
parties that verify signatures off-chain and the commitment they post
on-chain. A payment protocol that simply says "commit a root" without saying
what happens when the committer lies, disappears, equivocates, withholds data,
or faces a quantum adversary is incomplete. This section specifies that missing
part: the actors (Table 4), the adversary (Table 5), the trust assumptions
(Table 6), the protocol (Algorithms 1–2), the scenario analysis, and the
attack–defence matrix (Table 7).

The central design claim, restated formally in Section 2.9, is:

> Under a public block gas limit of 30,000,000 gas and the EIP-7825 transaction
> gas cap of 16,777,216 gas, an optimistic commitment architecture is only
> *enforceable* for signature schemes whose on-chain verification fits in a
> single bounded transaction. `measured`: Falcon-512 (3,935,714 gas) and
> ML-DSA-44 (8,384,643 gas) fit; ML-DSA-65 as implemented by the vendored
> VeriPQ verifier (31,319,143 gas) does not. The ML-DSA-65 challenge-gas
> paradox therefore turns "just use ML-DSA-65 with optimistic commitments"
> into a protocol-design problem: restrict the challengeable pool, or build an
> interactive (bisection) verifier game, or split verification into a
> multi-transaction state machine.

**Table 4.** Actors, roles, and trust assumptions in the commitment-based x402 protocol.

| Actor | Role | Holds | Trust assumption |
|---|---|---|---|
| Client Agent | Payer; answers the 402 challenge with an x402 payment authorization (v1 `X-PAYMENT`; v2 `PAYMENT-SIGNATURE` [2]) carrying a PQC signature over the authorization digest | Long-term PQC signing key; wallet funds | Honest-but-curious; a malicious client is an adversary (Table 5) |
| Merchant (resource server) | Issues the 402 challenge, validates the payment proof, serves the resource, optionally records the inclusion receipt | Merchant identity key; claim of payment | Honest for liveness; may be greedy and accept an unfinalised payment (policy rule, not a cryptographic guarantee) |
| Facilitator | Verifies PQC signatures off-chain, batches authorizations into epoch e, builds Merkle root R_e, submits `commitBatch(root, count, totalValue)` and collects the fee | Bond B; operational keys | Untrusted: must be unable to steal, double-spend, or finalise an invalid leaf without losing more than it gains |
| Watcher / challenger | Permissionless party (another facilitator, a merchant, an agent, or a bounty hunter) that monitors committed roots and calls the dispute entry point within the challenge window χ | Challenge deposit | Incentivised by challenger reward plus slashed bond; needs at least one honest watcher (T-LIVENESS) |
| L1 settlement contract | Holds `batches[e]`, challenge status, the nullifier/spent set, the bond ledger and the bounded verifier entry points; executes Algorithms 1–2 | Immutable code; no trusted owner over user funds | Keccak-256 collision resistance and correctness of the deployed verifier code |
| Key registry (optional) | Maps `(client, schemeId, keyVersion)` to `pkHash` (or an SSTORE2 pointer such as the ZKNOX `setKey` upload) | — | Rotation governed by the client; not a trusted issuer of validity |

An authorization A carries (scheme, from, to, token, value, validAfter,
validBefore, nonce, publicKey, signature). M(A) is the canonical authorization
digest (EIP-712-style typed data [29]; for an ERC-3009-style authorization the
existing `transferWithAuthorization` typed data [28]). e is the epoch (batch
index), χ the challenge window in blocks, σ and pk the PQC signature and public
key, and H(·) Keccak-256. Merkle leaves and internal nodes are
domain-separated with the prefix bytes `0x00` and `0x01`.

### 2.4 Adversary model

**Table 5.** Adversary classes, capabilities, and exclusions.

| Class | Capability | Not capable of |
|---|---|---|
| A_net (network) | Drop, delay, reorder or duplicate HTTP messages; record (and later decrypt) TLS transcripts | Forging a PQC signature; breaking Keccak-256; breaking the PQC scheme at the stated NIST parameter set |
| A_client (malicious payer) | Create arbitrary well-formed authorizations from its own key; replay its own authorizations; race two merchants with the same nonce; use an expired `validBefore` | Spending another client's funds without a valid signature |
| A_fac (malicious facilitator) | Verify selectively; build arbitrary roots; equivocate (show a merchant a leaf not in the committed root, or vice versa); withhold leaf payloads; censor leaves; front-run epochs; submit a root containing an invalid signature | Escaping the bond/slashing ledger; altering a committed root after the challenge window |
| A_grief (griefing) | Flood the merchant or facilitator with oversized headers or signature payloads; spam batches to push challenge verification cost onto watchers; submit malformed proofs | Draining funds beyond the deposit and bond rules |
| A_q (quantum) | Store today's ECDSA-signed authorizations and TLS records and later, at a cryptographically relevant quantum computer (CRQC), forge ECDSA signatures or decrypt stored traffic (harvest-now-decrypt-later, HNDL) | Forging ML-DSA/Falcon/SLH-DSA signatures at the stated parameter sets |

The signature-level security game is standard EUF-CMA for each scheme; this
paper does not re-prove it. What it specifies is how the deployment preserves
those guarantees across the off-chain/on-chain split.

### 2.5 Trust assumptions

**Table 6.** Explicit trust assumptions of the commitment-based protocol.

| ID | Assumption | Consequence if violated |
|---|---|---|
| T-HASH | Keccak-256 is collision-resistant, and the PQ scheme's internal hash is secure | Merkle/leaf binding and domain separation collapse |
| T-PQSIG | The `schemeId` verifier is EUF-CMA-secure at its NIST parameter set (FIPS 204 [16], Falcon specification [18]) | Forgery becomes possible at the cryptography layer, outside this protocol |
| T-LIVENESS | At least one honest watcher is online and the L1 confirms a challenge within χ blocks | Invalid leaves can be finalised without dispute (safety reduces to T-BOND) |
| T-BOND | Bond B ≥ max(extractable gain, challenge cost) + challenger reward | A rational facilitator can profit from equivocation; challenge griefing |
| T-DA | Leaf preimages remain retrievable during an availability window χ_DA (by the committer or a data-availability layer); otherwise the availability challenge succeeds | A root whose leaves nobody can open is unchallengeable (Algorithm 2, step 7) |
| T-TRANSPORT | HTTP/TLS retry and TCP reliability are outside scope; a payload whose header exceeds the deployment limit is carried by body transport (`measured`: 1,000/1,000 body success vs 0/1,000 header success for ML-DSA-65) | Payment stall, not double-spend |

### 2.6 Protocol parameters and canonical encodings

```
LEAF_TYPEHASH   = keccak256("X402PQCLeaf(uint256 epoch,bytes32 nonce,address from,address to,address token,uint256 value,uint256 validAfter,uint256 validBefore,bytes32 schemeId,bytes32 pkHash,bytes32 msgDigest,bytes32 sigHash)")
BATCH_TYPEHASH  = keccak256("X402PQCBatch(bytes32 domainSeparator,uint256 epoch,bytes32 root,uint256 count,uint256 totalValue)")
DOMAIN_SEPARATOR = keccak256(abi.encode(BATCH_TYPEHASH, block.chainid, address(this), version))

leaf_i = keccak256(0x00 || abi.encode(
            LEAF_TYPEHASH, DOMAIN_SEPARATOR, epoch,
            nonce_i, from_i, to_i, token_i, value_i,
            validAfter_i, validBefore_i,
            schemeId_i, pkHash_i, msgDigest_i, sigHash_i))

node = keccak256(0x01 || left || right)          // ordered, position-aware pair hash
```

with `pkHash_i = H(pk_i)`, `msgDigest_i = M(A_i)` (the canonical authorization
digest), and `sigHash_i = H(σ_i)`, which binds the exact PQC signature bytes to
the leaf so that a challenge can reveal exactly one signature. The Merkle tree
is binary and ordered: `node = keccak256(0x01 || left || right)`, padded to the
next power of two by repeating the last leaf, identical to
`contracts/src/BatchCommitment.sol`, whose measured cost is reported in
Section 5.3. Root R_e = root(leaf_0 … leaf_{n-1}) with count n. Registry state:

```
struct Batch { address committer; bytes32 root; uint256 count; uint256 totalValue;
               uint256 submittedAt; uint8 status; }   // status: 0 Open, 1 Final, 2 Rejected
mapping(uint256 => Batch) batches;          // epoch -> batch
mapping(bytes32 => bool) spent;             // nullifier -> spent
mapping(address => uint256) bond;           // committer bond
mapping(bytes32 => bool) allowedScheme;     // governance whitelist of schemeId
```

### 2.7 Algorithm 1 — Optimistic Commitment Batching

```
Algorithm 1  OptimisticCommit(committer F, epoch e, leaves L[0..n-1], root R_e, V_e)
Input : committer F, epoch e (batches[e] empty), batch size n >= 1, canonical
        leaves L[0..n-1], Merkle root R_e, total value V_e
Output: batch record in state Open, event BatchCommitted

 1. require batches[e].root == 0                                 // one batch per epoch
 2. require e == lastEpoch + 1 or e <= lastEpoch + EPOCH_GRACE    // monotone epoch, grace period
 3. require 1 <= n <= MAX_LEAVES_PER_ROOT                        // gas-bound, e.g. n <= 1,000
 4. require R_e == MerkleRoot(L[0..n-1])                         // recomputed off-chain, bound in calldata
 5. require bond[F] >= B_min or msg.value >= B_min               // commit stake
 6. for each leaf i: leaf_i = LeafHash(epoch=e, fields of L[i])   // root binds all
 7. batches[e] = Batch(F, R_e, n, V_e, block.number, Open)
 8. emit BatchCommitted(e, F, R_e, n, V_e, block.number)

function finalise(e):                                            // permissionless, after the challenge window
 9. require batches[e].status == Open
10. require block.number > batches[e].submittedAt + chi
11. require !availabilityFailure(e)                               // see Algorithm 2, step 7
12. batches[e].status = Final; emit BatchFinalised(e, R_e)
```

**Gas anchoring (`measured`).** `commitBatchForScheme` costs 47,045 gas at
N=10, 47,057 at N=50, and 47,033 at N=100 (p50 from `gas_table.csv`);
`verifyAndRecordForScheme`, the on-demand inclusion check, costs 31,080 /
33,700 / 34,950 gas at N=10 / 50 / 100. With the paper's V3 convention,
`effective_gas = (g_verify + g_settle)/N`, this is 819.83 gas per payment at
N=100 for ML-DSA-65. The commit transaction calldata is 132 B and the inclusion
proof is 324 / 388 / 420 B at N=10 / 50 / 100, all far below any EIP-7623 floor
regime (`floor_binds = false`; the floor is a few hundred gas). At N=500 and
N=1000 the sensitivity artifact extrapolates linearly in Merkle depth (depth 9
and 10 give a batch total of 84,555 and 85,841 gas for ML-DSA-65;
`gas_basis_status = modeled_extrapolation_from_measured_N10_50_100`; Section
5.4.1). Off-chain signature verification is performed by the facilitator before
batching with a verified PQC implementation; its on-chain cost is what
Algorithm 2 prices.

**Security property (informal).** *Optimistic consistency*: if every leaf in a
batch is valid and the batch is not challenged during χ, then finalising the
batch does not violate double-spend (nullifier rule) and each leaf corresponds
to exactly one client-authorised payment (the leaf binds `msgDigest_i` and
`sigHash_i`). The argument relies on T-HASH, T-PQSIG, T-LIVENESS and T-BOND; it
is an informal property statement, not a mechanised proof.

### 2.8 Algorithm 2 — On-demand single-leaf PQC dispute

```
Algorithm 2  Challenge(e, i, P_i, sigma_i, pk_i, pi_i)
Input : epoch e, leaf index i, leaf preimage P_i = (nonce, from, to, token, value,
        validAfter, validBefore, schemeId, pkHash, msgDigest, sigHash),
        signature sigma_i, public key pk_i, Merkle proof pi_i (depth d = ceil(log2 n))
Output: batch rejected (fraud proven) and bond slashed, or challenge rejected

 1. require batches[e].status == Open
 2. require block.number <= batches[e].submittedAt + chi          // inside challenge window
 3. require MerkleVerify(batches[e].root, LeafHash(e, P_i), i, pi_i)
        && H(pk_i) == P_i.pkHash && H(sigma_i) == P_i.sigHash     // inclusion binding
 4. require !spent[nullifier(P_i)]                                 // replay guard
 5. g = gasleft(); ok = Verify_{schemeId}(pk_i, P_i.msgDigest, sigma_i)
    g_used = g - gasleft()                                         // bounded verifier call
 6. if ok == false:                                                // fraud proven
        batches[e].status = Rejected
        slash(batches[e].committer, B)                             // economic assumption T-BOND
        reward(msg.sender, challenger_reward); emit FraudProven(e, i)
    else: forfeit(msg.sender, challenge_deposit)                  // invalid challenge

 7. function challengeAvailability(e, i, P_i, pi_i):
        if LeafHash(e, P_i) is in the root and the committer fails to answer with
        (sigma_i, pk_i) within the availability window chi_DA:
        reject batch; slash bond                                    // data-availability rule
```

The availability rule (step 7) closes the withholding attack: a committer that
posts a root but hides the leaf preimages so that no watcher can build a
challenge fails the availability challenge and loses the bond.

### 2.9 The ML-DSA-65 challenge-gas paradox

`measured` (local Anvil 1.10.1, Prague hard fork, block gas limit 100,000,000;
Sections 5.3.2–5.3.3): the ML-DSA-65 verification transaction consumes
31,319,143 gas, compared with 26,993 gas for ECDSA, 3,935,714 for Falcon-512
and 8,384,643 for ML-DSA-44. It exceeds the EIP-7825 cap of 16,777,216 gas by
1.87× and the 30,000,000-gas block limit by 1.04×, and fits only a
36,000,000-gas block (87% of it). The block-limit probes confirm the boundary:
a 30M-gas node refuses a gas limit above the block limit and runs out of gas at
29,900,000; a 36M-gas node succeeds at 31,319,143; an Osaka node with the
EIP-7825 cap enabled runs out of gas at 16,777,216 and refuses 16,777,217
(Table 19).

Consequence for Algorithm 2: on a 30M-gas block (or under EIP-7825 anywhere),
a single-transaction fraud proof for an ML-DSA-65 leaf is impossible. An
optimistic commitment over ML-DSA-65 leaves would therefore be *unrefutable
on-chain*: the batch could be finalised with invalid signatures, turning an
"optimistic" architecture into a trusted-facilitator architecture. This is the
challenge-gas paradox, and it is a structural property of the measured verifier
rather than an implementation detail: even the `gasleft` delta alone
(31,050,059 gas) exceeds both limits.

Three design options follow, and the protocol must choose one explicitly:

1. **Challengeable-pool restriction (recommended default).** Only schemes
   whose verification fits a bounded transaction are admitted to the
   challengeable commitment pool: Falcon-512 (3,935,714-gas transaction; 23%
   of the EIP-7825 cap) and ML-DSA-44 (8,384,643 gas; 50% of the cap).
   ML-DSA-65 authorizations must either (i) settle through the direct V1-tx
   path where a block gas limit of at least 32M applies and no EIP-7825 cap is
   active, or (ii) be accompanied by a Falcon-512/ML-DSA-44 dispute-bond
   signature over the same leaf, i.e. a challengeable inner scheme that proves
   the commitment (the hybrid construction already measured in this paper:
   wire calldata 5,732 B; modeled transaction 31,189,500 gas; Table 18). The
   batch's `allowedScheme` whitelist enforces the rule by contract.
2. **Interactive verification game (bisection).** Treat the verifier as a
   deterministic computation with a hash-committed execution trace; challenger
   and committer alternate single-step challenges in O(log T) rounds. The
   total gas is comparable to one full verification (about 31M) but spread
   over several transactions and blocks. This requires a step-decomposable
   verifier that exposes its NTT and hash rounds as checked steps; the
   vendored verifier does not, so this is stated as a design option (Section
   8, item 12) rather than a measured result.
3. **Split multi-transaction state-machine verification.** Store intermediate
   verifier state on-chain between transactions (pre-processing, NTT and
   expansion, polynomial checks), each step within the block gas limit. The
   total gas is at least 31.3M plus state-write overhead, and the challenge
   window spans multiple blocks; SSTORE costs make it economically comparable
   to the interactive game.

**Challenge-cost economics (`modeled`, stated assumptions).** At the base
scenario (0.01 gwei, ETH $3,000) a 31.3M-gas ML-DSA-65 challenge costs about
$0.94 (8.38M-gas ML-DSA-44 about $0.25; 3.94M-gas Falcon-512 about $0.12). At
30 gwei and ETH $3,000 the same ML-DSA-65 challenge costs about $2,819
(ML-DSA-44 about $755; Falcon-512 about $354), which exceeds the value of a
typical N=100 batch (100 × $0.10 = $10). Bond sizing (B ≥ challenge cost +
reward) must therefore be denominated against the worst-case challenge gas
price, not the base scenario. At 30 gwei a 31M-gas challenge is already
economically irrational for micro-payments even before the block-limit
problem, which reinforces option 1. These dollar figures are scenario
arithmetic, not a market observation.

**Challenge transaction cost with EIP-7623.** For a challenge over a
challengeable scheme (Falcon-512 or ML-DSA-44), the transaction carries the
leaf preimage (about 200 B), a Merkle proof (at most 7 × 32 = 224 B at N=100),
and signature plus public-key data. For ML-DSA-44 the measured verification
transaction has 2,756 B of input, 10,172 tokens, an EIP-7623 floor of 101,720
gas and 8,322,955 gas of execution: the floor does not bind (99.3% of the
total is execution). A fraud proof therefore costs verifier gas, not the
calldata floor, and no EIP-7623 change rescues the paradox.

### 2.10 Scenario analysis

(a) *Malicious facilitator.* Withholding or censorship: the facilitator accepts
the client's payment but omits the leaf from R_e. The client or merchant can
submit the leaf in the next epoch directly, because root submission is
permissionless (Algorithm 1 allows any committer); if the facilitator has
already taken the fee, the loss is bounded by the fee and the payment fails to
settle. Equivocation: the merchant is shown "included" while the committed root
omits the leaf; the merchant must check the inclusion proof against the
on-chain `batches[e].root` and wait χ blocks of finality before irreversible
delivery. Invalid leaf: a watcher opens the leaf and calls Algorithm 2; the
verifier returns false, the batch is rejected and the bond slashed
(`enforced_by_contract`, provided the scheme fits the gas bound; Section 2.9).
Front-running or re-ordering nonces: the leaf binds `nonce` and `epoch`, and the
`spent` nullifier set rejects a repeated `(token, from, nonce)`
(`enforced_by_contract`).

(b) *Facilitator offline.* Settlement does not require the facilitator to be
live: `commitBatch` is permissionless, any account may submit the same
canonical root during the epoch grace period, and after the grace period the
client may submit a single-leaf commitment (V2 path, `measured` 46,097 gas). An
offline facilitator therefore causes liquidity or latency, not loss of funds.

(c) *Client replays an authorization.* Replay is blocked at three levels, each
bound into the leaf preimage and therefore into R_e: the `DOMAIN_SEPARATOR =
H(TYPEHASH ‖ chainId ‖ verifyingContract ‖ version)` prevents cross-chain and
cross-contract replay; `epoch` and `nonce` prevent cross-epoch replay, with
`spent[nullifier]` where `nullifier = H(DOMAIN_SEPARATOR ‖ token ‖ from ‖
nonce)`; and `validAfter ≤ block.timestamp ≤ validBefore` bounds temporal
replay, a short window also capping the HNDL exposure.

(d) *Network drops or mutates payloads.* Integrity is end-to-end: the signature
covers M(A), which covers amounts, nonce and domain. A dropped payload causes an
HTTP retry or body-transport fallback (`measured`: ML-DSA-65 body 1,000/1,000
success), not a silent failure; a mutated payload fails verification. The only
real network threat is availability under a lossy link, which the transport
studies [25, 26] and the measured body path address; it is not a safety
violation.

(e) *Quantum adversary emerges (HNDL window).* Two horizons are separated. For
the signature horizon, today's ECDSA-signed x402 authorizations are
harvestable now and forgeable once a CRQC exists; if `validBefore` is
long-lived or nonces are predictable, a post-quantum adversary can forge an
ECDSA authorization inside its validity window. Mitigation: a short
`validBefore` (a few minutes at most), `DOMAIN_SEPARATOR`/`chainId`/`epoch`
binding, nullifier tracking, and migrating the signing key to a PQC scheme
(pure ML-DSA/Falcon, or hybrid during the transition). For the confidentiality
horizon, the signature layer does not solve the confidentiality of recorded
payloads; that requires KEM-based re-wrapping (AES-256 body with ML-KEM key
encapsulation, FIPS 203 [21]) and is explicitly `out_of_scope` here.

### 2.11 Attack–defence matrix

Table 7 maps twelve attack vectors to their defence and to the enforcement
class that makes the defence credible. **`enforced_by_contract`** means a
contract check makes the attack revert; **`economic_assumption`** means
deterrence relies on bond, slashing or cost (a stated assumption);
**`out_of_scope`** means the vector lies outside this protocol's guarantee and
is explicitly excluded.

**Table 7.** Attack–defence matrix for the commitment-based PQC x402 protocol.

| # | Attack vector | Threat description | Defence | Enforcement class | Residual risk / limitation |
|---|---|---|---|---|---|
| 1 | Double-spend | Same authorization settled twice (same epoch or replay) | Leaf binds `nonce`; `nullifier = H(DOMAIN_SEPARATOR ‖ token ‖ from ‖ nonce)` in `spent`; optimistic finalisation rejects repeated nullifiers | `enforced_by_contract` | Nullifier storage for large N must be aggregated (e.g. per-batch nonce root) to keep V3 O(1); open measurement |
| 2 | Replay | Cross-chain, cross-contract, cross-epoch or expired replay | `DOMAIN_SEPARATOR` (chainId, verifyingContract, version); `epoch`; `validAfter`/`validBefore`; `schemeId` and `pkHash` binding | `enforced_by_contract` | `validBefore` window still caps exposure to a quantum forger |
| 3 | Facilitator equivocation | Merchant shown an inclusion receipt that the committed root omits (or vice versa) | Merchant verifies the inclusion proof against on-chain `batches[e].root`; dispute via Algorithm 2 within χ; bond slashing | `enforced_by_contract` (challenge) + `economic_assumption` (bond) | A merchant that serves before finality is outside the guarantee |
| 4 | Data-availability withholding | Committer posts a root but hides leaf preimages so nobody can build a challenge | Availability challenge (`challengeAvailability`); failure to answer within χ_DA rejects the batch and slashes the bond; body transport or a DA layer as storage | `enforced_by_contract` (window) + `economic_assumption` (bond) | Needs at least one honest watcher (T-LIVENESS) and a DA layer not measured here |
| 5 | Griefing / payload DoS | Oversized headers or signatures exhaust proxy and server resources; batch spam pushes challenge cost onto watchers | Header limit plus body fallback (`measured`: 0/1,000 header → 1,000/1,000 body); pre-validation before signature verification; `MAX_LEAVES_PER_ROOT`; minimum bond; per-epoch rate limit; challenge deposit | `economic_assumption` + `enforced_by_contract` (limits) | Challenge-gas griefing remains when challenge cost is much larger than the bond (Section 2.9) |
| 6 | Invalid leaf / forged PQC signature | Facilitator commits a leaf whose signature does not verify (or a quantum forgery) | Algorithm 2 single-leaf challenge: on-chain `Verify_scheme` for Falcon-512 / ML-DSA-44 (fits the cap); ML-DSA-65 requires the restricted pool or bisection/split verification | `enforced_by_contract` (Falcon-512, ML-DSA-44); `out_of_scope` for single-transaction ML-DSA-65 challenge (gas paradox) | An ML-DSA-65 leaf cannot be refuted in one transaction at the 30M block limit or the EIP-7825 cap (measured) |
| 7 | Key rotation / downgrade | Rollback to ECDSA (downgrade), stale key reuse, algorithm confusion | `allowedScheme` whitelist; `pkHash` and key version bound in the leaf; `DOMAIN_SEPARATOR` version field | `enforced_by_contract` (whitelist and binding) + governance `out_of_scope` | Policy governance of the whitelist is out of scope |
| 8 | HNDL (harvest-now-decrypt-later) | Recorded ECDSA authorizations forged after a CRQC; recorded payloads decrypted later | Short `validBefore`; epoch and domain binding; migrate signing keys to PQC (hybrid during the transition); confidentiality needs ML-KEM re-wrapping | `economic_assumption` (short window) + `out_of_scope` (confidentiality, ML-KEM re-wrapping [21]) | The signature layer cannot provide confidentiality |
| 9 | Challenge-cost griefing | A malicious challenger spams challenges when the deposit is below the verification gas | Challenge deposit equal to the expected verification gas (per scheme) plus a fee; an incorrect challenge forfeits the deposit | `economic_assumption` | At L1 congestion (30 gwei) challenge cost is about $354–$2,819 (modeled) |
| 10 | Network payload drop | Packet loss or a proxy 400/431 drop removes the payment proof | Idempotent retry; body transport; client retry; fallback path | `out_of_scope` (transport reliability) | Latency only, no safety break; measured body/fallback success 1,000/1,000 |
| 11 | Facilitator offline / censorship | Facilitator not available to include the payment | Permissionless `commitBatch` after the grace period; client single-leaf V2 fallback (46,097 gas, `measured`) | `enforced_by_contract` (permissionless path) + liveness assumption | Service delay |
| 12 | Merchant accepts unfinalised | Merchant serves the resource on a non-finalised receipt and the batch is later rejected | Finality wait of χ blocks or inclusion-proof check against the on-chain root | `economic_assumption` | Application policy |

### 2.12 Scope boundary with the companion repository

The author maintains a companion repository,
`leeyonsei78/open_x402_insurance_guard`, whose `MockUSDC` and
`InsuranceSettlement` contracts are reused as the local testbed here. The two
works answer different questions and are separate contributions. The companion
asks whether a payment is legitimate under insurance business state (lapsed
contract, duplicate claim, waiting period or exclusion, cumulative limit),
through a deterministic business-state policy gate (measured block rate 0% →
100%, false-positive rate 0%, gate p95 30 µs). This paper asks what breaks when
the x402 authorization signature changes from ECDSA-secp256k1 to a post-quantum
scheme, and what that costs. The adversary axes also differ: business-state
abuse and prompt injection in the companion, versus signature-suite transition,
off-chain verification trust, facilitator equivocation and griefing here. The
business-state policy gate is not claimed in this paper; the shared testbed
contracts are reused, not re-claimed.

> The business-state policy gate that validates whether an insurer should pay
> (lapsed-contract, duplicate-claim, waiting-period/exclusion and
> cumulative-limit predicates) is a separate contribution described in the
> companion repository `leeyonsei78/open_x402_insurance_guard` and is not
> claimed here. This paper measures the orthogonal problem of replacing the
> payment-authorization signature with post-quantum schemes in the same x402
> testbed, together with the resulting wire, gas and fee-to-value boundaries.

## 3. Cost model and transaction-gas accounting

### 3.1 On-chain cost model

The model uses the following definitions:

```text
cost_onchain = effective_gas * p_gas * 10^-9 * P_ETH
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

### 3.2 EIP-7623 calldata floor and EIP-7825 transaction-gas cap

From the Prague/Pectra upgrade onward (EIP-7623 [15]), for a transaction with
z zero bytes and nz non-zero bytes in calldata:

```text
tokens      = z + 4*nz
legacy_cost = 4*tokens = 4*z + 16*nz            (STANDARD_TOKEN_COST = 4)
floor_cost  = 10*tokens                         (TOTAL_COST_FLOOR_PER_TOKEN = 10)
tx.gasUsed  = 21,000 + max(legacy_cost + execution_gas, floor_cost)
```

The formula was re-applied to every measured transaction in the present study and
matches the Anvil receipt exactly (`formula_matches_receipt = true` for all
five measured rows; Section 5.3.2). For all direct-verification transactions
`floor_binds = false`, because execution gas exceeds 6·tokens by orders of
magnitude (ML-DSA-65: a floor of 331,300 gas against 31,165,623 gas of
execution). EIP-7623 therefore does not rescue the direct path; it governs
only the small commitment transactions. EIP-7825 [31] caps a single
transaction at 16,777,216 gas (2^24), and the 30,000,000 / 36,000,000 gas
block limits are the block-level constraint; all three were probed with the
measured ML-DSA-65 transaction (Section 5.3.3).

### 3.3 Evidence labels and sensitivity scenarios

Throughout this paper, `measured` denotes a value executed on this machine and
copied verbatim from a committed artifact in `paper/artifacts/`; `modeled`
denotes a value derived from a stated formula or constant; and `assumption`
denotes an input parameter chosen for a scenario and never presented as an
observation. The L1 scenarios convert batch gas to US dollars at 0.001, 0.01
and 0.1 gwei with ETH at $3,000 (the same low/base/high scenarios as
`economics.csv`). The L2 scenarios (Base, Optimism, Arbitrum) are explicit
linear models that combine an assumed L2 execution gas price (0.001 gwei for
Base and Optimism, 0.01 gwei for Arbitrum) with an assumed L1 data fee
(`4 * tokens_total * 0.01 gwei * data-fee scalar 1.0`, at an assumed ETH price
of $3,000). No L2 value is measured from a live chain; blob data availability
and compression are not modelled; and every scenario input is recorded in an
`_assumed` column of `l1_l2_eip7623_sensitivity.csv`.

## 4. Experimental method

### 4.1 Implementations and artifacts

The numerical evidence comes only from committed artifacts (Table 8).

**Table 8.** Artifact map: committed evidence artifacts and their generating paths.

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
| End-to-end tx gas decomposition | `paper/artifacts/pqc_gas_tx_decompose.csv` | `benchmarks/pqc_gas_tx_decompose.py` |
| Tx decomposition metadata, probes, assumptions | `paper/artifacts/pqc_gas_tx_decompose.json` | `benchmarks/pqc_gas_tx_decompose.py` |
| L1 and assumed-L2 sensitivity | `paper/artifacts/l1_l2_eip7623_sensitivity.csv` | `benchmarks/pqc_gas_tx_decompose.py` |
| Quantitative related-work comparison | `paper/artifacts/related_work_quantitative.csv` | `paper/scripts/related_work_quantitative.py` |
| x402 v1/v2 wire comparison (P1) | `paper/artifacts/x402_v2_wire_compare.csv` | `benchmarks/x402_v2_wire_compare.py` |
| Runtime header-threshold matrix (P1) | `paper/artifacts/multi_proxy_matrix.csv` | `benchmarks/multi_proxy_matrix.py` |
| Extended scheme size/latency and modeled calldata (P1) | `paper/artifacts/pqc_extended_schemes.csv` | `benchmarks/pqc_extended_schemes.py` |
| P1 protocol and run manifest | `paper/p1_experiment_protocol.md`; `paper/artifacts/p1_run_manifest.json` | committed protocol; appended by the P1 runners |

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
rows are summarised in Table 9.

**Table 9.** Measured wire footprint per signature scheme (v1 `X-PAYMENT` envelope).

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

Section 5.6 extends the size accounting to the serialized x402 v2 envelope
(`PAYMENT-REQUIRED`, `PAYMENT-SIGNATURE`, `PAYMENT-RESPONSE`), which adds an
accepted-requirements object to the payment message (`paper/artifacts/x402_v2_wire_compare.csv`;
n=100 signatures per scheme, 50 warm-up, seed 42). That comparison is a
serialized-byte measurement on synthetic envelopes with base64url encoding
without padding; its HPACK column is a local `hpack.Encoder` output over a fresh
connection context and is labelled separately. The P1 v1 totals in Section 5.6
sum the request and response header lines and use a slightly different fixture
from this table (for ML-DSA-44, the P1 `X-PAYMENT` line is 7,032 B plus a
257-B response line, against 7,033 B for the single header in Table 9).

### 4.3 HTTP 402 experiment

Each HTTP combination used 1,000 requests. Table 10 reports the
transport-level p50 and p95; the full artifact additionally records means,
standard deviations, Wilson intervals, byte counts, and fallback counts.

**Table 10.** In-process HTTP 402 transport results (1,000 requests per row).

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
final fallback status (Table 11).

**Table 11.** Live-server replication of the HTTP 402 experiment.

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

The M1 microbenchmark results are reproduced in Table 12. Each row has 1,000
observations; values are copied without rounding from
`paper/artifacts/microbench.csv`.

**Table 12.** M1 microbenchmark latency per scheme and operation (1,000 observations per row).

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
combined with the Python timings above (Table 13).

**Table 13.** Matched C-native benchmark (OpenSSL and liboqs C API, 1,000 observations per row).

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

### 4.5 Transaction-level gas decomposition and block-limit probes

`benchmarks/pqc_gas_tx_decompose.py` measures the complete verifier transaction
rather than the inlined `gasleft` delta. With Foundry 1.10.1 available, the
script starts a local `anvil --hardfork prague` node (chain id 31337, block gas
limit 100,000,000), deploys `TxGasHarness.sol` together with the vendored ZKNOX
ML-DSA-44, ZKNOX Falcon-512 and VeriPQ ML-DSA-65 verifiers and an
`ECDSAVerifier`, signs one transaction per scheme with an Anvil development key
(never a real key) and reads the receipt. Execution gas is implied as
`receipt.gasUsed - 21,000 - 4 * tokens`, the EIP-7623 formula is re-applied as
a consistency check (`formula_matches_receipt`), and the zero and non-zero byte
counts of the submitted input are recorded. ML-DSA-44 is verified through the
ZKNOX 4-argument overload, whose public key is an SSTORE2 pointer registered by
a separate one-time `setKey` transaction (recorded as its own row); Falcon-512
uses the measured 4-argument overload; and ML-DSA-65 carries the committed KAT
vector-0 message (2,793 B) and context (183 B). The script also writes modeled
wire-calldata rows for all five schemes from `size_table.csv` (zero-byte count
= uniform expectation `round(bytes/256)`; execution gas = the committed KAT
`gasleft` delta; the hybrid is modeled as the sum of the measured ecrecover
and ML-DSA-65 components, because no hybrid Solidity verifier exists in the
repository).

Three block-limit probes use fresh nodes: a 30,000,000-gas Prague node, a
36,000,000-gas Prague node, and an Osaka node with `--enable-tx-gas-limit`
(EIP-7825, cap 16,777,216 gas). Each probe submits the same ML-DSA-65
verification transaction and records whether the node refuses it, it runs out
of gas, or it succeeds. The sensitivity artifact is produced by the same
script: L1 scenarios price measured or modeled batch gas at the three scenario
gas prices; L2 scenarios add the assumed linear data fee described in Section
3.3. All inputs (gas prices, ETH price, data-fee scalar, zero-byte expectation,
extrapolation labels) are recorded in `pqc_gas_tx_decompose.json`.

### 4.6 P1 performance-matrix measurements

The P1 additions follow a committed protocol (`paper/p1_experiment_protocol.md`,
protocol ID `P1-performance-matrix/v1.0`; the protocol SHA-256 and each run's
commit, host, parameters and status are recorded in
`paper/artifacts/p1_run_manifest.json`) and ran on the same Windows 11 host
(`Windows-11-10.0.26300-SP0`, Python 3.13.3, Foundry/Anvil 1.10.1). Three
experiments are reported in Section 5.6.

- **Wire (P1-W):** `benchmarks/x402_v2_wire_compare.py` serializes the x402 v1
  (`X-PAYMENT`, `X-PAYMENT-RESPONSE`) and v2 (`PAYMENT-REQUIRED`,
  `PAYMENT-SIGNATURE`, `PAYMENT-RESPONSE`) envelopes for each scheme from 50
  warm-up and 100 retained signatures (seed 42). It records the
  base64url-without-padding value lengths, HTTP/1.1 header-line lengths
  (`Header-Name: value` plus CRLF), the 8,192-B exceedance flags (whole
  envelope and each line separately), the equivalent JSON body total
  (`modeled_from_measured_json`) and the local HPACK encoder length (fresh
  connection context per sample).
- **Runtime header thresholds (P1-H):** `benchmarks/multi_proxy_matrix.py`
  starts each installed local runtime on loopback (`127.0.0.1`), sends a GET
  with an `X-PAYLOAD` header sized by exponential search followed by binary
  search (maximum probe 1,048,576 payload bytes), and records the configuration
  limit obtained by runtime introspection alongside the last successful and
  first failing header sizes and the captured failure response (status line and
  SHA-256). A runtime that cannot be started is recorded as `not_run` with the
  raw reason; no estimate replaces a missing measurement. For FastAPI/Uvicorn
  the introspected h11 default is kept in a separate configuration column from
  the observed probe outcome.
- **Extended schemes (P1-S):** `benchmarks/pqc_extended_schemes.py` measures
  ML-DSA-87 and SLH-DSA-SHA2-128s/128f through native `pqcrypto` bindings
  (50 warm-up, n=100 per operation, seed 42), recording public-key and signature
  sizes and keygen/sign/verify mean, standard deviation, p50 and p95, with 100
  successful verifications per scheme. Its EIP-7623 column is a `modeled`
  calldata-only lower bound computed from the measured signature and public
  key padded to ABI words inside a fixed-shape calldata fixture (4-byte
  selector, ten 32-byte head words, padded bytes): execution gas is assumed
  zero, so the value is not verifier gas or a transaction receipt.

The manifest retains earlier exploratory entries flagged `artifact_current:
false`; the manuscript uses only the artifacts whose manifest entries are
flagged current. The legacy manifest is append-only and was not rewritten.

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

Section 5.6 extends the transport picture to the serialized x402 v2 envelope
and to runtime-level limits. In v2 the three protocol header lines total 8,394 B
for ML-DSA-44 (from 7,289 B in v1) and cross the 8,192-B boundary, while
Falcon-512 remains within it at 4,520 B. The local runtime probes reject an
oversized header line at 16,351 B on Node.js v22.15.1 and at 65,537 B on
Python http.server with HTTP 431, and FastAPI/Uvicorn showed no failure up to
the 1,048,576-B probe ceiling.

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

Table 14 reports p50 gas and the p05–p95 interval from
`gas_table.csv`. For V1, both columns refer to the transaction recorded by the
proxy-workload experiment; they must not be read as actual PQC verification and
token-settlement gas.

**Table 14.** Gas boundary for the V0–V3 architectures (`gas_table.csv`; p50 [p05, p95]).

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
implementations, not a universal gas constant for ML-DSA or Falcon
(Table 15).

**Table 15.** Direct KAT verifier gas (gasleft delta inside the inlined verifier call).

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
configuration as the direct-gas table. The results are reported in Table 16.

**Table 16.** ML-DSA-65 valid-vector gas robustness (three valid KAT vectors).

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

### 5.3.2 Transaction-level gas decomposition under EIP-7623

Table 17 reports the five measured end-to-end transactions. Every receipt is
reproduced exactly by the EIP-7623 formula (`formula_matches_receipt = true`),
and the floor never binds: execution dominates every verifier transaction
(99.3% of the total for ML-DSA-44, 99.5% for ML-DSA-65). The measured receipts
agree with the inlined KAT `gasleft` measurements of Section 5.3.1 within
wrapper and calldata-to-memory overhead: ML-DSA-44 8,384,643 - (21,000 +
calldata) = 8,322,955 against a KAT gasleft delta of 8,330,558; ML-DSA-65
31,165,623 against 31,050,059 (about 115k difference from the wrapper and
copies of the 2,793-B message and 183-B context); Falcon-512 3,882,194 against
3,896,364.

**Table 17.** Measured end-to-end verifier transactions on local Anvil 1.10.1 (`--hardfork prague`, block gas limit 100,000,000, solc 0.8.24, optimizer 200); `measured` (`evidence_source = local_anvil_receipt`).

| Scheme | Transaction | Input B (zero/non-zero) | Tokens | EIP-7623 floor gas | Execution gas | Receipt gasUsed | Formula matches |
|---|---|---|---:|---:|---:|---:|---|
| ECDSA-secp256k1 | verify (`ecrecover`) | 164 (43 / 121) | 527 | 5,270 | 3,885 | 26,993 | true |
| ML-DSA-44 | verify (ZKNOX 4-arg, SSTORE2 pk pointer) | 2,756 (284 / 2,472) | 10,172 | 101,720 | 8,322,955 | 8,384,643 | true |
| ML-DSA-44 | one-time `setKey` (22,400-B expanded pk upload) | 22,468 (7,030 / 15,438) | 68,782 | 687,820 | 4,631,535 | 4,927,663 | true |
| ML-DSA-65 | verify (VeriPQ, KAT vector 0) | 8,548 (354 / 8,194) | 33,130 | 331,300 | 31,165,623 | 31,319,143 | true |
| Falcon-512 | verify (ZKNOX 4-arg) | 2,436 (538 / 1,898) | 8,130 | 81,300 | 3,882,194 | 3,935,714 | true |

Table 18 gives the modeled wire-calldata rows for payment-shaped calldata
(calldata bytes from `size_table.csv`; zero bytes = uniform expectation). The
ML-DSA-65 wire row (31,160,459 gas) and the hybrid (31,189,500 gas) inherit
the block-limit and EIP-7825 flags of Table 19; the measured ML-DSA-65
transaction is larger than its wire row because it carries the 2,793-B KAT
message and 183-B context.

**Table 18.** Modeled wire-calldata verification transactions under EIP-7623 (`modeled`; execution gas from the KAT gasleft delta, hybrid = measured ecrecover + VeriPQ ML-DSA-65).

| Scheme | Calldata B | Execution gas (source) | Modeled tx gas (EIP-7623) | Exceeds EIP-7825 cap | Exceeds 30M block | Exceeds 36M block |
|---|---:|---|---:|---|---|---|
| ECDSA-secp256k1 | 292 | 26,993 (V0 verify, measured) | 52,653 | false | false | false |
| ML-DSA-44 | 4,068 | 8,330,558 (KAT, measured) | 8,416,454 | false | false | false |
| ML-DSA-65 | 5,604 | 31,050,059 (KAT, measured) | 31,160,459 | true | true | false |
| Falcon-512 | 1,924 | 3,896,364 (KAT, measured) | 3,948,052 | false | false | false |
| Hybrid | 5,732 | 31,077,052 (modeled sum) | 31,189,500 | true | true | false |

### 5.3.3 Block-limit and EIP-7825 transaction-cap probes

To test whether the measured ML-DSA-65 transaction could be submitted under
real block and transaction limits, three fresh nodes were probed with the same
transaction (Table 19). Relative to the 16,777,216-gas EIP-7825 cap, the
measured transactions use 0.2% (ECDSA), 23% (Falcon-512), 50% (ML-DSA-44) and
187% (ML-DSA-65); relative to a 30M-gas block they use 0.1%, 13%, 28% and 104%,
and relative to a 36M-gas block 0.1%, 11%, 23% and 87%. ML-DSA-44 and
Falcon-512 fit both the cap and the 30M block; ML-DSA-65 fits neither and
needs a block of at least about 32M without an EIP-7825 cap.

**Table 19.** Block-limit and EIP-7825 transaction-cap probes of the measured ML-DSA-65 verification transaction.

| Probe node | Block gas limit | Hardfork / rule | Gas requested | Outcome | Receipt gasUsed |
|---|---:|---|---:|---|---:|
| Prague node, 30M block | 30,000,000 | Prague | 29,900,000 | out of gas (status 0) | 29,900,000 |
| Prague node, 36M block | 36,000,000 | Prague | 35,900,000 | success | 31,319,143 |
| Osaka node, EIP-7825 enabled | 100,000,000 | Osaka; tx gas cap 16,777,216 | 16,777,216 | out of gas (status 0) | 16,777,216 |

In each probe a transaction whose gas limit exceeds the block limit is refused
by the node (`intrinsic gas too high -- tx.gas_limit > env.block.gas_limit`);
an EIP-7825 request for 16,777,217 gas is likewise refused (`tx.gas_limit >
resolved tx gas limit cap`). The boundary is a property of the EVM rules, not
of the node software: on any chain that enforces the 30M block limit or the
EIP-7825 cap, the measured ML-DSA-65 verifier cannot execute as one
transaction. Section 2.9 develops the protocol consequence.

### 5.3.4 Comparison with Sie (2026) and other PQC gas studies

Sie [40] is the closest external comparison, but it measures a different
application boundary: IoT data authentication and Merkle-root anchoring rather
than x402 authorization and settlement. The Sie rows appear in Table 3: ML-DSA-44 1,192,929 gas (optimized branch, KAT) and 8,128,360 gas (main
branch); Falcon-512 4,818,843 gas (NIST-compliant Solidity) and 1,547,336
gas (EVM-friendly variant); and an EIP-8355 precompile assumption of 112,490
gas (8.7× ECDSA).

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
`P_ETH=$3,000`. For a `$0.10` payment, the measured and modeled rows are
given in Table 20.

**Table 20.** Base economics scenario (`p_gas` = 0.01 gwei, `P_ETH` = $3,000, $0.10 payment).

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
`$0.10` payment, its rows are given in Table 21.

**Table 21.** Modeled direct-verifier economics arm (V1-direct: measured KAT verifier plus measured settlement tail).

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
modelled path whose SVR is at most `phi=0.01` (Table 22).

**Table 22.** Break-even batch size N by payment value (phi = 0.01, base scenario).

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

### 5.4.1 L1 gas-price and assumed-L2 sensitivity

Table 23 varies the fee environment for the measured V3 commitment batch at
N=100 for ML-DSA-65 (819.83 gas per payment) and Table 24 for the measured
V1-tx direct-verification transaction (31,319,143 gas). On Ethereum L1 at the
base gas price (0.01 gwei, ETH $3,000) the V3 batch reaches SVR 0.246% at a
$0.01 payment and 0.0246% at $0.10. At the low price (0.001 gwei) these fall
by a factor of ten to 0.0246% and 0.00246%; at the high price (0.1 gwei) they
rise to 2.46% and 0.246% (the $0.01 row then misses the 1% target). The
assumed L2 scenarios shift the cost from execution gas toward an L1 data fee:
Base and Optimism (assumed L2 gas price 0.001 gwei, L1 data fee 0.01 gwei,
scalar 1.0) give SVR 0.051% at $0.01 and 0.0051% at $0.10; Arbitrum (assumed
0.01 gwei L2 gas price) gives 0.272% and 0.0272%. None of these L2 figures is
a measurement; they are scenario arithmetic on explicitly `_assumed` inputs
(Section 3.3).

**Table 23.** Fee-to-value ratio (SVR) of the V3 commitment batch at N = 100 (ML-DSA-65, 819.83 gas per payment) across L1 gas-price scenarios and assumed L2 environments.

| Environment | Assumed gas-price inputs | Total cost at $0.01 (USD) | SVR at $0.01 | SVR at $0.10 | SVR at $1.00 |
|---|---|---:|---:|---:|---:|
| Ethereum L1, low (measured gas) | L1 0.001 gwei; ETH $3,000 | 0.000245949 | 0.00024595 (0.0246%) | 0.00002459 | 0.00000246 |
| Ethereum L1, base (measured gas) | L1 0.01 gwei; ETH $3,000 | 0.00245949 | 0.00245949 (0.246%) | 0.00024595 | 0.00002459 |
| Ethereum L1, high (measured gas) | L1 0.1 gwei; ETH $3,000 | 0.0245949 | 0.0245949 (2.459%) | 0.00245949 | 0.00024595 |
| Base (assumed) | L2 0.001 gwei; L1 data 0.01 gwei, scalar 1.0 | 0.000510189 | 0.00051019 (0.051%) | 0.00005102 | 0.00000510 |
| Optimism (assumed) | L2 0.001 gwei; L1 data 0.01 gwei, scalar 1.0 | 0.000510189 | 0.00051019 (0.051%) | 0.00005102 | 0.00000510 |
| Arbitrum (assumed) | L2 0.01 gwei; L1 data 0.01 gwei, scalar 1.0 | 0.00272373 | 0.00272373 (0.272%) | 0.00027237 | 0.00002724 |

Batch gas rises only slowly with N: the effective gas per payment at $0.01 is
7,812.5 at N=10 (measured), 1,615.14 at N=50 (measured), 819.83 at N=100
(measured), 169.11 at N=500 and 85.841 at N=1000 (both
`modeled_extrapolation_from_measured_N10_50_100`; batch totals 78,125 / 80,757
/ 81,983 / 84,555 / 85,841 gas), so the SVR at $0.01 falls from 2.34% (N=10)
to 0.246% (N=100) and 0.026% (N=1000) at the base L1 price.

Direct verification is not rescued by an L2 (Table 24). At the assumed Base
parameters the ML-DSA-65 V1-tx transaction still has SVR 0.979 at a $0.10
payment (fee $0.0979), against 9.40 on L1 base; ML-DSA-44 gives 2.52 on L1
base and 0.264 on Base; Falcon-512 gives 1.18 on L1 base and 0.128 on Base.
Batching therefore remains necessary at micro-payment values in every scenario
tested.

**Table 24.** Fee-to-value ratio (SVR) of direct verification (V1-tx, measured transaction gas) at a $0.10 payment across L1 scenarios and assumed L2 environments.

| Scheme | Effective gas | L1 low (0.001 gwei) | L1 base (0.01 gwei) | L1 high (0.1 gwei) | Base (assumed) | Optimism (assumed) | Arbitrum (assumed) |
|---|---:|---:|---:|---:|---:|---:|---:|
| ML-DSA-44 | 8,384,643 | 0.252 | 2.515 | 25.154 | 0.264 | 0.264 | 2.528 |
| ML-DSA-65 | 31,319,143 | 0.940 | 9.396 | 93.957 | 0.979 | 0.979 | 9.435 |
| Falcon-512 | 3,935,714 | 0.118 | 1.181 | 11.807 | 0.128 | 0.128 | 1.190 |

L2 columns are `_assumed` linear scenarios (L2 execution gas price 0.001 gwei
for Base and Optimism, 0.01 gwei for Arbitrum; L1 data fee 0.01 gwei, scalar
1.0; ETH $3,000); they are not measurements.

### 5.5 V4 is a counterfactual sensitivity analysis

The V4 artifact is explicitly labelled `assumption_not_measurement`. At the
base model parameters and `phi=0.01`, its `$0.01` rows are listed in Table 25.

**Table 25.** V4 counterfactual precompile sensitivity (`assumption_not_measurement`).

| Assumed precompile gas | Cost USD | SVR | Break-even USD |
|---:|---:|---:|---:|
| 3,000 | 9e-05 | 0.009 | 0.009 |
| 10,000 | 0.0003 | 0.03 | 0.03 |
| 100,000 | 0.003 | 0.3 | 0.3 |
| 1,000,000 | 0.03 | 3 | 3 |

These values answer a sensitivity question only: what would the economics
look like if a precompile had the assumed cost? No V4 transaction was
measured, and none of these rows is evidence that an EVM precompile exists.

### 5.6 x402 v2 envelope, runtime header thresholds, and extended schemes (P1)

This subsection reports the P1 performance matrix. The three arms are labelled
separately: the v1/v2 envelope sizes and the runtime thresholds are `measured`,
the body-size comparison is `modeled_from_measured_json`, and the EIP-7623 gas
for the extended schemes is a `modeled` calldata-only lower bound.

**x402 v1 → v2 envelope.** Table 26 reports the measured serialized header
sizes for both transport versions. The v2 envelope is larger than v1 for every
scheme: adding the accepted-requirements object (`PAYMENT-REQUIRED`, 582–594 B)
and repeating the accepted terms inside `PAYMENT-SIGNATURE` makes the three v2
protocol header lines total 1,101–1,113 B more than the two v1 lines (ECDSA
836 → 1,949 B; ML-DSA-44 7,289 → 8,394 B; ML-DSA-65 10,006 → 11,111 B;
Falcon-512 3,414 → 4,520 B; hybrid 10,177 → 11,278 B).

**Table 26.** Measured x402 v1/v2 serialized protocol header sizes per scheme (P1-W; n=100 signatures, 50 warm-up, seed 42; `measured`).

| Scheme | v1 request line B | v1 total B | v1 HPACK B | v2 signature line B | v2 total B | v2 HPACK B | v1 total > 8,192 | v2 total > 8,192 |
|---|---:|---:|---:|---:|---:|---:|---|---|
| ECDSA-secp256k1 | 579 | 836 | 696 | 1,099 | 1,949 | 1,585 | false | false |
| ML-DSA-44 | 7,032 | 7,289 | 5,953 | 7,552 | 8,394 | 6,858 | false | true |
| ML-DSA-65 | 9,749 | 10,006 | 8,172 | 10,269 | 11,111 | 9,069 | true | true |
| Falcon-512 | 3,157 | 3,414 | 2,793 | 3,677 | 4,520 | 3,692 | false | false |
| Hybrid | 9,920 | 10,177 | 8,314 | 10,440 | 11,278 | 9,208 | true | true |

**Source:** `paper/artifacts/x402_v2_wire_compare.csv`. v1 total = `X-PAYMENT`
request line + `X-PAYMENT-RESPONSE` response line; v2 total =
`PAYMENT-REQUIRED` challenge line + `PAYMENT-SIGNATURE` request line +
`PAYMENT-RESPONSE` line; each line includes its name, value and CRLF framing.
The two exceedance columns are the artifact's `v1_over_8192` and `v2_over_8192`
flags (the summed total against 8,192 B); the per-line flags
`v1_payment_over_8192`, `v2_required_over_8192`, `v2_signature_over_8192` and
`v2_response_over_8192` are retained in the artifact. HPACK columns are local
`hpack.Encoder` output over a fresh connection context per sample. p95 equals
the p50 value except Falcon-512 (v1 3,420 B; v2 4,526 B). The JSON-body
comparison (`body_protocol_json_total_bytes`, `modeled_from_measured_json`) is
600 / 5,440 / 7,478 / 2,535 / 7,606 B for v1 and 1,415 / 6,249 / 8,287 /
3,345 / 8,412 B for v2 in the scheme order of the table.

With the artifact's total comparison, ML-DSA-44 moves from below the 8,192-B
boundary in v1 (7,289 B) to above it in v2 (8,394 B). That flag is a property
of the summed three-line envelope: the v2 `PAYMENT-SIGNATURE` request line
alone is 7,552 B (below 8,192 B), so `v2_signature_over_8192` is false for
ML-DSA-44, whereas for ML-DSA-65 (10,269 B) and the hybrid (10,440 B) the
signature line itself exceeds the boundary. Only ECDSA (1,949 B) and Falcon-512
(4,520 B; p95 4,526 B) remain below the boundary in v2. Under the local HPACK
encoder the v2 block is 6,858 B for ML-DSA-44 (below 8,192 B), 9,069 B for
ML-DSA-65 and 9,208 B for the hybrid; HPACK is a connection-context-dependent
compression measurement, not a guaranteed wire limit.

**Runtime header thresholds.** Table 27 reports the local runtime probe. For
Node.js v22.15.1 the introspected `http.maxHeaderSize` is 16,384 B; the last
successful `X-PAYLOAD` request had a 16,350-B header line (16,388-B header
block) and the next payload size produced HTTP 431 `Request Header Fields Too
Large` (first failing header line 16,351 B; payload 16,389 B). For Python
http.server the introspected `http.client._MAXLINE` is 65,536 B; the last
successful header line was 65,536 B (block 65,574 B) and the first failure was
HTTP 431 `Line too long` at 65,537 B (payload 65,575 B). FastAPI/Uvicorn
(uvicorn 0.51.0, fastapi 0.115.6, Python 3.13.3) reports a 16,384-B limit from
the h11 0.16.0 default through `uvicorn.Config(None)`, yet the probe returned
`measured_no_failure`: the last successful header line was 1,048,589 B and no
400, 413, 431 or connection failure was observed within the 1,048,576-B
maximum payload probe. The configuration value and the observed outcome are
therefore kept in separate columns and are not equated. The five unavailable
runtimes — Go net/http, Nginx, Apache httpd, HAProxy and Envoy — are recorded
as `not_run` with the reason `runtime executable/module unavailable`, and no
value is estimated for them. The Dockerized Nginx 1.27 configured-limit
experiment in Section 4.3.2 remains a separate result and is not pooled with
these rows.

**Table 27.** Local HTTP runtime header-size thresholds (P1-H; `measured`, `measured_no_failure`, configuration and `not_run` rows as labelled).

| Runtime | Kind | Runtime version | Configuration limit B (source) | Status | Last success header line / block B | First failure header line B | Failure status and response line |
|---|---|---|---|---|---:|---:|---|
| FastAPI/Uvicorn | runtime | uvicorn 0.51.0; fastapi 0.115.6; Python 3.13.3 | 16,384 (uvicorn Config(None) → h11 0.16.0 default) | measured_no_failure | 1,048,589 / 1,048,627 | — | no 400/413/431 or connection failure within 1,048,576 B |
| Node.js http | runtime | v22.15.1 | 16,384 (`http.maxHeaderSize` introspection) | measured | 16,350 / 16,388 | 16,351 | HTTP 431 `Request Header Fields Too Large` |
| Python http.server | runtime | Python 3.13.3 | 65,536 (`http.client._MAXLINE` introspection) | measured | 65,536 / 65,574 | 65,537 | HTTP 431 `Line too long` |
| Go net/http | runtime | — | — | not_run | — | — | `runtime executable/module unavailable: go` |
| Nginx | proxy | — | — | not_run | — | — | `runtime executable/module unavailable: nginx` |
| Apache httpd | proxy | — | — | not_run | — | — | `runtime executable/module unavailable: httpd` |
| HAProxy | proxy | — | — | not_run | — | — | `runtime executable/module unavailable: haproxy` |
| Envoy | proxy | — | — | not_run | — | — | `runtime executable/module unavailable: envoy` |

**Source:** `paper/artifacts/multi_proxy_matrix.csv`; probe header `X-PAYLOAD`
on loopback `127.0.0.1`, exponential search followed by binary search, maximum
probe 1,048,576 payload bytes. The captured failure responses are stored with
their SHA-256 in the artifact (`failure_capture_status = captured_http_error`
for the two measured failures). `measured_no_failure` means that no 400/413/431
or connection failure was observed within the probe ceiling, not that no limit
exists.

**Extended schemes.** Table 28 reports ML-DSA-87 and the two SLH-DSA parameter
sets measured through native `pqcrypto` bindings (50 warm-up and n=100 per
operation, 100 successful verifications per scheme). Signatures are 4,627 B
(ML-DSA-87), 7,856 B (SLH-DSA-SHA2-128s) and 17,088 B (SLH-DSA-SHA2-128f): even
the smallest is larger than the 3,309-B ML-DSA-65 signature, and the largest is
about 5.2 times it. Signing latency means are 1,157.635000 µs (ML-DSA-87),
795,046.330000 µs (SLH-DSA-SHA2-128s) and 38,036.812000 µs
(SLH-DSA-SHA2-128f), and verification means are 348.764000, 723.982000 and
2,225.050000 µs. These latencies come from the native `pqcrypto` backend, not
the pure-Python dilithium-py path behind the ML-DSA-44/65 rows of Table 12 nor
the Docker C-native liboqs rows of Table 13, so they are backend-specific
observations and not an algorithm-only ranking.

The EIP-7623 columns are `modeled` calldata-only lower bounds. The fixed-shape
calldata fixture is 7,556 / 8,228 / 17,444 B for ML-DSA-87 /
SLH-DSA-SHA2-128s / SLH-DSA-SHA2-128f (30,050 / 32,744 / 69,572 tokens); the
EIP-7623 floor (10 gas per token) binds in all three rows against the legacy
4-gas calldata price (legacy 120,200 / 130,976 / 278,288 gas against floor
300,500 / 327,440 / 695,720 gas). With the 21,000 intrinsic gas, execution gas
set to zero, the lower bounds are 321,500 / 348,440 / 716,720 gas. They are
not verifier gas or transaction receipts: no on-chain Solidity verifier exists
in this repository for these three parameter sets and their verification
execution gas is unmeasured. They show only the calldata contribution that any
such transaction must pay, which is comparable to or above the measured direct
ML-DSA-65 calldata floor (331,300 gas, Table 17).

**Table 28.** Extended signature schemes: measured size and latency (native `pqcrypto`, 50 warm-up, n=100 per operation, seed 42) and `modeled` EIP-7623 calldata-only lower bounds (execution gas = 0).

| Scheme | Parameter set | Public key B | Signature B (p50) | Keygen mean µs | Sign mean [p95] µs | Verify mean [p95] µs | Verify ok / n | Calldata B | EIP-7623 tokens | EIP-7623 floor gas | Calldata-only lower bound (incl. 21,000) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ML-DSA-87 | ML-DSA-87 | 2,592 | 4,627 | 612.587000 | 1,157.635000 [2,128.545000] | 348.764000 [424.700000] | 100 / 100 | 7,556 | 30,050 | 300,500 | 321,500 |
| SLH-DSA-SHA2-128s | SLH-DSA-SHA2-128s-simple | 32 | 7,856 | 106,386.644000 | 795,046.330000 [900,921.270000] | 723.982000 [1,083.845000] | 100 / 100 | 8,228 | 32,744 | 327,440 | 348,440 |
| SLH-DSA-SHA2-128f | SLH-DSA-SHA2-128f-simple | 32 | 17,088 | 1,677.148000 | 38,036.812000 [48,379.215000] | 2,225.050000 [3,622.775000] | 100 / 100 | 17,444 | 69,572 | 695,720 | 716,720 |

**Source:** `paper/artifacts/pqc_extended_schemes.csv` (`size_status =
measured`, `latency_status = measured`, `calldata_status =
modeled_from_measured_fixture`, `eip7623_status = modeled`). The calldata model
is a 4-byte selector plus ten 32-byte head words followed by the ABI-padded
signature and public key; zero and non-zero byte counts are 58/7,498,
56/8,172 and 68/17,376. Full standard deviations and p50 values are in the
artifact. The final column adds the 21,000 intrinsic gas to the EIP-7623 floor
with execution gas assumed zero and is a lower bound only, not a transaction
measurement.

## 6. Hypothesis audit

The hypothesis decisions are copied from
`paper/artifacts/hypotheses.json` (Table 29):

**Table 29.** Hypothesis audit decisions and evidence.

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

The P1 measurements strengthen this conclusion in two directions. First, the
v2 envelope is larger than v1 for all five schemes: the added
`PAYMENT-REQUIRED`/accepted-terms fields total 1,101–1,113 B more protocol
header bytes, which moves ML-DSA-44 from 7,289 B (v1, below the limit) to
8,394 B (v2 total, above the 8,192-B limit) while Falcon-512 stays at 4,520 B.
The transport boundary is therefore not a fixed property of a signature scheme
but depends on the protocol version and its header accounting; for ML-DSA-44
the v2 signature line alone (7,552 B) is still below 8,192 B, so the
whole-envelope flag depends on whether the challenge and response lines are
counted with the request line. Second, the runtime threshold is not a single
constant: two local runtimes rejected oversized header lines near their
introspected limits (Node.js 16,351 B, Python http.server 65,537 B, HTTP 431),
FastAPI/Uvicorn showed no failure to the 1,048,576-B probe ceiling despite
reporting a 16,384-B h11 default, and five other runtimes could not be tested
(`not_run`). A deployment must therefore measure its own server or proxy; the
8,192-B value in this paper is a configured boundary, not a universal one. The
extended schemes widen the transport problem further: ML-DSA-87 (4,627 B),
SLH-DSA-SHA2-128s (7,856 B) and SLH-DSA-SHA2-128f (17,088 B) all have larger
signatures than ML-DSA-65 (3,309 B), so any x402 transport that cannot carry
ML-DSA-65 will not carry them either (Section 5.6).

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

### 7.3 Enforceable commitment design under the block gas limit and the EIP-7825 cap

The measured transaction receipts change the status of the commitment
architecture from an optimisation to a conditional design. V2 and V3 are
cheaper than direct verification only because verification moves off-chain;
the on-chain fraud proof that keeps the facilitator honest is itself a PQC
verification transaction. For Falcon-512 (3,935,714 gas) and ML-DSA-44
(8,384,643 gas) that proof fits a single transaction under both the
16,777,216-gas EIP-7825 cap and the 30M block limit, so the contract can
enforce the batch (Table 7, row 6). For ML-DSA-65 (31,319,143 gas) it does
not: the challenge transaction runs out of gas at both limits (Table 19), and
the batch is unrefutable in one transaction. Option 1 of Section 2.9, a
challengeable-pool whitelist for Falcon-512 and ML-DSA-44 (optionally with a
hybrid dispute-bond signature for ML-DSA-65 leaves), is the only remedy
backed by measured gas today; bisection and split state-machine verification
are specified but not implemented (Section 8, item 12).

This result is also a caution for performance evaluation of post-quantum
settlement in general. A gas figure measured as an inlined `gasleft` delta
(31,050,059 for ML-DSA-65) understated even the execution component of the
full transaction (31,165,623), and only a receipt-level decomposition with the
EIP-7623 rule shows how close the transaction comes to the block and
transaction caps. Block-level gas budgets, not average gas prices, decide
whether a cryptographic mechanism is enforceable at all.

### 7.4 Practical migration sequence

The measured evidence suggests a staged migration:

1. keep ECDSA as the baseline for existing EIP-3009 paths;
2. measure the header threshold of the actual server or proxy (Section 5.6
   shows 16,351 B for Node.js v22.15.1, 65,537 B for Python http.server and
   no failure to 1,048,576 B for FastAPI/Uvicorn), negotiate or select a
   body-capable transport for signatures whose measured headers exceed the
   deployment limit, using the v1 names in this experiment or the v2 names in
   the current HTTP transport [2], and budget for the v1→v2 envelope overhead
   (1,101–1,113 B of additional protocol header lines, Section 5.6);
3. use a verified off-chain PQC implementation and commit only an auditable
   leaf or root on-chain;
4. admit only schemes that fit a bounded challenge transaction to the
   challengeable pool (Falcon-512, ML-DSA-44), and require a hybrid
   dispute-bond signature for leaves whose own verifier exceeds the block or
   transaction gas limit (ML-DSA-65);
5. treat a precompile as a future sensitivity case, not as an available
   implementation; the candidate EIPs [54-57] are drafts, not activated
   protocol facilities;
6. repeat the gas experiment when a verified on-chain PQC implementation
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
11. **Single-transaction dispute unavailable for ML-DSA-65:** the measured
    ML-DSA-65 verification transaction (31,319,143 gas) exceeds the 30M block
    limit and the 16,777,216-gas EIP-7825 cap, so a single-transaction fraud
    proof is impossible for an ML-DSA-65 leaf. The challengeable-pool
    restriction relies on this measurement; bisection verification and split
    state-machine verification are design options, not measured results.
12. **Protocol not deployed:** Algorithms 1–2 are a specification, not a
    deployed contract audit. The measured on-chain costs cover commitment,
    inclusion and the verifier transactions; no live dispute instance was
    executed, and the data-availability rule (Algorithm 2, step 7) is not
    measured.
13. **Scope of the measured ML-DSA-65 transaction:** the measured transaction
    carries the committed KAT vector-0 message (2,793 B) and context (183 B),
    so its calldata (8,548 B) is larger than a payment-shaped 32-byte-digest
    envelope; the modeled wire row (Table 18, 31,160,459 gas) bounds that
    case and remains above both the cap and the 30M block limit.
14. **L2 rows are assumed scenarios:** every L2 dollar figure combines
    measured or modeled gas with `_assumed` gas prices, an assumed ETH price
    and a linear data-fee model; no live L2 fee, blob data availability or
    compression is measured.
15. **x402 v2 is a wire-accounting measurement, not an HTTP replay:** the
    v1/v2 comparison in Section 5.6 serializes synthetic envelopes and counts
    header lines on one local fixture; the HTTP 402 request/response experiment
    still uses v1 `X-PAYMENT`/`X-PAYMENT-RESPONSE` names. The v2 total sums the
    challenge, signature and response lines, and the 8,192-B exceedance flag
    therefore describes that sum (for ML-DSA-44 the `PAYMENT-SIGNATURE` line
    alone is 7,552 B; for ML-DSA-65 and the hybrid the line alone exceeds
    8,192 B). HPACK values come from a local encoder over a fresh connection
    context and do not establish compressed sizes in production.
16. **Runtime threshold coverage is partial:** the local header-threshold probe
    covers three installed runtimes on one Windows 11 host over loopback. Go
    net/http, Nginx, Apache httpd, HAProxy and Envoy could not be started and
    are recorded as `not_run`; no threshold is estimated for them.
    FastAPI/Uvicorn's introspected 16,384-B h11 default did not coincide with
    an observed failure up to the 1,048,576-B probe ceiling, so the
    configuration value is reported separately from the measured outcome. The
    Dockerized Nginx 1.27 experiment in Section 4.3.2 uses configured limits
    and is not pooled with these rows.
17. **Extended-scheme latency and calldata gas are not transaction gas:**
    ML-DSA-87 and SLH-DSA-SHA2-128s/128f latency is measured through native
    `pqcrypto` bindings (one backend, one host; n=100), not the pure-Python
    ML-DSA path of Table 12 or the Docker C-native path of Table 13. Their
    EIP-7623 values are `modeled` calldata-only lower bounds with execution
    gas 0 and no on-chain Solidity verifier; actual verification execution gas
    and receipts for these parameter sets are not measured.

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
- `paper/artifacts/pqc_gas_tx_decompose.csv`
- `paper/artifacts/pqc_gas_tx_decompose.json`
- `paper/artifacts/l1_l2_eip7623_sensitivity.csv`
- `paper/artifacts/related_work_quantitative.csv`
- `paper/artifacts/x402_v2_wire_compare.csv`
- `paper/artifacts/multi_proxy_matrix.csv`
- `paper/artifacts/pqc_extended_schemes.csv`
- `paper/artifacts/p1_run_manifest.json`

The figure sources are generated by `simulator/runner.py`. The gas and
in-process HTTP source tables are generated by `simulator/m2_runner.py`; the
live HTTP, Nginx sensitivity, native C, and direct KAT gas artifacts are
generated by `benchmarks/http402_live.py`, `benchmarks/http402_proxy.py`,
`benchmarks/microbench_native.py`, `benchmarks/pqc_gas_real.py`, and
`benchmarks/pqc_gas_robustness.py`; the end-to-end transaction
decomposition, block-limit probes and L1/L2 sensitivity are generated by
`benchmarks/pqc_gas_tx_decompose.py` from `contracts/src/TxGasHarness.sol`
and the vendored verifiers. The
related-work matrix is generated by
`paper/scripts/related_work_matrix.py`, and the quantitative comparison
tables by `paper/scripts/related_work_quantitative.py`. The size and Python
microbenchmark
tables are generated by `benchmarks/size_table.py` and
`benchmarks/pqc_bench.py`; reviewer-risk repetitions are summarized by
`paper/scripts/reviewer_risk_analysis.py`. The P1 artifacts are generated by
`benchmarks/x402_v2_wire_compare.py`, `benchmarks/multi_proxy_matrix.py` and
`benchmarks/pqc_extended_schemes.py` under the committed protocol
`paper/p1_experiment_protocol.md` (`P1-performance-matrix/v1.0`), with per-run
metadata appended to `paper/artifacts/p1_run_manifest.json`. Values in the manuscript are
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
`https://github.com/leeyonsei78/open_x402_pqc_bottleneck` (branch `paper/jsuper-submission`,
artifacts baseline commit `130f7c2` and P1 measurement commit `cb210d5`), where
all code, benchmark scripts, measurement artifacts,
and verification scripts can be used immediately.

## 10. Conclusion

Replacing ECDSA authorization with a post-quantum signature changes the x402
problem at three system boundaries. In the measured testbed, ML-DSA-65 and the
hybrid cross the configured HTTP header boundary, whereas body transport
restores successful requests (1,000/1,000 against 0/1,000). At the EVM layer,
the measured end-to-end receipts place ECDSA verification at 26,993 gas,
Falcon-512 at 3,935,714 gas, ML-DSA-44 at 8,384,643 gas and ML-DSA-65 at
31,319,143 gas; every receipt is reproduced exactly by the EIP-7623 formula
and the calldata floor never binds. The ML-DSA-65 transaction exceeds both the
30,000,000-gas block limit and the 16,777,216-gas EIP-7825 cap, which yields
the challenge-gas paradox: a single-transaction fraud proof cannot refute an
ML-DSA-65 commitment leaf, so an optimistic commitment over ML-DSA-65 leaves is
enforceable only through a restricted challengeable pool (Falcon-512,
ML-DSA-44), an accompanying dispute-bond signature, or verification split over
several transactions.

The wire measurements qualify the transport boundary further. The x402 v2
envelope, whose three protocol header lines carry the accepted-requirements
object and repeat the accepted terms, totals 8,394 B for ML-DSA-44 against
7,289 B in v1, so ML-DSA-44 also exceeds the 8,192-B total boundary in v2 and
only ECDSA (1,949 B) and Falcon-512 (4,520 B) remain within it. Locally, the
observed header rejection is runtime-specific (HTTP 431 at a 16,351-B header
line on Node.js v22.15.1 and at 65,537 B on Python http.server; no failure to
1,048,576 B on FastAPI/Uvicorn), and five runtimes remain unmeasured
(`not_run`). The extended schemes measured, ML-DSA-87 and SLH-DSA-SHA2-128s/128f,
have 4,627–17,088-B signatures and `modeled` calldata-only EIP-7623 lower
bounds of 321,500–716,720 gas with execution gas excluded; their on-chain
verification gas is not measured and therefore not claimed.

The economic result is conditional on that design. V2 and V3 provide measured
commitment boundaries that reduce the on-chain payload and amortise the
commitment cost across a batch: at the base scenario the V3 batch reaches a
1% fee-to-value ratio at a $0.01 payment, with 819.83 gas per ML-DSA-65
payment at N=100, and the L1 and assumed-L2 sensitivity rows show the same
result across a tenfold gas-price range and on Base, Optimism and Arbitrum
(save the high-price L1, $0.01 corner). Direct verification is not rescued by
an L2: the measured ML-DSA-65 transaction retains an SVR of 0.979 on assumed
Base parameters at a $0.10 payment. V4 indicates how a future precompile could
be evaluated, but its values remain assumptions; the comparison with Sie [40]
and the other studies in Table 3 reinforces that verifier implementations and
data boundaries must stay separate.

The resulting design is a performance-engineering trade-off between trust and
gas. Off-chain verification with on-chain commitment is measurable today in the
local testbed, but only a commitment whose dispute path itself fits the block
and transaction gas limits is enforceable. The contribution of the paper is
the measurement chain that makes this condition explicit, the protocol that
specifies the missing dispute path, and a reproducible artifact set for
repeating the experiment when a verified on-chain PQC verifier or a precompile
becomes available.

## Statements and Declarations

### Funding

This research did not receive any specific grant from funding agencies in the
public, commercial, or not-for-profit sectors.

### Competing interests

The author declares no known competing financial interests or personal
relationships that could have appeared to influence the work reported in this
paper. The author has no financial or non-financial interests directly or
indirectly related to the work submitted for publication.

### Ethics approval

Not applicable. This study did not involve human participants, human data, or
animals; all measurements ran on a local synthetic testbed and public
development keys.

### Consent to participate

Not applicable.

### Consent for publication

Not applicable.

### Data availability

All synthetic testbed code, benchmark scripts, raw measurement artifacts,
probe records and run manifests are publicly available in the GitHub repository
`https://github.com/leeyonsei78/open_x402_pqc_bottleneck` (branch
`paper/jsuper-submission`, artifacts baseline commit `130f7c2` and P1
measurement commit `cb210d5`; artifacts under `paper/artifacts/`).
All code, artifacts and verification scripts can be used immediately.

### Code availability

The Solidity contracts, verifier harness (`contracts/src/TxGasHarness.sol`),
benchmark and simulator scripts, audit scripts and verification scripts are
available in the same repository
(`https://github.com/leeyonsei78/open_x402_pqc_bottleneck`, branch
`paper/jsuper-submission`). The analysis uses only synthetic payment requests, a
local Anvil chain, a local mock token and public development keys.

### Author contributions

**Jongjae Lee:** Conceptualization, Methodology, Software, Validation, Formal
analysis, Investigation, Data curation, Writing – original draft, Writing –
review & editing, Visualization.

### Acknowledgements

Not applicable.

### Declaration of generative AI and AI-assisted technologies in the manuscript preparation process

During the preparation of this work the author used Anthropic Claude Opus 5.5,
accessed through Claude Code (Anthropic), to assist with organizing
reproducibility scripts, formatting tables and polishing English phrasing, and
OpenAI Codex for pre-submission review. After using these tools, the author
reviewed and verified all numerical artifacts and manuscript text and takes
full responsibility for the content of the published article. No AI tool is
credited as an author.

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
- Public-chain or live L2 fee behavior is not measured; the L1/L2
  sensitivity rows (Section 5.4.1) combine measured or modeled gas with
  explicitly assumed gas prices and a linear data-fee model.
- The measured end-to-end verifier transactions, block-limit probes and the
  ML-DSA-65 challenge-gas paradox are reported in Sections 5.3.2–5.3.3 and
  2.9. An interactive bisection verifier and split state-machine verification
  are specified as design options but not implemented; no live dispute
  instance was executed; the data-availability rule is not measured.
- The external reference audit is **resolved for this paper**: all 57 entries
  are listed above; the original 40 were cross-checked against
  `paper/references_verified.md` (2026-12-05), and the 17 references added
  for this version were verified against Crossref metadata in December 2026.
  No external unverified-reference item remains in the manuscript. This does
  not turn the remaining open measurements into completed measurements.
- x402 header scope is resolved for both wire versions: the HTTP 402 replay
  experiment measures v1-style `X-PAYMENT`/`X-PAYMENT-RESPONSE`; the serialized
  v1/v2 envelope comparison in Section 5.6 measures the v2
  `PAYMENT-REQUIRED`/`PAYMENT-SIGNATURE`/`PAYMENT-RESPONSE` lines and reports
  the whole-envelope 8,192-B exceedance for ML-DSA-44 (8,394 B total; its
  signature line alone is 7,552 B). No HTTP replay with v2-named headers was
  run.
- Runtime header thresholds are measured for three local runtimes only
  (Node.js http, Python http.server, FastAPI/Uvicorn); Go net/http, Nginx,
  Apache httpd, HAProxy and Envoy are `not_run` in the P1 matrix (executable
  unavailable) and remain open measurements. The Nginx 1.27 sensitivity rows in
  Section 4.3.2 use configured limits.
- Extended schemes ML-DSA-87 and SLH-DSA-SHA2-128s/128f are measured for size
  and latency (native `pqcrypto`, n=100); their EIP-7623 gas values are
  calldata-only lower bounds with execution gas 0 (`modeled`). No on-chain
  Solidity verifier or transaction receipt exists for them.
- ERC-1271/USDC compatibility remains deployment-specific and is not asserted:
  [30] defines the interface, while acceptance by a particular token contract
  must be verified from that deployment's source and call path.
