import { expect } from "chai";
import { network } from "hardhat";

describe("ConstantSumPool", function () {
  it("adds liquidity and performs a near 1-to-1 token swap", async function () {
    const { ethers } = await network.create();

    const [owner] = await ethers.getSigners();
    const supply = ethers.parseEther("1000000");

    const tokenA = await ethers.deployContract("TokenA", [supply]);
    const tokenB = await ethers.deployContract("TokenB", [supply]);

    const pool = await ethers.deployContract("ConstantSumPool", [
      await tokenA.getAddress(),
      await tokenB.getAddress(),
    ]);

    const amountA = ethers.parseEther("1000");
    const amountB = ethers.parseEther("1000");

    await tokenA.approve(await pool.getAddress(), amountA);
    await tokenB.approve(await pool.getAddress(), amountB);
    await pool.addLiquidity(amountA, amountB);

    const swapIn = ethers.parseEther("10");
    const expectedOut = await pool.getAmountOut(await tokenA.getAddress(), swapIn);

    expect(expectedOut).to.equal(ethers.parseEther("9.97"));

    await tokenA.approve(await pool.getAddress(), swapIn);

    const beforeB = await tokenB.balanceOf(owner.address);
    await pool.swap(await tokenA.getAddress(), swapIn, expectedOut);
    const afterB = await tokenB.balanceOf(owner.address);

    expect(afterB - beforeB).to.equal(expectedOut);
  });
});
