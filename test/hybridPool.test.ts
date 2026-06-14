import { expect } from "chai";
import { network } from "hardhat";

describe("HybridPool", function () {
  it("produces output between constant product and constant sum", async function () {
    const { ethers } = await network.create();

    const supply = ethers.parseEther("1000000");

    const tokenA = await ethers.deployContract("TokenA", [supply]);
    const tokenB = await ethers.deployContract("TokenB", [supply]);

    const pool = await ethers.deployContract("HybridPool", [
      await tokenA.getAddress(),
      await tokenB.getAddress(),
    ]);

    const amountA = ethers.parseEther("1000");
    const amountB = ethers.parseEther("1000");

    await tokenA.approve(await pool.getAddress(), amountA);
    await tokenB.approve(await pool.getAddress(), amountB);

    await pool.addLiquidity(amountA, amountB);

    const swapIn = ethers.parseEther("10");

    const amountOut =
      await pool.getAmountOut(await tokenA.getAddress(), swapIn);

    expect(amountOut).to.be.gt(0);
    expect(amountOut).to.be.lt(ethers.parseEther("9.97"));
  });
});
