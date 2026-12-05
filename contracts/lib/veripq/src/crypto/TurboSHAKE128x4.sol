// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Sponge4} from "./Sponge4.sol";
import {TurboSHAKE128} from "./TurboSHAKE128.sol";

/// @dev Four independent TurboSHAKE128 instances driven in lockstep, one per 64-bit field of a 256-bit EVM word.
/// Same as SHAKE128x4 except the number of rounds.
library TurboSHAKE128x4 {
    uint256 internal constant RATE = TurboSHAKE128.RATE;
    uint256 internal constant ROUNDS = TurboSHAKE128.ROUNDS;
    uint8 internal constant PAD_BYTE = TurboSHAKE128.PAD_BYTE;

    // Must match Sponge4.WAYS. Solidity rejects a cross-library constant as an array length.
    uint256 internal constant WAYS = 4;

    function init() internal pure returns (Sponge4.State memory) {
        return Sponge4.init(RATE, ROUNDS);
    }

    function absorb(Sponge4.State memory s, bytes[WAYS] memory data) internal pure {
        Sponge4.absorb(s, data);
    }

    function finalize(Sponge4.State memory s) internal pure {
        Sponge4.finalize(s, PAD_BYTE);
    }

    function squeeze(Sponge4.State memory s, bytes[WAYS] memory out) internal pure {
        Sponge4.squeeze(s, out);
    }
}
