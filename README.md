# Python DEX Analytics Platform

![Python](https://img.shields.io/badge/Python-3.11-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-green)
![Solidity](https://img.shields.io/badge/Solidity-SmartContracts-black)
![Hardhat](https://img.shields.io/badge/Hardhat-Ethereum-yellow)
![Web3.py](https://img.shields.io/badge/Web3.py-Blockchain-orange)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-red)
![DEX](https://img.shields.io/badge/DEX-AMM-purple)
![MEV](https://img.shields.io/badge/MEV-Research-darkred)

# Overview

A decentralized exchange analytics and execution research platform featuring:

- Multi-hop routing
- Route optimization
- Token exchange rate matrix
- Price impact analytics
- Arbitrage simulation
- MEV impact simulation
- MEV opportunity heat maps

# Architecture

See `architecture.md`.

# Dashboard Screenshots

## Overview
![Overview](assets/overview.png)

## Swap Quotes
![Swap Quotes](assets/quotes.png)

## Route Optimizer
![Route Optimizer](assets/route_optimizer.png)

## Token Exchange Rates
![Token Exchange Rates](assets/token_matrix.png)

## Price Impact Analytics
![Price Impact](assets/price_impact.png)

## Route Spread Scanner
![Route Spread](assets/route_spread.png)

## Arbitrage Simulator
![Arbitrage](assets/arbitrage.png)

## MEV Impact Simulator
![MEV Simulator](assets/mev_simulator.png)

## MEV Opportunity Map
![MEV Heatmap](assets/mev_heatmap.png)

# Features

## Smart Contracts
- TokenA
- TokenB
- TokenC
- TokenD
- Pool Factory
- Router

## AMMs
- Constant Product
- Constant Sum
- Hybrid

## Trading
- Direct Pool Quotes
- Best Route Quotes
- Multi-Hop Routing
- Route Optimization

## Analytics
- TVL
- Pool Reserves
- Token Exchange Rates
- Price Impact Analysis

## Strategy Research
- Route Spread Scanner
- Arbitrage Simulator

## MEV Research
- MEV Impact Simulator
- MEV Opportunity Map
- Trader Impact Heat Maps

# Build Steps

## 1. Create Environment

```bash
python -m venv .venv
source .venv/Scripts/activate
```

## 2. Install Dependencies

```bash
pip install -r requirements.txt
npm install
```

## 3. Compile Contracts

```bash
npx hardhat compile
```

## 4. Run Tests

```bash
npx hardhat test
```

Expected:

```text
14 passing
```

## 5. Start Hardhat Node

```bash
npx hardhat node
```

## 6. Deploy Contracts

```bash
npx hardhat run scripts/deploy.ts --network localhost
```

## 7. Start Backend

```bash
uvicorn backend.main:app --reload
```

## 8. Start Dashboard

```bash
streamlit run dashboard/dashboard.py
```

# API Endpoints

- /quote
- /approve
- /swap
- /balance
- /allowance
- /pools
- /analytics/tvl
- /analytics/prices
- /analytics/route-optimizer
- /analytics/token-price-matrix
- /analytics/price-impact
- /analytics/arbitrage
- /analytics/arbitrage-simulator
- /analytics/mev-simulator
- /analytics/mev-heatmap
