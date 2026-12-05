// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Keccak256XofCtr} from "../crypto/Keccak256XofCtr.sol";
import {BitPacking} from "./poly/BitPacking.sol";
import {NTT} from "./poly/NTT.sol";
import {PolyVec} from "./poly/PolyVec.sol";
import {Keccak256XofCtrSampling} from "./poly/Keccak256XofCtrSampling.sol";

// Keccak256XofCtr-ML-DSA-65 verification, same as ML-DSA-65 verification,
// except SHAKE is replaced with a custom XOF, built on Keccak256 opcode of EVM, used in counter mode.
library Keccak256XofCtrMLDSA65 {
    uint256 internal constant N = 256;
    uint256 internal constant D = 13;
    uint256 internal constant K = 6;
    uint256 internal constant L = 5;
    uint256 internal constant LAMBDA = 192;
    uint256 internal constant TAU = 49;
    uint256 internal constant ETA = 4;
    uint256 internal constant OMEGA = 55;
    uint256 internal constant W1_BITS = 4;
    uint256 internal constant MAX_CTX_BYTES = 255;

    uint256 internal constant Q_BITS = 23;
    uint256 internal constant GAMMA1_BITS = 19;

    // ---------------------------------------------------------------------

    uint256 internal constant GAMMA1 = 1 << GAMMA1_BITS;
    uint256 internal constant BETA = TAU * ETA;
    uint256 internal constant Z_BOUND = GAMMA1 - BETA;

    uint256 internal constant T1_BITS = Q_BITS - D;
    uint256 internal constant Z_BITS = GAMMA1_BITS + 1;

    uint256 internal constant SEED_BYTES = 32;
    uint256 internal constant TR_BYTES = 64;
    uint256 internal constant MU_BYTES = 64;
    uint256 internal constant CTILDE_BYTES = LAMBDA / 4;

    uint256 internal constant T1_PACKED_BYTES = N * T1_BITS / 8;
    uint256 internal constant Z_PACKED_BYTES = N * Z_BITS / 8;
    uint256 internal constant W1_PACKED_BYTES = N * W1_BITS / 8;
    uint256 internal constant HINT_BYTES = OMEGA + K;

    uint256 internal constant PK_BYTES = SEED_BYTES + K * T1_PACKED_BYTES;
    uint256 internal constant SIG_BYTES = CTILDE_BYTES + L * Z_PACKED_BYTES + HINT_BYTES;

    uint256 private constant Z_OFFSET = CTILDE_BYTES;
    uint256 private constant HINT_OFFSET = Z_OFFSET + L * Z_PACKED_BYTES;
    uint256 private constant T1_OFFSET = SEED_BYTES;

    function verify(bytes memory pk, bytes memory message, bytes memory sig) internal pure returns (bool) {
        return verify(pk, message, sig, "");
    }

    function verify(bytes memory pk, bytes memory message, bytes memory sig, bytes memory ctx) internal pure returns (bool) {
        if (ctx.length > MAX_CTX_BYTES) return false;

        bytes memory mPrime = abi.encodePacked(bytes1(0x00), bytes1(uint8(ctx.length)), ctx, message);
        return verifyInternal(pk, mPrime, sig);
    }

    function verifyInternal(bytes memory pk, bytes memory mPrime, bytes memory sig) internal pure returns (bool) {
        if (pk.length != PK_BYTES) return false;

        bytes memory tr = new bytes(TR_BYTES);
        Keccak256XofCtr.State memory s = Keccak256XofCtr.init();
        Keccak256XofCtr.absorb(s, pk);
        Keccak256XofCtr.finalize(s);
        Keccak256XofCtr.squeeze(s, tr);

        bytes memory mu = new bytes(MU_BYTES);
        s = Keccak256XofCtr.init();
        Keccak256XofCtr.absorb(s, tr);
        Keccak256XofCtr.absorb(s, mPrime);
        Keccak256XofCtr.finalize(s);
        Keccak256XofCtr.squeeze(s, mu);

        return verifyCore(pk, mu, sig);
    }

    function verifyCore(bytes memory pk, bytes memory mu, bytes memory sig) internal pure returns (bool) {
        if (pk.length != PK_BYTES) return false;
        if (sig.length != SIG_BYTES) return false;
        if (mu.length != MU_BYTES) return false;

        uint256[K] memory h;
        if (BitPacking.decodeHintBits(sig, HINT_OFFSET, h)) return false;
        if (PolyVec.countOnes(h) > OMEGA) return false;

        uint256[N][L] memory z;
        if (!decodeZ(sig, z)) return false;

        uint256[N] memory c;
        Keccak256XofCtrSampling.sampleInBall(slice(sig, 0, CTILDE_BYTES), c);
        NTT.ntt(c);

        bytes memory w1Enc = new bytes(K * W1_PACKED_BYTES);
        computeW1(pk, z, c, h, w1Enc);

        return challengeMatches(sig, mu, w1Enc);
    }

    function decodeZ(bytes memory sig, uint256[N][L] memory z) private pure returns (bool) {
        for (uint256 j = 0; j < L; j++) {
            BitPacking.decode(sig, Z_OFFSET + j * Z_PACKED_BYTES, Z_BITS, z[j]);
            PolyVec.subFromX(z[j], GAMMA1);

            if (PolyVec.infinityNorm(z[j]) >= Z_BOUND) return false;

            NTT.ntt(z[j]);
        }

        return true;
    }

    function computeW1(bytes memory pk, uint256[N][L] memory z, uint256[N] memory c, uint256[K] memory h, bytes memory w1Enc) private pure {
        bytes32 rho;
        assembly ("memory-safe") {
            rho := mload(add(pk, 32))
        }

        uint256[N][K] memory acc;
        uint256[N] memory aij;

        for (uint256 i = 0; i < K; i++) {
            for (uint256 j = 0; j < L; j++) {
                Keccak256XofCtrSampling.expandA(rho, i, j, aij);
                PolyVec.pointwiseMulAdd(acc[i], aij, z[j]);
            }
        }

        uint256[N] memory t1;
        for (uint256 i = 0; i < K; i++) {
            BitPacking.decode(pk, T1_OFFSET + i * T1_PACKED_BYTES, T1_BITS, t1);
            PolyVec.shl(t1, D);
            NTT.ntt(t1);
            PolyVec.pointwiseMulSub(acc[i], c, t1);

            NTT.intt(acc[i]);
            PolyVec.useHint(h[i], acc[i]);
            BitPacking.encode(acc[i], W1_BITS, w1Enc, i * W1_PACKED_BYTES);
        }
    }

    function challengeMatches(bytes memory sig, bytes memory mu, bytes memory w1Enc) private pure returns (bool) {
        Keccak256XofCtr.State memory s = Keccak256XofCtr.init();
        Keccak256XofCtr.absorb(s, mu);
        Keccak256XofCtr.absorb(s, w1Enc);
        Keccak256XofCtr.finalize(s);

        bytes memory expected = new bytes(CTILDE_BYTES);
        Keccak256XofCtr.squeeze(s, expected);

        for (uint256 i = 0; i < CTILDE_BYTES; i++) {
            if (expected[i] != sig[i]) return false;
        }

        return true;
    }

    function slice(bytes memory src, uint256 offset, uint256 len) private pure returns (bytes memory out) {
        out = new bytes(len);
        assembly ("memory-safe") {
            mcopy(add(out, 32), add(add(src, 32), offset), len)
        }
    }
}
