# Architecture

## High-Level

Streamlit Dashboard
        |
     FastAPI
        |
      Web3.py
        |
   Hardhat Node
        |
  Solidity Contracts

## Contracts

Tokens
- TokenA
- TokenB
- TokenC
- TokenD

Pools
- PoolAB
- PoolBC
- PoolBD
- PoolCD

Infrastructure
- Router
- Factory

AMMs
- Constant Product
- Constant Sum
- Hybrid

## Token Graph

TokenA --- PoolAB --- TokenB
                      |
                   PoolBC
                      |
                   TokenC
                      |
                   PoolCD
                      |
                   TokenD
                      ^
                      |
                   PoolBD
                      |
                   TokenB

## Research Modules

- Route Optimizer
- Token Price Matrix
- Price Impact Analytics
- Route Spread Scanner
- Arbitrage Simulator
- MEV Impact Simulator
- MEV Opportunity Map
