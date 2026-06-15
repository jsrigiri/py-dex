import { network } from "hardhat";
import fs from "fs";

async function main() {
  const { ethers } = await network.create();

  const [deployer] = await ethers.getSigners();

  console.log("Deploying Sepolia lite contracts with:", deployer.address);

  const supply = ethers.parseEther("10000");
  const liquidity = ethers.parseEther("100");

  const tokenA = await ethers.deployContract("TokenA", [supply]);
  const tokenB = await ethers.deployContract("TokenB", [supply]);

  const router = await ethers.deployContract("Router");

  const poolAB = await ethers.deployContract("ConstantProductPool", [
    await tokenA.getAddress(),
    await tokenB.getAddress(),
  ]);

  await tokenA.approve(await router.getAddress(), liquidity);
  await tokenB.approve(await router.getAddress(), liquidity);

  await router.addLiquidity(await poolAB.getAddress(), liquidity, liquidity);

  const addresses = {
    network: "sepolia-lite",
    deployer: deployer.address,
    TokenA: await tokenA.getAddress(),
    TokenB: await tokenB.getAddress(),
    Router: await router.getAddress(),
    PoolAB: await poolAB.getAddress(),
  };

  fs.writeFileSync("backend/contracts-sepolia.json", JSON.stringify(addresses, null, 2));

  console.log(JSON.stringify(addresses, null, 2));
  console.log("Seeded Sepolia lite liquidity for PoolAB");
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
