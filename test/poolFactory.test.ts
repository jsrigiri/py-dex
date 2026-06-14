import { expect } from "chai";
import { network } from "hardhat";

describe("PoolFactory", function () {
  it("creates constant product, constant sum, and hybrid pools", async function () {
    const { ethers } = await network.create();

    const supply = ethers.parseEther("1000000");

    const tokenA = await ethers.deployContract("TokenA", [supply]);
    const tokenB = await ethers.deployContract("TokenB", [supply]);
    const tokenC = await ethers.deployContract("TokenC", [supply]);
    const tokenD = await ethers.deployContract("TokenD", [supply]);

    const factory = await ethers.deployContract("PoolFactory");

    await factory.createPool(await tokenA.getAddress(), await tokenB.getAddress(), 0);
    await factory.createPool(await tokenA.getAddress(), await tokenB.getAddress(), 1);
    await factory.createPool(await tokenA.getAddress(), await tokenB.getAddress(), 2);

    await factory.createPool(await tokenB.getAddress(), await tokenD.getAddress(), 0);
    await factory.createPool(await tokenC.getAddress(), await tokenD.getAddress(), 0);

    expect(await factory.allPoolsLength()).to.equal(5);
  });
});
