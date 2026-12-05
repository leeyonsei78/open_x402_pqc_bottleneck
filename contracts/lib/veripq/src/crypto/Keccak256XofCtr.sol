// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

// An eXtendable Output Function built on the EVM `KECCAK256` opcode, run in counter mode.
library Keccak256XofCtr {
    uint256 internal constant BLOCK_BYTES = 32;

    struct State {
        bytes buffer;
        bytes32 state;
        uint256 counter;
        bytes32 blk;
        uint256 blkOff;
    }

    function init() internal pure returns (State memory s) {
        s.buffer = "";
        s.blkOff = BLOCK_BYTES;
    }

    function absorb(State memory s, bytes memory data) internal pure {
        s.buffer = bytes.concat(s.buffer, data);
    }

    function finalize(State memory s) internal pure {
        s.state = keccak256(s.buffer);
    }

    function squeeze(State memory s, bytes memory out) internal pure {
        uint256 len = out.length;
        uint256 written = 0;
        bytes32 st = s.state;
        uint256 ctr = s.counter;
        bytes32 blk = s.blk;
        uint256 off = s.blkOff;

        uint256 dst;
        assembly ("memory-safe") {
            dst := add(out, 32)
        }

        while (written < len) {
            if (off == BLOCK_BYTES) {
                assembly ("memory-safe") {
                    mstore(0x00, st)
                    mstore(0x20, ctr)
                    blk := keccak256(0x00, 0x40)
                }
                ctr += 1;
                off = 0;
            }

            uint256 take = len - written;
            uint256 available = BLOCK_BYTES - off;
            if (take > available) take = available;

            assembly ("memory-safe") {
                mstore(0x00, blk)
                mcopy(add(dst, written), add(0x00, off), take)
            }

            off += take;
            written += take;
        }

        s.counter = ctr;
        s.blk = blk;
        s.blkOff = off;
    }

    function hash(bytes memory data, uint256 outLen) internal pure returns (bytes memory out) {
        State memory s = init();
        absorb(s, data);
        finalize(s);
        out = new bytes(outLen);
        squeeze(s, out);
    }
}
