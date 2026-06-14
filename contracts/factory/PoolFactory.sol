// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

import "../pools/ConstantProductPool.sol";
import "../pools/ConstantSumPool.sol";
import "../pools/HybridPool.sol";

contract PoolFactory {
    enum PoolType {
        CONSTANT_PRODUCT,
        CONSTANT_SUM,
        HYBRID
    }

    event PoolCreated(
        address indexed token0,
        address indexed token1,
        address pool,
        PoolType poolType
    );

    address[] public allPools;

    function allPoolsLength() external view returns (uint256) {
        return allPools.length;
    }

    function createPool(
        address token0,
        address token1,
        PoolType poolType
    ) external returns (address pool) {
        require(token0 != token1, "IDENTICAL_TOKENS");
        require(token0 != address(0) && token1 != address(0), "ZERO_ADDRESS");

        if (poolType == PoolType.CONSTANT_PRODUCT) {
            pool = address(new ConstantProductPool(token0, token1));
        } else if (poolType == PoolType.CONSTANT_SUM) {
            pool = address(new ConstantSumPool(token0, token1));
        } else {
            pool = address(new HybridPool(token0, token1));
        }

        allPools.push(pool);

        emit PoolCreated(token0, token1, pool, poolType);
    }
}
