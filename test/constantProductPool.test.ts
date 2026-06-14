import { expect } from "chai";
import { network } from "hardhat";

describe("ConstantProductPool", function () {
  it("adds liquidity and performs a token swap", async function () {
    const { ethers } = await network.create();

    const [owner] = await ethers.getSigners();

    const supply = ethers.parseEther("1000000");

    const tokenA = await ethers.deployContract("TokenA", [supply]);
    const tokenB = await ethers.deployContract("TokenB", [supply]);

    const pool = await ethers.deployContract("ConstantProductPool", [
      await tokenA.getAddress(),
      await tokenB.getAddress(),
    ]);

    const amountA = ethers.parseEther("1000");
    const amountB = ethers.parseEther("1000");

    await tokenA.approve(await pool.getAddress(), amountA);
    await tokenB.approve(await pool.getAddress(), amountB);

    await pool.addLiquidity(amountA, amountB);

    expect(await pool.reserve0()).to.equal(amountA);
    expect(await pool.reserve1()).to.equal(amountB);

    const swapIn = ethers.parseEther("10");
    const expectedOut = await pool.getAmountOut(await tokenA.getAddress(), swapIn);

    await tokenA.approve(await pool.getAddress(), swapIn);

    const beforeB = await tokenB.balanceOf(owner.address);

    await pool.swap(await tokenA.getAddress(), swapIn, expectedOut);

    const afterB = await tokenB.balanceOf(owner.address);

    expect(afterB - beforeB).to.equal(expectedOut);
  });
});
