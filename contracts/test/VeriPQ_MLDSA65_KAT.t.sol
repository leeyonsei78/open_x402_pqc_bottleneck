// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {TestBase} from "./TestBase.sol";
import {MLDSA65} from "../lib/veripq/src/mldsa/MLDSA65.sol";

/// @notice Local harness for the pinned VeriPQ ML-DSA-65 ACVP vectors.
interface JsonVm {
    function readFile(string calldata path) external returns (string memory);

    function parseJsonBytes(string calldata json, string calldata key) external returns (bytes memory);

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
}
