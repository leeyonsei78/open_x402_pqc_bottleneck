// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {ZKNOX_dilithium} from "zknox-ethdilithium/ZKNOX_dilithium.sol";
import {decompress_KAT} from "zknox-ethfalcon/ZKNOX_falcon_encodings.sol";
import {_ZKNOX_NTT_Compact} from "zknox-ethfalcon/ZKNOX_falcon_utils.sol";
import {_ZKNOX_NTTFW_vectorized} from "zknox-ethfalcon/ZKNOX_NTT_falcon.sol";
import {MLDSA65} from "veripq/mldsa/MLDSA65.sol";

/// @title TxGasHarness
/// @notice Benchmark-only wrapper for end-to-end transaction gas decomposition
///         (JISA revision v2, `benchmarks/pqc_gas_tx_decompose.py`).
/// @dev NOT audited and NOT a production verifier. It calls the same vendored,
///      experimental Solidity ports whose `gasleft()` deltas are recorded in
///      `paper/artifacts/pqc_gas_real.csv`, but as externally callable
///      transactions so that the transaction base cost, calldata gas, EIP-7623
///      floor, and ABI decoding are included in the receipt.
///
///      * ML-DSA-44: `ZKNOX_dilithium.verify(pk, m, signature, ctx)` (the same
///        4-argument overload as the KAT test; `pk` is a 20-byte SSTORE2
///        pointer registered once with `ZKNOX_dilithium.setKey`).
///      * ML-DSA-65: VeriPQ `MLDSA65.verify(pk, message, sig, ctx)` inlined;
///        the full public key and signature travel in calldata.
///      * Falcon-512: measured directly against `ZKNOX_falcon.verify(h, salt,
///        s2, ntth)`; `falconInputs` derives those arguments off-chain from
///        the committed NIST KAT vector.
contract TxGasHarness {
    /// @notice Verify an ML-DSA-44 signature through the ZKNOX verifier.
    /// @param verifier Deployed `ZKNOX_dilithium` contract address.
    /// @param pkPointer 20-byte SSTORE2 pointer returned by `setKey`.
    /// @param message Message bytes (the committed KAT message is 33 bytes).
    /// @param signature 2,420-byte compact ML-DSA-44 signature.
    function verifyMLDSA44(address verifier, bytes calldata pkPointer, bytes calldata message, bytes calldata signature)
        external
        returns (bool)
    {
        return ZKNOX_dilithium(verifier).verify(pkPointer, message, signature, "");
    }

    /// @notice Verify an ML-DSA-65 signature with the VeriPQ library verifier.
    /// @dev The public key, signature, message, and context are taken directly
    ///      from transaction calldata (no on-chain key registration).
    function verifyMLDSA65(bytes calldata pk, bytes calldata message, bytes calldata sig, bytes calldata ctx)
        external
        returns (bool)
    {
        return MLDSA65.verify(pk, message, sig, ctx);
    }

    /// @notice Derive the compact Falcon-512 public key (`ntth`), compact
    ///         signature (`cs2`), salt, and message from a NIST KAT vector.
    /// @dev View-only helper used off-chain (`eth_call`) by the benchmark
    ///      driver to build the `ZKNOX_falcon.verify` transaction calldata. It
    ///      runs the same decompression as the KAT test, so the measured
    ///      transaction consumes the committed KAT vector without duplicating
    ///      its bytes in a new file.
    /// @param pk NIST-compressed public key (897 bytes, starts with 0x09).
    /// @param sm `sig_len(2) || salt(40) || message(mlen) || 0x29 || compressed s2`.
    /// @param mlen Message length in bytes.
    function falconInputs(bytes calldata pk, bytes calldata sm, uint256 mlen)
        external
        pure
        returns (bytes memory salt, uint256[] memory cs2, uint256[] memory ntth, bytes memory message)
    {
        uint256[] memory kpub;
        uint256[] memory s2;
        (kpub, s2, salt, message) = decompress_KAT(pk, sm, mlen);
        ntth = _ZKNOX_NTT_Compact(_ZKNOX_NTTFW_vectorized(kpub));
        cs2 = _ZKNOX_NTT_Compact(s2);
    }
}
