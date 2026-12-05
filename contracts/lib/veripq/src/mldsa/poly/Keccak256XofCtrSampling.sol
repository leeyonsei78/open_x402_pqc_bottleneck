// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Field} from "../math/Field.sol";
import {Keccak256XofCtr} from "../../crypto/Keccak256XofCtr.sol";

// Sampling routines for the Keccak256XOF in counter-mode variant of ML-DSA-65.
library Keccak256XofCtrSampling {
    uint256 internal constant N = 256;
    uint256 internal constant TAU = 49;

    uint256 private constant EXPAND_BUF = 96;
    uint256 private constant BALL_BUF = 96;

    function expandA(bytes32 rho, uint256 row, uint256 col, uint256[N] memory out) internal pure {
        bytes memory seed = new bytes(34);
        assembly ("memory-safe") {
            mstore(add(seed, 32), rho)
            mstore8(add(seed, 64), col)
            mstore8(add(seed, 65), row)
        }

        Keccak256XofCtr.State memory s = Keccak256XofCtr.init();
        Keccak256XofCtr.absorb(s, seed);
        Keccak256XofCtr.finalize(s);

        bytes memory buf = new bytes(EXPAND_BUF);
        uint256 n = 0;
        while (n < N) {
            Keccak256XofCtr.squeeze(s, buf);
            n = rejectionScan(buf, out, n);
        }
    }

    function rejectionScan(bytes memory buf, uint256[N] memory out, uint256 n) private pure returns (uint256) {
        uint256 q = Field.Q;

        assembly ("memory-safe") {
            let p := add(buf, 32)
            let pEnd := add(p, mload(buf))
            let o := add(out, mul(n, 32))
            let outEnd := add(out, mul(N, 32))

            for {} and(lt(p, pEnd), lt(o, outEnd)) { p := add(p, 3) } {
                let w := mload(p)
                let t := or(or(byte(0, w), shl(8, byte(1, w))), shl(16, and(byte(2, w), 0x7f)))

                if lt(t, q) {
                    mstore(o, t)
                    o := add(o, 32)
                }
            }

            n := shr(5, sub(o, out))
        }

        return n;
    }

    function sampleInBall(bytes memory seed, uint256[N] memory out) internal pure {
        Keccak256XofCtr.State memory s = Keccak256XofCtr.init();
        Keccak256XofCtr.absorb(s, seed);
        Keccak256XofCtr.finalize(s);

        bytes memory signBytes = new bytes(8);
        Keccak256XofCtr.squeeze(s, signBytes);

        uint256 signs = 0;
        for (uint256 b = 0; b < 8; b++) {
            signs |= uint256(uint8(signBytes[b])) << (8 * b);
        }

        uint256 negOne = Field.Q - 1;
        uint256 from = N - TAU;
        uint256 i = from;

        bytes memory buf = new bytes(BALL_BUF);

        while (i < N) {
            Keccak256XofCtr.squeeze(s, buf);

            for (uint256 off = 0; off < BALL_BUF && i < N; off++) {
                uint256 t = uint8(buf[off]);
                if (t > i) continue;

                out[i] = out[t];
                out[t] = ((signs >> (i - from)) & 1) == 1 ? negOne : 1;
                i++;
            }
        }
    }
}
