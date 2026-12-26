26 December 2026

The Editor-in-Chief
The Journal of Supercomputing

Dear Editor,

I am pleased to submit the manuscript entitled "Measuring the Post-Quantum
Bottleneck in x402 Payments: HTTP Transport Limits, Transaction-Level EVM Gas
Decomposition, and Commitment-Based Batching" for consideration as a research
article in The Journal of Supercomputing.

The manuscript is a performance-measurement and systems study. Agentic payments
are beginning to use the HTTP 402 protocol (x402), in which a client authorizes
an HTTP request with a signature that is later settled on-chain. Migrating this
authorization from ECDSA to post-quantum signatures (ML-DSA-44, ML-DSA-65,
Falcon-512, and an ECDSA+ML-DSA-65 hybrid) meets three system boundaries at
once, and the manuscript measures all three in a reproducible local testbed:

- **HTTP transport.** The x402 header grows from 577 B (ECDSA) to 9,745 B
  (ML-DSA-65); at an 8,192-B proxy limit all 1,000 ML-DSA-65 header requests
  fail, while body transport succeeds 1,000/1,000.
- **x402 v2 envelope, runtime limits and extended schemes.** In the serialized
  v2 envelope the three protocol header lines total 8,394 B for ML-DSA-44
  (7,289 B in v1), crossing the same 8,192-B boundary, while Falcon-512 stays
  within it at 4,520 B. Local runtime probes reject oversized header lines at
  16,351 B on Node.js v22.15.1 and 65,537 B on Python http.server (both HTTP
  431), show no failure up to 1,048,576 B on FastAPI/Uvicorn, and leave five
  uninstalled runtimes (Go, Nginx, Apache, HAProxy, Envoy) recorded as
  not_run. Extended schemes ML-DSA-87 and SLH-DSA-SHA2-128s/128f are measured
  for size and latency (n = 100) through native pqcrypto bindings, with
  modeled calldata-only EIP-7623 lower bounds of 321,500 / 348,440 / 716,720
  gas (execution gas excluded).
- **Transaction-level EVM gas.** Measured end-to-end receipts on local Anvil
  1.10.1 (Prague) give 26,993 gas for ECDSA, 3,935,714 for Falcon-512,
  8,384,643 for ML-DSA-44 and 31,319,143 for ML-DSA-65; every receipt is
  reproduced exactly by the EIP-7623 calldata-floor formula. The ML-DSA-65
  transaction exceeds both the 30,000,000-gas block limit and the 16,777,216-gas
  EIP-7825 transaction cap (probed at 30M, 36M and Osaka/EIP-7825), which yields
  a challenge-gas paradox: a single-transaction fraud proof cannot refute an
  ML-DSA-65 commitment leaf.
- **Commitment-based migration.** Optimistic commitment batching (Algorithm 1)
  with a single-leaf post-quantum dispute (Algorithm 2), a threat model and a
  12-row attack–defence matrix; a batched commitment (V3, N = 100) costs
  819.83 gas per payment and meets a 1% fee-to-value target at $0.01 payments,
  with L1 (0.001 / 0.01 / 0.1 gwei) and explicitly assumed L2 (Base, Optimism,
  Arbitrum) sensitivity. The paradox is resolved by restricting the
  challengeable pool to Falcon-512 and ML-DSA-44 or by an accompanying
  dispute-bond signature.

The work addresses the journal's interest in performance measures and methods,
system bottlenecks, quantum computing and post-quantum systems, and
architectures, systems and hardware security. The study is local and synthetic,
and the manuscript states its limits explicitly: the direct verifier gas comes
from unaudited experimental Solidity ports, the V4 precompile values are
assumptions, the extended-scheme EIP-7623 values are calldata-only lower
bounds, five runtime proxies are not_run, and no L2 fee is measured.

All code, benchmark scripts, measurement artifacts and verification scripts are
publicly available at https://github.com/leeyonsei78/open_x402_pqc_bottleneck
(branch paper/jsuper-submission, artifacts baseline commit 130f7c2 and P1
measurement commit cb210d5), as stated in the Data availability statement.

I am the sole author and an independent researcher (Independent Researcher,
Seoul, Republic of Korea). The work received no specific funding and I have no
competing interests to declare. The use of generative AI tools is disclosed in
the manuscript. The manuscript is original, has not been published, and is not
under consideration elsewhere. I request consideration under the subscription
publishing route (no article publishing charge; not open access). Thank you for
considering this submission.

Sincerely,

Jongjae Lee
Independent Researcher, Seoul, Republic of Korea
ORCID: 0009-0001-2693-1482
E-mail: privat@naver.com
