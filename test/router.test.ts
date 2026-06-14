import { expect } from "chai";
import { network } from "hardhat";

describe("Router", function () {
  it("adds liquidity and swaps through the router", async function () {
    const { ethers } = await network.create();

    const [owner] = await ethers.getSigners();

    const supply = ethers.parseEther("1000000");

    const tokenA = await ethers.deployContract("TokenA", [supply]);
    const tokenB = await ethers.deployContract("TokenB", [supply]);

    const pool = await ethers.deployContract("ConstantProductPool", [
      await tokenA.getAddress(),
      await tokenB.getAddress(),
    ]);

    const router = await ethers.deployContract("Router");

    const amountA = ethers.parseEther("1000");
    const amountB = ethers.parseEther("1000");

    await tokenA.approve(await router.getAddress(), amountA);
    await tokenB.approve(await router.getAddress(), amountB);

    await router.addLiquidity(await pool.getAddress(), amountA, amountB);

    expect(await pool.reserve0()).to.equal(amountA);
    expect(await pool.reserve1()).to.equal(amountB);

    const swapIn = ethers.parseEther("10");
    const expectedOut = await router.quote(
      await pool.getAddress(),
      await tokenA.getAddress(),
      swapIn
    );

    await tokenA.approve(await router.getAddress(), swapIn);

    const beforeB = await tokenB.balanceOf(owner.address);

    await router.swapExactTokensForTokens(
      await pool.getAddress(),
      await tokenA.getAddress(),
      swapIn,
      expectedOut
    );

    const afterB = await tokenB.balanceOf(owner.address);

    expect(afterB - beforeB).to.equal(expectedOut);
  });

  it("removes liquidity through the router", async function () {
    const { ethers } = await network.create();

    const [owner] = await ethers.getSigners();

    const supply = ethers.parseEther("1000000");

    const tokenA = await ethers.deployContract("TokenA", [supply]);
    const tokenB = await ethers.deployContract("TokenB", [supply]);

    const pool = await ethers.deployContract("ConstantProductPool", [
      await tokenA.getAddress(),
      await tokenB.getAddress(),
    ]);

    const router = await ethers.deployContract("Router");

    const amountA = ethers.parseEther("1000");
    const amountB = ethers.parseEther("1000");

    await tokenA.approve(await router.getAddress(), amountA);
    await tokenB.approve(await router.getAddress(), amountB);

    await router.addLiquidity(await pool.getAddress(), amountA, amountB);

    const routerShares = await pool.shares(await router.getAddress());
    expect(routerShares).to.be.gt(0);

    const beforeA = await tokenA.balanceOf(owner.address);
    const beforeB = await tokenB.balanceOf(owner.address);

    await router.removeLiquidity(await pool.getAddress(), routerShares);

    const afterA = await tokenA.balanceOf(owner.address);
    const afterB = await tokenB.balanceOf(owner.address);

    expect(afterA).to.be.gt(beforeA);
    expect(afterB).to.be.gt(beforeB);
    expect(await pool.reserve0()).to.equal(0);
    expect(await pool.reserve1()).to.equal(0);
  });


  it("performs a multi-hop swap through the router", async function () {
    const { ethers } = await network.create();

    const [owner] = await ethers.getSigners();
    const supply = ethers.parseEther("1000000");

    const tokenA = await ethers.deployContract("TokenA", [supply]);
    const tokenB = await ethers.deployContract("TokenB", [supply]);
    const tokenC = await ethers.deployContract("TokenC", [supply]);

    const poolAB = await ethers.deployContract("ConstantProductPool", [
      await tokenA.getAddress(),
      await tokenB.getAddress(),
    ]);

    const poolBC = await ethers.deployContract("ConstantProductPool", [
      await tokenB.getAddress(),
      await tokenC.getAddress(),
    ]);

    const router = await ethers.deployContract("Router");

    const liq = ethers.parseEther("1000");

    await tokenA.approve(await router.getAddress(), liq);
    await tokenB.approve(await router.getAddress(), liq);
    await router.addLiquidity(await poolAB.getAddress(), liq, liq);

    await tokenB.approve(await router.getAddress(), liq);
    await tokenC.approve(await router.getAddress(), liq);
    await router.addLiquidity(await poolBC.getAddress(), liq, liq);

    const swapIn = ethers.parseEther("10");

    await tokenA.approve(await router.getAddress(), swapIn);

    const beforeC = await tokenC.balanceOf(owner.address);

    await router.swapExactTokensForTokensMultiHop(
      [await poolAB.getAddress(), await poolBC.getAddress()],
      [await tokenA.getAddress(), await tokenB.getAddress(), await tokenC.getAddress()],
      swapIn,
      0
    );

    const afterC = await tokenC.balanceOf(owner.address);

    expect(afterC).to.be.gt(beforeC);
  });


  it("performs an alternate multi-hop swap A -> B -> D -> C", async function () {
    const { ethers } = await network.create();

    const [owner] = await ethers.getSigners();
    const supply = ethers.parseEther("1000000");

    const tokenA = await ethers.deployContract("TokenA", [supply]);
    const tokenB = await ethers.deployContract("TokenB", [supply]);
    const tokenC = await ethers.deployContract("TokenC", [supply]);
    const tokenD = await ethers.deployContract("TokenD", [supply]);

    const poolAB = await ethers.deployContract("ConstantProductPool", [
      await tokenA.getAddress(),
      await tokenB.getAddress(),
    ]);

    const poolBD = await ethers.deployContract("ConstantProductPool", [
      await tokenB.getAddress(),
      await tokenD.getAddress(),
    ]);

    const poolCD = await ethers.deployContract("ConstantProductPool", [
      await tokenC.getAddress(),
      await tokenD.getAddress(),
    ]);

    const router = await ethers.deployContract("Router");
    const liq = ethers.parseEther("1000");

    await tokenA.approve(await router.getAddress(), liq);
    await tokenB.approve(await router.getAddress(), liq);
    await router.addLiquidity(await poolAB.getAddress(), liq, liq);

    await tokenB.approve(await router.getAddress(), liq);
    await tokenD.approve(await router.getAddress(), liq);
    await router.addLiquidity(await poolBD.getAddress(), liq, liq);

    await tokenC.approve(await router.getAddress(), liq);
    await tokenD.approve(await router.getAddress(), liq);
    await router.addLiquidity(await poolCD.getAddress(), liq, liq);

    const swapIn = ethers.parseEther("10");

    await tokenA.approve(await router.getAddress(), swapIn);

    const beforeC = await tokenC.balanceOf(owner.address);

    await router.swapExactTokensForTokensMultiHop(
      [
        await poolAB.getAddress(),
        await poolBD.getAddress(),
        await poolCD.getAddress(),
      ],
      [
        await tokenA.getAddress(),
        await tokenB.getAddress(),
        await tokenD.getAddress(),
        await tokenC.getAddress(),
      ],
      swapIn,
      0
    );

    const afterC = await tokenC.balanceOf(owner.address);

    expect(afterC).to.be.gt(beforeC);
  });

});
