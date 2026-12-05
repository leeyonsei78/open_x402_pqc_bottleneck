// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {TestBase} from "./TestBase.sol";
import {MLDSA65} from "../lib/veripq/src/mldsa/MLDSA65.sol";

/// @notice Local harness for the pinned VeriPQ ML-DSA-65 ACVP vectors.
interface JsonVm {
    function readFile(string calldata path) external returns (string memory);

    function parseJsonBytes(string calldata json, string calldata key) external returns (bytes memory);

    function parseJsonBool(string calldata json, string calldata key) external returns (bool);

    function toString(uint256 value) external pure returns (string memory);
}

contract VeriPQMLDSA65KATTest is TestBase {
    event RealPQCGas(string scheme, uint256 gasUsed);
    event RealPQCGasVector(string scheme, uint256 vectorIndex, uint256 gasUsed);
    event NegativePQCTests(string scheme, uint256 count);
    event KATVectorsVerified(string scheme, uint256 count);

    string internal constant VECTOR_FILE = "test/vectors/ml_dsa_65_verify.json";
    JsonVm internal constant jsonVm = JsonVm(address(uint160(uint256(keccak256("hevm cheat code")))));

    function _vector(uint256 index)
        internal
        returns (bytes memory pk, bytes memory message, bytes memory ctx, bytes memory sig)
    {
        string memory json = jsonVm.readFile(VECTOR_FILE);
        string memory at = string.concat("[", jsonVm.toString(index), "]");
        pk = jsonVm.parseJsonBytes(json, string.concat(at, ".pkey"));
        message = jsonVm.parseJsonBytes(json, string.concat(at, ".msg"));
        ctx = jsonVm.parseJsonBytes(json, string.concat(at, ".ctx"));
        sig = jsonVm.parseJsonBytes(json, string.concat(at, ".sig"));
    }

    function test_valid_kats() public {
        uint256[3] memory indices;
        indices[0] = 0;
        indices[1] = 4;
        indices[2] = 6;

        for (uint256 i = 0; i < indices.length; i++) {
            (bytes memory pk, bytes memory message, bytes memory ctx, bytes memory sig) = _vector(indices[i]);
            assertTrue(MLDSA65.verify(pk, message, sig, ctx));
        }

        emit KATVectorsVerified("ml-dsa-65", indices.length);
    }

    function test_negative_mutations() public {
        (bytes memory pk, bytes memory message, bytes memory ctx, bytes memory sig) = _vector(0);
        message[0] = bytes1(uint8(message[0]) ^ uint8(1));
        assertFalse(MLDSA65.verify(pk, message, sig, ctx));

        (pk, message, ctx, sig) = _vector(0);
        sig[0] = bytes1(uint8(sig[0]) ^ uint8(1));
        assertFalse(MLDSA65.verify(pk, message, sig, ctx));

        (pk, message, ctx, sig) = _vector(0);
        pk[0] = bytes1(uint8(pk[0]) ^ uint8(1));
        assertFalse(MLDSA65.verify(pk, message, sig, ctx));

        emit NegativePQCTests("ml-dsa-65", 3);
    }

    function _measureGas(uint256 vectorIndex) internal returns (uint256 gasUsed) {
        (bytes memory pk, bytes memory message, bytes memory ctx, bytes memory sig) = _vector(vectorIndex);
        uint256 gasStart = gasleft();
        bool verified = MLDSA65.verify(pk, message, sig, ctx);
        gasUsed = gasStart - gasleft();

        assertTrue(verified);
        emit RealPQCGasVector("ml-dsa-65", vectorIndex, gasUsed);
    }

    function test_gas() public {
        (bytes memory pk, bytes memory message, bytes memory ctx, bytes memory sig) = _vector(0);
        uint256 gasStart = gasleft();
        bool verified = MLDSA65.verify(pk, message, sig, ctx);
        uint256 gasUsed = gasStart - gasleft();

        assertTrue(verified);
        emit RealPQCGasVector("ml-dsa-65", 0, gasUsed);
        emit RealPQCGas("ml-dsa-65", gasUsed);
    }

    function test_gas_vector_4() public {
        _measureGas(4);
    }

    function test_gas_vector_6() public {
        _measureGas(6);
    }

    /// @notice Drive every vector in the file against its `expected` flag.
    /// @dev The file ships 3 valid (expected=true) and 12 curated adversarial
    ///      (expected=false) vectors whose `reason` targets the hint, z-norm,
    ///      commitment, and message rejection paths. This asserts the verifier
    ///      accepts exactly the valid ones and rejects every adversarial one,
    ///      so the structured rejection branches are covered by known answers.
    uint256 internal constant VECTOR_COUNT = 15;

    function test_all_expected_vectors() public {
        uint256 accepted = 0;
        uint256 rejected = 0;

        // Read the (large) vector file once per index only; EVM memory is not
        // reclaimed within a call, so a second read per iteration would expand
        // memory quadratically and run the test out of gas.
        for (uint256 i = 0; i < VECTOR_COUNT; i++) {
            string memory json = jsonVm.readFile(VECTOR_FILE);
            string memory at = string.concat("[", jsonVm.toString(i), "]");
            bytes memory pk = jsonVm.parseJsonBytes(json, string.concat(at, ".pkey"));
            bytes memory message = jsonVm.parseJsonBytes(json, string.concat(at, ".msg"));
            bytes memory ctx = jsonVm.parseJsonBytes(json, string.concat(at, ".ctx"));
            bytes memory sig = jsonVm.parseJsonBytes(json, string.concat(at, ".sig"));
            bool expected = jsonVm.parseJsonBool(json, string.concat(at, ".expected"));

            bool got = MLDSA65.verify(pk, message, sig, ctx);
            assertTrue(got == expected);
            if (expected) {
                accepted++;
            } else {
                rejected++;
            }
        }

        assertEq(accepted, 3);
        assertEq(rejected, 12);
        emit KATVectorsVerified("ml-dsa-65", accepted);
        emit NegativePQCTests("ml-dsa-65", rejected);
    }

    /// @notice Malformed-input and boundary rejections return false, not revert.
    function test_boundary_rejections() public {
        (bytes memory pk, bytes memory message, bytes memory ctx, bytes memory sig) = _vector(0);

        // Baseline: the unmodified vector still verifies.
        assertTrue(MLDSA65.verify(pk, message, sig, ctx));

        // Wrong public-key length.
        assertFalse(MLDSA65.verify(new bytes(10), message, sig, ctx));

        // Wrong signature length (truncated by one byte).
        bytes memory shortSig = new bytes(sig.length - 1);
        for (uint256 i = 0; i < shortSig.length; i++) {
            shortSig[i] = sig[i];
        }
        assertFalse(MLDSA65.verify(pk, message, shortSig, ctx));

        // Context longer than the 255-byte maximum is rejected before hashing.
        assertFalse(MLDSA65.verify(pk, message, sig, new bytes(256)));
    }
}
