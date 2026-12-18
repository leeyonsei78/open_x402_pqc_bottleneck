# Highlights

- ML-DSA-65 x402 header is 9,745 B; header path fails 1,000/1,000 at 8,192 B.
- Body path restores 1,000/1,000 ML-DSA-65 requests; Nginx returns HTTP 400.
- Direct ML-DSA-65 Solidity verification costs 31,050,059 gas, a lower bound.
- Three valid ML-DSA-65 vectors span 28,537,768–31,050,059 gas (1.09x).
- Off-chain verification with Merkle commitment meets 1% fee target at $0.01, N=50.
