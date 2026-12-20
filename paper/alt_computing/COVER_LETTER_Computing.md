20 December 2026

The Editor-in-Chief  
*Computing* (Springer)

Dear Editor-in-Chief,

I am pleased to submit the manuscript entitled **"Quantum-Resistant Signatures in x402 Micropayments: Signature, Gas, and Latency Bottlenecks"** for consideration as a Regular Paper in *Computing*.

**Why *Computing* is the right platform.** The manuscript is a systematic, reproducible measurement study of the systems bottlenecks that appear when a machine-to-machine payment protocol (x402) moves from ECDSA-secp256k1 to post-quantum signatures. It addresses the journal's subjects of services computing and internet computing and architectural concepts for systems: it treats one protocol migration as a single system and measures four boundaries — transport of the authorization object over HTTP, signing and verification latency in the service back end, gas consumption of on-chain settlement and commitment architectures, and the resulting per-payment cost. The study is designed around computational relevance and a systematic foundation of results: every reported value is copied from committed measurement artifacts with SHA-256 provenance, a run manifest, and an automated evidence audit.

**Summary, novelty, and evaluation.** x402-style machine-to-machine payments turn an HTTP 402 response into a payment authorization carried in a request header or body. As payment authorization moves from ECDSA-secp256k1 to post-quantum signatures, the larger wire objects meet HTTP transport limits, and on-chain verification meets EVM gas limits. To the best of my knowledge, this is the first study to measure that migration chain end to end for x402 in one reproducible local testbed, covering five schemes: ECDSA-secp256k1, ML-DSA-44, ML-DSA-65, Falcon-512, and an ECDSA+ML-DSA-65 hybrid.

The evaluations were carried out as follows. Wire footprints were measured from a fixed-shape x402 JSON envelope for all five schemes. The HTTP layer was evaluated with 1,000 requests per scheme and transport mode in a local 402 server, replicated on a FastAPI/Uvicorn server with signer verification and on a Dockerized Node.js server, and extended with a Dockerized Nginx 1.27 reverse proxy at 4,096-, 8,192-, and 16,384-byte header-buffer limits with seeds 42, 7, and 123; success and header-exceedance proportions are reported with Wilson intervals. Latency was measured as 1,000 observations per scheme and operation after 50 warm-up runs, with a separate matched C-native control (OpenSSL secp256k1 and liboqs 0.14.0) that is not pooled with the Python timings. Gas was measured on a local Anvil EVM for an ECDSA baseline, direct known-answer-test calls to three vendored Solidity verifier implementations (ZKNOX ML-DSA-44, VeriPQ ML-DSA-65, and ZKNOX Falcon-512), a three-vector ML-DSA-65 input-sensitivity check, leaf commitment, and Merkle batch inclusion. The cost analysis converts measured gas into a fee-to-value ratio and a break-even batch size under stated gas-price, ETH-price, and fee-fraction parameters, with unmeasured cases labelled as extrapolated or as assumptions.

The main findings are:

- The measured x402 v1 `X-PAYMENT` header is 577 B for ECDSA-secp256k1, 7,033 B for ML-DSA-44, 9,745 B for ML-DSA-65, 3,157 B for Falcon-512, and 9,917 B for the hybrid. At the configured 8,192-byte boundary, ML-DSA-65 header requests achieved 0/1,000 successes while the body path achieved 1,000/1,000; a separate Nginx 1.27 run returned HTTP 400 for oversized header lines.
- Direct known-answer-test calls in three vendored, experimental, unaudited Solidity verifier ports consume 8,330,558 gas for ML-DSA-44, 31,050,059 gas for ML-DSA-65, and 3,896,364 gas for Falcon-512. These are lower bounds on an inlined, in-memory verification call and exclude transaction base, calldata, and call overhead; the 31,050,059-gas ML-DSA-65 figure also exceeds the 16,777,216-gas per-transaction cap of EIP-7825.
- Three valid ML-DSA-65 vectors span 28,537,768–31,050,059 gas, and the 15-vector KAT suite accepts the three valid vectors and rejects the 12 curated adversarial vectors (hint, z-norm, commitment, and message).
- The measured V2 leaf commitment costs 46,097 gas, and V3 ML-DSA-65 at N=100 costs 81,983 batch gas (819.83 modeled gas per payment), reaching the 1% fee-to-value target for a $0.01 payment at N=50 under the base model parameters.
- All tables and figures come from committed measurement artifacts with SHA-256 provenance, a run manifest, and an automated evidence audit.

All code, benchmark scripts, measurement artifacts, and verification scripts are publicly available in the GitHub repository https://github.com/leeyonsei78/open_x402_pqc_bottleneck (branch `alt/computing`), as stated in the manuscript's Data availability section.

The study is local and synthetic, and the manuscript states its limits: the verifier implementations are experimental and unaudited, the V4 precompile values are assumptions, and latency is not compared across backends. Accordingly, the conclusions are confined to the measured system boundaries.

**Independent contribution.** This manuscript is a separate, original study and is not under consideration or published elsewhere. It is distinct from the author's other manuscripts on related topics — a study on policy-aware key re-wrapping and on-chain crypto-shredding for long-term insurance records, and a study on business-state validation for x402 AI-agent insurance payments — which do not share data, figures, or results with this work. The present manuscript is the measurement study of the HTTP 402 transport, EVM gas, and latency bottlenecks of post-quantum signatures on the x402 payment protocol itself.

I am the sole author, the work received no specific funding, and I have no competing interests to declare. The use of generative AI tools is disclosed in the manuscript. I request publication under the standard subscription model ($0 APC).

Thank you for considering this submission.

Sincerely,

Jongjae Lee  
Independent Researcher, Seoul, Republic of Korea  
ORCID: https://orcid.org/0009-0001-2693-1482  
Email: privat@naver.com
