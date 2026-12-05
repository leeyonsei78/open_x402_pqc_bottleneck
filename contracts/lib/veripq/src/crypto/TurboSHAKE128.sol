// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Sponge} from "./Sponge.sol";
import {SHAKE128} from "./SHAKE128.sol";

// TurboSHAKE128 eXtendable Output Function, per RFC 9861 @ https://www.ietf.org/rfc/rfc9861.
library TurboSHAKE128 {
    uint256 internal constant RATE = SHAKE128.RATE;
    uint256 internal constant ROUNDS = SHAKE128.ROUNDS / 2;
    uint8 internal constant PAD_BYTE = SHAKE128.PAD_BYTE;

    function init() internal pure returns (Sponge.State memory) {
        return Sponge.init(RATE, ROUNDS);
    }

    function absorb(Sponge.State memory s, bytes memory data) internal pure {
        Sponge.absorb(s, data);
    }

    function finalize(Sponge.State memory s) internal pure {
        Sponge.finalize(s, PAD_BYTE);
    }

    function squeeze(Sponge.State memory s, bytes memory out) internal pure {
        Sponge.squeeze(s, out);
    }

    function hash(bytes memory data, uint256 outLen) internal pure returns (bytes memory out) {
        Sponge.State memory s = init();
        absorb(s, data);
        finalize(s);
        out = new bytes(outLen);
        squeeze(s, out);
    }
}
