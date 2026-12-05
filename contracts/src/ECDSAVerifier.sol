// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title ECDSAVerifier
/// @notice Isolates the ecrecover portion of the V0 gas baseline.
contract ECDSAVerifier {
    error InvalidSignature();

    function verify(bytes32 digest, uint8 v, bytes32 r, bytes32 s, address expected) external returns (bool) {
        address recovered = ecrecover(digest, v, r, s);
        if (recovered == address(0) || recovered != expected) {
            revert InvalidSignature();
        }
        return true;
    }
}
