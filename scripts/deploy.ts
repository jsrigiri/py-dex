import { network } from "hardhat";
import fs from "fs";

async function main() {
  const { ethers } = await network.create();

  const [deployer] = await ethers.getSigners();

  console.log("Deploying contracts with:", deployer.address);

  const supply = ethers.parseEther("1000000");
  const liquidity = ethers.parseEther("1000");

  const tokenA = await ethers.deployContract("TokenA", [supply]);
  const tokenB = await ethers.deployContract("TokenB", [supply]);
  const tokenC = await ethers.deployContract("TokenC", [supply]);
  const tokenD = await ethers.deployContract("TokenD", [supply]);

  const factory = await ethers.deployContract("PoolFactory");
  const router = await ethers.deployContract("Router");

  const poolAB = await ethers.deployContract("ConstantProductPool", [
    await tokenA.getAddress(),
    await tokenB.getAddress(),
  ]);

  const poolBC = await ethers.deployContract("ConstantProductPool", [
    await tokenB.getAddress(),
    await tokenC.getAddress(),
  ]);

  const poolBD = await ethers.deployContract("ConstantProductPool", [
    await tokenB.getAddress(),
    await tokenD.getAddress(),
  ]);

  const poolCD = await ethers.deployContract("ConstantProductPool", [
    await tokenC.getAddress(),
    await tokenD.getAddress(),
  ]);

  await tokenA.approve(await router.getAddress(), liquidity);
  await tokenB.approve(await router.getAddress(), liquidity);
  await router.addLiquidity(await poolAB.getAddress(), liquidity, liquidity);

  await tokenB.approve(await router.getAddress(), liquidity);
  await tokenC.approve(await router.getAddress(), liquidity);
  await router.addLiquidity(await poolBC.getAddress(), liquidity, liquidity);

  await tokenB.approve(await router.getAddress(), liquidity);
  await tokenD.approve(await router.getAddress(), liquidity);
  await router.addLiquidity(await poolBD.getAddress(), liquidity, liquidity);

  await tokenC.approve(await router.getAddress(), liquidity);
  await tokenD.approve(await router.getAddress(), liquidity);
  await router.addLiquidity(await poolCD.getAddress(), liquidity, liquidity);

  const addresses = {
    network: "hardhat-local",
    deployer: deployer.address,
    TokenA: await tokenA.getAddress(),
    TokenB: await tokenB.getAddress(),
    TokenC: await tokenC.getAddress(),
    TokenD: await tokenD.getAddress(),
    Factory: await factory.getAddress(),
    Router: await router.getAddress(),
    PoolAB: await poolAB.getAddress(),
    PoolBC: await poolBC.getAddress(),
    PoolBD: await poolBD.getAddress(),
    PoolCD: await poolCD.getAddress(),
  };

  fs.writeFileSync("backend/contracts.json", JSON.stringify(addresses, null, 2));

  console.log(JSON.stringify(addresses, null, 2));
  console.log("Seeded liquidity for PoolAB, PoolBC, PoolBD, PoolCD");
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
