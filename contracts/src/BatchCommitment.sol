// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title BatchCommitment
/// @notice Local-only V2/V3 commitment and Merkle inclusion boundary.
contract BatchCommitment {
    mapping(bytes32 => bool) public committedLeaves;
    mapping(bytes32 => bool) public committedRoots;

    error InvalidProof();

    event LeafCommitted(bytes32 indexed leaf);
    event SchemeLeafCommitted(bytes32 indexed scheme, bytes32 indexed leaf);
    event BatchCommitted(bytes32 indexed root, uint256 count, uint256 totalValue);
    event SchemeBatchCommitted(bytes32 indexed scheme, bytes32 indexed root, uint256 count, uint256 totalValue);
    event InclusionVerified(bytes32 indexed root, bytes32 indexed leaf, uint256 index);
    event SchemeInclusionVerified(bytes32 indexed scheme, bytes32 indexed root, bytes32 indexed leaf, uint256 index);

    function commitLeaf(bytes32 leaf) external {
        committedLeaves[leaf] = true;
        emit LeafCommitted(leaf);
    }

    function commitLeafForScheme(bytes32 scheme, bytes32 leaf) external {
        committedLeaves[leaf] = true;
        emit SchemeLeafCommitted(scheme, leaf);
    }

    function commitBatch(bytes32 root, uint256 count, uint256 totalValue) external {
        committedRoots[root] = true;
        emit BatchCommitted(root, count, totalValue);
    }

    function commitBatchForScheme(bytes32 scheme, bytes32 root, uint256 count, uint256 totalValue) external {
        committedRoots[root] = true;
        emit SchemeBatchCommitted(scheme, root, count, totalValue);
    }

    function verifyInclusion(bytes32 root, bytes32 leaf, uint256 index, bytes32[] calldata proof)
        public
        pure
        returns (bool)
    {
        bytes32 computed = leaf;
        for (uint256 position = 0; position < proof.length; position++) {
            bytes32 sibling = proof[position];
            if ((index & 1) == 0) {
                computed = keccak256(abi.encodePacked(computed, sibling));
            } else {
                computed = keccak256(abi.encodePacked(sibling, computed));
            }
            index >>= 1;
        }
        return computed == root;
    }

    function verifyAndRecord(bytes32 root, bytes32 leaf, uint256 index, bytes32[] calldata proof)
        external
        returns (bool)
    {
        if (!verifyInclusion(root, leaf, index, proof)) {
            revert InvalidProof();
        }
        emit InclusionVerified(root, leaf, index);
        return true;
    }

    function verifyAndRecordForScheme(
        bytes32 scheme,
        bytes32 root,
        bytes32 leaf,
        uint256 index,
        bytes32[] calldata proof
    ) external returns (bool) {
        if (!verifyInclusion(root, leaf, index, proof)) {
            revert InvalidProof();
        }
        emit SchemeInclusionVerified(scheme, root, leaf, index);
        return true;
    }
}
