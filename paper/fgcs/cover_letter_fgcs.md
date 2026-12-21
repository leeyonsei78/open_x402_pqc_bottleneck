22 December 2026

The Editor-in-Chief  
Future Generation Computer Systems (Elsevier)

Dear Editor-in-Chief,

I am pleased to submit the manuscript entitled **"Post-Quantum Signatures in the x402 HTTP Payment Protocol: Transport, Gas, and Latency Bottlenecks"** for consideration as a Full Length Article in *Future Generation Computer Systems*.

The x402 protocol turns an HTTP `402 Payment Required` response into a machine-to-machine payment flow that couples an application-layer HTTP request with distributed-ledger settlement. As payment authorization moves from ECDSA-secp256k1 to post-quantum signatures, the larger wire objects meet HTTP transport limits, and on-chain verification meets EVM gas limits. This manuscript measures that migration chain end to end in a reproducible local testbed covering five schemes: ECDSA-secp256k1, ML-DSA-44, ML-DSA-65, Falcon-512, and an ECDSA+ML-DSA-65 hybrid.

The main findings are:

- The measured x402 v1 `X-PAYMENT` header is 577 B for ECDSA-secp256k1, 7,033 B for ML-DSA-44, 9,745 B for ML-DSA-65, 3,157 B for Falcon-512, and 9,917 B for the hybrid. At the configured 8,192-byte boundary, ML-DSA-65 header requests achieved 0/1,000 successes while the body path achieved 1,000/1,000; a separate Nginx 1.27 run returned HTTP 400 for oversized header lines.
- Direct known-answer-test calls in three vendored, experimental, unaudited Solidity verifier ports consume 8,330,558 gas for ML-DSA-44, 31,050,059 gas for ML-DSA-65, and 3,896,364 gas for Falcon-512. These are lower bounds on an inlined, in-memory verification call and exclude transaction base, calldata, and call overhead; the 31,050,059-gas ML-DSA-65 figure also exceeds the 16,777,216-gas per-transaction cap of EIP-7825.
- Three valid ML-DSA-65 vectors span 28,537,768–31,050,059 gas, and the 15-vector KAT suite accepts the three valid vectors and rejects the 12 curated adversarial vectors (hint, z-norm, commitment, and message).
- The measured V2 leaf commitment costs 46,097 gas, and V3 ML-DSA-65 at N=100 costs 81,983 batch gas (819.83 modeled gas per payment), reaching the 1% fee-to-value target for a $0.01 payment at N=50 under the base model parameters.
- All tables and figures come from committed measurement artifacts with SHA-256 provenance, a run manifest, and an automated evidence audit.

All code, benchmark scripts, measurement artifacts, and verification scripts are publicly available in the GitHub repository https://github.com/leeyonsei78/open_x402_pqc_bottleneck (branch `main`, commit `0f69cfd`), as stated in the manuscript's Data availability section.

I believe the work fits the journal's scope in protocols and emerging standards, security aspects, and scaling and performance theory: it quantifies an HTTP-layer transport boundary of the x402 payment protocol and relates it to its settlement-layer gas cost in a reproducible measurement study of a distributed-systems payment protocol. The manuscript also engages recent work published in this journal on post-quantum TLS performance evaluation, Ethereum layer-2 performance modeling, and quantum-resistant blockchain architectures, and positions its contribution relative to each. The study is local and synthetic, and the manuscript states its limits: the verifiers are unaudited ports, V4 precompile values are assumptions, and latency is not compared across backends.

**Independent contribution.** This manuscript is a separate, original study and is not under consideration or published elsewhere. It is distinct from two other manuscripts by the author that are currently under review at other journals, which do not share data, figures, or results with this work: (i) a v2 manuscript on retention-aware post-quantum key re-wrapping and on-chain crypto-shredding for long-term insurance records (Journal of Network and Systems Management, Springer, submitted 22 December 2026); and (ii) a study on business-state validation for x402 AI-agent insurance payments (Telecommunication Systems, Springer, submitted 20 December 2026). The present manuscript shares the x402 v1 local flow, the local Anvil chain, the MockUSDC token, and the 107,194-gas settlement baseline with the x402 insurance-payment study; that study asks whether a business-state policy gate is sufficient for insurance payments, whereas this paper is a measurement study of the x402 HTTP payment protocol itself — its HTTP 402 transport boundary, EVM verification gas, and latency bottlenecks. The data, figures, and results do not overlap: this paper reports signature, gas, and latency measurements, while the two companion manuscripts report policy and key-management results. To make the relationship transparent, the shared 107,194-gas settlement baseline is identified in both x402 manuscripts, and this manuscript records the same baseline in its settlement measurements.

I am the sole author, the work received no specific funding, and I have no competing interests to declare. The use of generative AI tools is disclosed in the manuscript. I request publication under the standard **Subscription** model (no Article Publishing Charge).

Thank you for considering this submission.

Sincerely,

Jongjae Lee  
Independent Researcher, Naebalsan-dong, Gangseo-gu, Seoul 07645, Republic of Korea  
ORCID: https://orcid.org/0009-0001-2693-1482  
Email: privat@naver.com
