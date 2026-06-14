// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

import "@openzeppelin/contracts/token/ERC20/IERC20.sol";

contract HybridPool {
    address public token0;
    address public token1;

    uint256 public reserve0;
    uint256 public reserve1;

    uint256 public totalShares;
    mapping(address => uint256) public shares;

    constructor(address _token0, address _token1) {
        require(_token0 != _token1, "IDENTICAL_TOKENS");
        require(_token0 != address(0) && _token1 != address(0), "ZERO_ADDRESS");

        token0 = _token0;
        token1 = _token1;
    }

    function _sqrt(uint256 y) internal pure returns (uint256 z) {
        if (y > 3) {
            z = y;
            uint256 x = y / 2 + 1;
            while (x < z) {
                z = x;
                x = (y / x + x) / 2;
            }
        } else if (y != 0) {
            z = 1;
        }
    }

    function _min(uint256 x, uint256 y) internal pure returns (uint256) {
        return x <= y ? x : y;
    }

    function addLiquidity(uint256 amount0, uint256 amount1) external returns (uint256 share) {
        require(amount0 > 0 && amount1 > 0, "INVALID_AMOUNTS");

        if (totalShares == 0) {
            share = _sqrt(amount0 * amount1);
        } else {
            share = _min(
                (amount0 * totalShares) / reserve0,
                (amount1 * totalShares) / reserve1
            );
        }

        require(share > 0, "ZERO_SHARE");

        IERC20(token0).transferFrom(msg.sender, address(this), amount0);
        IERC20(token1).transferFrom(msg.sender, address(this), amount1);

        reserve0 += amount0;
        reserve1 += amount1;

        shares[msg.sender] += share;
        totalShares += share;
    }

    function removeLiquidity(uint256 share) external returns (uint256 amount0, uint256 amount1) {
        require(share > 0, "INVALID_SHARE");
        require(shares[msg.sender] >= share, "INSUFFICIENT_SHARES");

        amount0 = (share * reserve0) / totalShares;
        amount1 = (share * reserve1) / totalShares;

        shares[msg.sender] -= share;
        totalShares -= share;

        reserve0 -= amount0;
        reserve1 -= amount1;

        IERC20(token0).transfer(msg.sender, amount0);
        IERC20(token1).transfer(msg.sender, amount1);
    }

    function getAmountOut(address inputToken, uint256 amountIn) public view returns (uint256) {
        require(inputToken == token0 || inputToken == token1, "INVALID_TOKEN");
        require(amountIn > 0, "INVALID_AMOUNT");

        bool isToken0 = inputToken == token0;

        uint256 reserveIn = isToken0 ? reserve0 : reserve1;
        uint256 reserveOut = isToken0 ? reserve1 : reserve0;

        require(reserveIn > 0 && reserveOut > 0, "NO_LIQUIDITY");

        uint256 amountInWithFeeProduct = amountIn * 997;
        uint256 constantProductOut = (amountInWithFeeProduct * reserveOut) / ((reserveIn * 1000) + amountInWithFeeProduct);

        uint256 constantSumOut = (amountIn * 997) / 1000;
        if (constantSumOut > reserveOut) {
            constantSumOut = reserveOut;
        }

        return (constantProductOut + constantSumOut) / 2;
    }

    function swap(address inputToken, uint256 amountIn, uint256 minAmountOut) external returns (uint256 amountOut) {
        require(inputToken == token0 || inputToken == token1, "INVALID_TOKEN");

        bool isToken0 = inputToken == token0;
        address outputToken = isToken0 ? token1 : token0;

        amountOut = getAmountOut(inputToken, amountIn);
        require(amountOut >= minAmountOut, "SLIPPAGE_EXCEEDED");

        IERC20(inputToken).transferFrom(msg.sender, address(this), amountIn);
        IERC20(outputToken).transfer(msg.sender, amountOut);

        if (isToken0) {
            reserve0 += amountIn;
            reserve1 -= amountOut;
        } else {
            reserve1 += amountIn;
            reserve0 -= amountOut;
        }
    }
}
