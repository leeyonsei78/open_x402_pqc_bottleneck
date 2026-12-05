// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {BatchCommitment} from "../src/BatchCommitment.sol";
import {ECDSAVerifier} from "../src/ECDSAVerifier.sol";
import {PQCVerifier} from "../src/PQCVerifier.sol";
import {TestBase} from "./TestBase.sol";

contract PQCArchitectureTest is TestBase {
    function testPQCWorkloadAcceptsDeterministicInput() public {
        PQCVerifier verifier = new PQCVerifier();
        bool accepted = verifier.verify(keccak256("ml-dsa-65"), bytes("message"), new bytes(3_309), new bytes(1_952), 4);
        assertTrue(accepted);
    }

    function testECDSAVerifierRecoversExpectedSigner() public {
        ECDSAVerifier verifier = new ECDSAVerifier();
        uint256 privateKey = 0xA11CE00000000000000000000000000000000000000000000000000000000001;
        bytes32 digest = keccak256("v0-digest");
        (uint8 v, bytes32 r, bytes32 s) = vm.sign(privateKey, digest);
        assertTrue(verifier.verify(digest, v, r, s, vm.addr(privateKey)));
    }

    function testMerkleInclusionProof() public {
        BatchCommitment commitment = new BatchCommitment();
        bytes32 leaf = keccak256("leaf-0");
        bytes32 sibling = keccak256("leaf-1");
        bytes32 root = keccak256(abi.encodePacked(leaf, sibling));
        bytes32[] memory proof = new bytes32[](1);
        proof[0] = sibling;

        assertTrue(commitment.verifyInclusion(root, leaf, 0, proof));
        assertTrue(commitment.verifyAndRecord(root, leaf, 0, proof));
    }
}
