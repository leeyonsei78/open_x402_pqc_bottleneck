// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {BatchCommitment} from "../src/BatchCommitment.sol";
import {ECDSAVerifier} from "../src/ECDSAVerifier.sol";
import {InsuranceSettlement} from "../src/InsuranceSettlement.sol";
import {MockUSDC} from "../src/MockUSDC.sol";
import {PQCVerifier} from "../src/PQCVerifier.sol";

interface M2ScriptVm {
    function envUint(string calldata name) external returns (uint256);
    function addr(uint256 privateKey) external returns (address);
    function sign(uint256 privateKey, bytes32 digest) external returns (uint8 v, bytes32 r, bytes32 s);
    function startBroadcast(uint256 privateKey) external;
    function stopBroadcast() external;
}

/// @notice Broadcast the V0–V3 local architecture gas samples.
/// @dev V1 calls PQCVerifier's explicitly labelled proxy workload.  It is not
///      a cryptographic ML-DSA/Falcon verifier; see the contract documentation.
contract M2GasScript {
    M2ScriptVm private constant vm = M2ScriptVm(address(uint160(uint256(keccak256("hevm cheat code")))));

    uint256 private constant PAYER_KEY = 0xA11CE00000000000000000000000000000000000000000000000000000000001;
    uint256 private constant PAYMENT_AMOUNT = 1_000_000;
    uint256 private constant COVERAGE_LIMIT = 100_000_000;
    uint256 private constant REPEATS = 3;

    struct V0Context {
        uint256 broadcasterKey;
        address payer;
        address broadcaster;
        MockUSDC token;
        InsuranceSettlement settlement;
        ECDSAVerifier ecdsaVerifier;
    }

    function run() external {
        uint256 broadcasterKey = vm.envUint("ANVIL_PRIVATE_KEY");
        address broadcaster = vm.addr(broadcasterKey);
        address payer = vm.addr(PAYER_KEY);

        vm.startBroadcast(broadcasterKey);
        MockUSDC token = new MockUSDC();
        InsuranceSettlement settlement = new InsuranceSettlement(address(token), broadcaster, 5_000_000);
        ECDSAVerifier ecdsaVerifier = new ECDSAVerifier();
        PQCVerifier pqcVerifier = new PQCVerifier();
        BatchCommitment batchCommitment = new BatchCommitment();
        token.mint(payer, COVERAGE_LIMIT);
        settlement.setPolicyCoverageLimit(keccak256("m2-policy"), COVERAGE_LIMIT);
        vm.stopBroadcast();

        V0Context memory v0 = V0Context(broadcasterKey, payer, broadcaster, token, settlement, ecdsaVerifier);
        for (uint256 repeat = 0; repeat < REPEATS; repeat++) {
            _broadcastV0(v0, repeat);
        }

        _broadcastV1(broadcasterKey, pqcVerifier);
        _broadcastV2(broadcasterKey, batchCommitment);
        _broadcastV3(broadcasterKey, batchCommitment);
    }

    function _broadcastV0(V0Context memory context, uint256 repeat) private {
        bytes32 nonce = keccak256(abi.encode("m2-v0-nonce", repeat));
        uint256 validAfter = block.timestamp > 0 ? block.timestamp - 1 : 0;
        uint256 validBefore = block.timestamp + 3_600;
        bytes32 structHash = keccak256(
            abi.encode(
                context.token.TRANSFER_WITH_AUTHORIZATION_TYPEHASH(),
                context.payer,
                context.broadcaster,
                PAYMENT_AMOUNT,
                validAfter,
                validBefore,
                nonce
            )
        );
        bytes32 digest = keccak256(abi.encodePacked("\x19\x01", context.token.DOMAIN_SEPARATOR(), structHash));
        (uint8 v, bytes32 r, bytes32 s) = vm.sign(PAYER_KEY, digest);

        vm.startBroadcast(context.broadcasterKey);
        context.ecdsaVerifier.verify(digest, v, r, s, context.payer);
        vm.stopBroadcast();

        InsuranceSettlement.TransferAuthorization memory authorization = InsuranceSettlement.TransferAuthorization(
            context.payer, context.broadcaster, PAYMENT_AMOUNT, validAfter, validBefore, nonce, v, r, s
        );
        vm.startBroadcast(context.broadcasterKey);
        context.settlement.settle(keccak256(abi.encode("m2-v0-claim", repeat)), keccak256("m2-policy"), authorization);
        vm.stopBroadcast();
    }

    function _broadcastV1(uint256 broadcasterKey, PQCVerifier verifier) private {
        _broadcastPQC(broadcasterKey, verifier, keccak256("ml-dsa-44"), 2_420, 1_312, 120);
        _broadcastPQC(broadcasterKey, verifier, keccak256("ml-dsa-65"), 3_309, 1_952, 180);
        _broadcastPQC(broadcasterKey, verifier, keccak256("falcon-512"), 655, 897, 70);
        _broadcastPQC(broadcasterKey, verifier, keccak256("hybrid"), 3_374, 1_985, 190);
    }

    function _broadcastPQC(
        uint256 broadcasterKey,
        PQCVerifier verifier,
        bytes32 scheme,
        uint256 signatureLength,
        uint256 publicKeyLength,
        uint256 workUnits
    ) private {
        for (uint256 repeat = 0; repeat < REPEATS; repeat++) {
            bytes memory message = abi.encode("m2-v1-message", scheme, repeat);
            bytes memory signature = new bytes(signatureLength);
            bytes memory publicKey = new bytes(publicKeyLength);
            vm.startBroadcast(broadcasterKey);
            verifier.verify(scheme, message, signature, publicKey, workUnits);
            vm.stopBroadcast();
        }
    }

    function _broadcastV2(uint256 broadcasterKey, BatchCommitment commitment) private {
        bytes32[4] memory schemes =
            [keccak256("ml-dsa-44"), keccak256("ml-dsa-65"), keccak256("falcon-512"), keccak256("hybrid")];
        for (uint256 schemeIndex = 0; schemeIndex < schemes.length; schemeIndex++) {
            for (uint256 repeat = 0; repeat < REPEATS; repeat++) {
                vm.startBroadcast(broadcasterKey);
                commitment.commitLeafForScheme(schemes[schemeIndex], _leaf(1, repeat, 0, schemes[schemeIndex]));
                vm.stopBroadcast();
            }
        }
    }

    function _broadcastV3(uint256 broadcasterKey, BatchCommitment commitment) private {
        uint256[3] memory counts = [uint256(10), uint256(50), uint256(100)];
        bytes32[4] memory schemes =
            [keccak256("ml-dsa-44"), keccak256("ml-dsa-65"), keccak256("falcon-512"), keccak256("hybrid")];
        for (uint256 countIndex = 0; countIndex < counts.length; countIndex++) {
            for (uint256 schemeIndex = 0; schemeIndex < schemes.length; schemeIndex++) {
                for (uint256 repeat = 0; repeat < REPEATS; repeat++) {
                    uint256 count = counts[countIndex];
                    bytes32 scheme = schemes[schemeIndex];
                    (bytes32 root, bytes32[] memory proof) = _rootAndProof(count, repeat, scheme);
                    bytes32 leaf = _leaf(count, repeat, 0, scheme);
                    vm.startBroadcast(broadcasterKey);
                    commitment.commitBatchForScheme(scheme, root, count, count * PAYMENT_AMOUNT);
                    vm.stopBroadcast();
                    vm.startBroadcast(broadcasterKey);
                    commitment.verifyAndRecordForScheme(scheme, root, leaf, 0, proof);
                    vm.stopBroadcast();
                }
            }
        }
    }

    function _leaf(uint256 count, uint256 repeat, uint256 index, bytes32 scheme) private pure returns (bytes32) {
        return keccak256(abi.encode("m2-leaf", count, repeat, index, scheme));
    }

    function _rootAndProof(uint256 count, uint256 repeat, bytes32 scheme)
        private
        pure
        returns (bytes32 root, bytes32[] memory proof)
    {
        uint256 width = 1;
        uint256 depth;
        while (width < count) {
            width *= 2;
            depth++;
        }
        bytes32[] memory level = new bytes32[](width);
        for (uint256 index = 0; index < count; index++) {
            level[index] = _leaf(count, repeat, index, scheme);
        }
        for (uint256 index = count; index < width; index++) {
            level[index] = level[count - 1];
        }
        proof = new bytes32[](depth);
        uint256 levelWidth = width;
        uint256 proofIndex;
        while (levelWidth > 1) {
            proof[proofIndex] = level[1];
            proofIndex++;
            bytes32[] memory nextLevel = new bytes32[](levelWidth / 2);
            for (uint256 index = 0; index < levelWidth; index += 2) {
                nextLevel[index / 2] = keccak256(abi.encodePacked(level[index], level[index + 1]));
            }
            level = nextLevel;
            levelWidth /= 2;
        }
        root = level[0];
    }
}
