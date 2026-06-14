import { expect } from "chai";
import { network } from "hardhat";

describe("DEX Tokens", function () {
  it("deploys TokenA, TokenB, TokenC, and TokenD with initial supply", async function () {
    const { ethers } = await network.create();

    const [owner] = await ethers.getSigners();
    const supply = ethers.parseEther("1000000");

    const tokenA = await ethers.deployContract("TokenA", [supply]);
    const tokenB = await ethers.deployContract("TokenB", [supply]);
    const tokenC = await ethers.deployContract("TokenC", [supply]);
    const tokenD = await ethers.deployContract("TokenD", [supply]);

    expect(await tokenA.name()).to.equal("Dex Token A");
    expect(await tokenA.symbol()).to.equal("TKNA");
    expect(await tokenA.balanceOf(owner.address)).to.equal(supply);

    expect(await tokenB.name()).to.equal("Dex Token B");
    expect(await tokenB.symbol()).to.equal("TKNB");
    expect(await tokenB.balanceOf(owner.address)).to.equal(supply);

    expect(await tokenC.name()).to.equal("Dex Token C");
    expect(await tokenC.symbol()).to.equal("TKNC");
    expect(await tokenC.balanceOf(owner.address)).to.equal(supply);

    expect(await tokenD.name()).to.equal("Dex Token D");
    expect(await tokenD.symbol()).to.equal("TKND");
    expect(await tokenD.balanceOf(owner.address)).to.equal(supply);
  });
});
