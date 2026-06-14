// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

import "@openzeppelin/contracts/token/ERC20/IERC20.sol";

interface IPool {
    function token0() external view returns (address);
    function token1() external view returns (address);
    function addLiquidity(uint256 amount0, uint256 amount1) external returns (uint256);
    function removeLiquidity(uint256 share) external returns (uint256, uint256);
    function getAmountOut(address inputToken, uint256 amountIn) external view returns (uint256);
    function swap(address inputToken, uint256 amountIn, uint256 minAmountOut) external returns (uint256);
}

contract Router {
    function quote(
        address pool,
        address inputToken,
        uint256 amountIn
    ) external view returns (uint256) {
        return IPool(pool).getAmountOut(inputToken, amountIn);
    }

    function addLiquidity(
        address pool,
        uint256 amount0,
        uint256 amount1
    ) external returns (uint256 share) {
        address token0 = IPool(pool).token0();
        address token1 = IPool(pool).token1();

        IERC20(token0).transferFrom(msg.sender, address(this), amount0);
        IERC20(token1).transferFrom(msg.sender, address(this), amount1);

        IERC20(token0).approve(pool, amount0);
        IERC20(token1).approve(pool, amount1);

        share = IPool(pool).addLiquidity(amount0, amount1);
    }

    function removeLiquidity(
        address pool,
        uint256 share
    ) external returns (uint256 amount0, uint256 amount1) {
        (amount0, amount1) = IPool(pool).removeLiquidity(share);

        address token0 = IPool(pool).token0();
        address token1 = IPool(pool).token1();

        IERC20(token0).transfer(msg.sender, amount0);
        IERC20(token1).transfer(msg.sender, amount1);
    }

    function swapExactTokensForTokensMultiHop(
        address[] calldata pools,
        address[] calldata path,
        uint256 amountIn,
        uint256 minAmountOut
    ) external returns (uint256 amountOut) {
        require(pools.length > 0, "NO_POOLS");
        require(path.length == pools.length + 1, "INVALID_PATH");

        IERC20(path[0]).transferFrom(msg.sender, address(this), amountIn);

        uint256 currentAmount = amountIn;

        for (uint256 i = 0; i < pools.length; i++) {
            IERC20(path[i]).approve(pools[i], currentAmount);
            currentAmount = IPool(pools[i]).swap(path[i], currentAmount, 0);
        }

        amountOut = currentAmount;
        require(amountOut >= minAmountOut, "SLIPPAGE_EXCEEDED");

        IERC20(path[path.length - 1]).transfer(msg.sender, amountOut);
    }

    function swapExactTokensForTokens(
        address pool,
        address inputToken,
        uint256 amountIn,
        uint256 minAmountOut
    ) external returns (uint256 amountOut) {
        IERC20(inputToken).transferFrom(msg.sender, address(this), amountIn);
        IERC20(inputToken).approve(pool, amountIn);

        amountOut = IPool(pool).swap(inputToken, amountIn, minAmountOut);

        address token0 = IPool(pool).token0();
        address token1 = IPool(pool).token1();
        address outputToken = inputToken == token0 ? token1 : token0;

        IERC20(outputToken).transfer(msg.sender, amountOut);
    }
}
