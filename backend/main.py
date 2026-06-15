from pathlib import Path
import json

from fastapi import FastAPI, Query
from web3 import Web3

from backend.web3_client import w3, is_connected, block_number, local_account

app = FastAPI(title="Python DEX Backend", version="0.1.0")

BASE_DIR = Path(__file__).resolve().parent
CONTRACTS_FILE = BASE_DIR / "contracts.json"
ROUTER_ABI_FILE = BASE_DIR / "abi" / "Router.json"


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def load_contracts() -> dict:
    return load_json(CONTRACTS_FILE)


def get_router():
    contracts = load_contracts()
    router_artifact = load_json(ROUTER_ABI_FILE)
    return w3.eth.contract(
        address=Web3.to_checksum_address(contracts["Router"]),
        abi=router_artifact["abi"],
    )

def get_token(token_name: str):
    contracts = load_contracts()
    token_artifact = load_json(BASE_DIR / "abi" / f"{token_name}.json")
    return w3.eth.contract(
        address=Web3.to_checksum_address(contracts[token_name]),
        abi=token_artifact["abi"],
    )


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/rpc-health")
def rpc_health():
    return {
        "connected": is_connected(),
        "block_number": block_number(),
    }


@app.get("/contracts")
def contracts():
    return load_contracts()


@app.get("/quote")
def quote(
    pool: str = Query("PoolAB"),
    input_token: str = Query("TokenA"),
    amount_in: float = Query(10.0),
):
    contracts = load_contracts()
    router = get_router()

    pool_address = Web3.to_checksum_address(contracts[pool])
    token_address = Web3.to_checksum_address(contracts[input_token])

    amount_in_wei = w3.to_wei(amount_in, "ether")

    amount_out_wei = router.functions.quote(
        pool_address,
        token_address,
        amount_in_wei,
    ).call()

    return {
        "pool": pool,
        "input_token": input_token,
        "amount_in": amount_in,
        "amount_out": float(w3.from_wei(amount_out_wei, "ether")),
        "amount_out_wei": str(amount_out_wei),
    }

@app.post("/swap")
def swap(
    pool: str = Query("PoolAB"),
    input_token: str = Query("TokenA"),
    amount_in: float = Query(10.0),
    min_amount_out: float = Query(0.0),
):
    contracts = load_contracts()
    router = get_router()
    account = local_account()

    print("Account:", account.address)

    pool_address = Web3.to_checksum_address(contracts[pool])
    token_address = Web3.to_checksum_address(contracts[input_token])

    amount_in_wei = w3.to_wei(amount_in, "ether")
    min_amount_out_wei = w3.to_wei(min_amount_out, "ether")

    tx = router.functions.swapExactTokensForTokens(
        pool_address,
        token_address,
        amount_in_wei,
        min_amount_out_wei,
    ).build_transaction({
        "from": account.address,
        "nonce": w3.eth.get_transaction_count(account.address),
        "gas": 500000,
        "gasPrice": w3.eth.gas_price,
    })

    signed_tx = w3.eth.account.sign_transaction(tx, private_key=account.key)
    tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    
    return {
        "status": "success" if receipt.status == 1 else "failed",
        "tx_hash": tx_hash.hex(),
        "block_number": receipt.blockNumber,
        "gas_used": receipt.gasUsed,
        "pool": pool,
        "input_token": input_token,
        "amount_in": amount_in,
        "min_amount_out": min_amount_out,
    }

@app.post("/approve")
def approve(
    token: str = Query("TokenA"),
    amount: float = Query(100.0),
):
    contracts = load_contracts()
    token_contract = get_token(token)
    account = local_account()

    amount_wei = w3.to_wei(amount, "ether")
    router_address = Web3.to_checksum_address(contracts["Router"])

    tx = token_contract.functions.approve(
        router_address,
        amount_wei,
    ).build_transaction({
        "from": account.address,
        "nonce": w3.eth.get_transaction_count(account.address),
        "gas": 200000,
        "gasPrice": w3.eth.gas_price,
    })

    signed_tx = w3.eth.account.sign_transaction(tx, private_key=account.key)
    tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

    allowance = token_contract.functions.allowance(
        account.address,
        router_address,
    ).call()

    return {
        "status": "success" if receipt.status == 1 else "failed",
        "token": token,
        "spender": "Router",
        "approved_amount": amount,
        "allowance": float(w3.from_wei(allowance, "ether")),
        "tx_hash": tx_hash.hex(),
        "block_number": receipt.blockNumber,
        "gas_used": receipt.gasUsed,
    }

@app.get("/balance")
def balance(token: str = Query("TokenA")):
    token_contract = get_token(token)
    account = local_account()

    balance_wei = token_contract.functions.balanceOf(account.address).call()

    return {
        "account": account.address,
        "token": token,
        "balance": float(w3.from_wei(balance_wei, "ether")),
        "balance_wei": str(balance_wei),
    }


@app.get("/allowance")
def allowance(token: str = Query("TokenA")):
    contracts = load_contracts()
    token_contract = get_token(token)
    account = local_account()

    router_address = Web3.to_checksum_address(contracts["Router"])

    allowance_wei = token_contract.functions.allowance(
        account.address,
        router_address,
    ).call()

    return {
        "account": account.address,
        "token": token,
        "spender": "Router",
        "allowance": float(w3.from_wei(allowance_wei, "ether")),
        "allowance_wei": str(allowance_wei),
    }


@app.get("/pools")
def pools():
    contracts = load_contracts()

    pool_abi = load_json(BASE_DIR.parent / "artifacts" / "contracts" / "pools" / "ConstantProductPool.sol" / "ConstantProductPool.json")["abi"]

    results = {}

    for pool_name in ["PoolAB", "PoolBC", "PoolBD", "PoolCD"]:
        pool = w3.eth.contract(
            address=Web3.to_checksum_address(contracts[pool_name]),
            abi=pool_abi,
        )

        reserve0 = pool.functions.reserve0().call()
        reserve1 = pool.functions.reserve1().call()
        token0 = pool.functions.token0().call()
        token1 = pool.functions.token1().call()

        results[pool_name] = {
            "address": contracts[pool_name],
            "token0": token0,
            "token1": token1,
            "reserve0": float(w3.from_wei(reserve0, "ether")),
            "reserve1": float(w3.from_wei(reserve1, "ether")),
            "reserve0_wei": str(reserve0),
            "reserve1_wei": str(reserve1),
        }

    return results

@app.get("/analytics/tvl")
def analytics_tvl():
    pools_data = pools()

    total_tvl = 0.0
    result = {}

    for name, pool in pools_data.items():
        tvl = pool["reserve0"] + pool["reserve1"]
        total_tvl += tvl

        result[name] = {
            "reserve0": pool["reserve0"],
            "reserve1": pool["reserve1"],
            "tvl": tvl,
        }

    return {
        "total_tvl": total_tvl,
        "pools": result,
    }


@app.get("/analytics/prices")
def analytics_prices():
    pools_data = pools()
    result = {}

    for name, pool in pools_data.items():
        reserve0 = pool["reserve0"]
        reserve1 = pool["reserve1"]

        price_token0_in_token1 = reserve1 / reserve0 if reserve0 > 0 else None
        price_token1_in_token0 = reserve0 / reserve1 if reserve1 > 0 else None

        result[name] = {
            "price_token0_in_token1": price_token0_in_token1,
            "price_token1_in_token0": price_token1_in_token0,
            "reserve_ratio": price_token0_in_token1,
        }

    return result



@app.get("/analytics/arbitrage")
def analytics_arbitrage(amount_in: float = Query(10.0)):
    tokens = ["TokenA", "TokenB", "TokenC", "TokenD"]

    pool_prices = analytics_prices()
    opportunities = []

    for input_token in tokens:
        for output_token in tokens:
            if input_token == output_token:
                continue

            route = analytics_route_optimizer(
                input_token=input_token,
                output_token=output_token,
                amount_in=amount_in,
            )

            routes = route.get("routes", [])
            valid_routes = [
                r for r in routes
                if r.get("amount_out") is not None and r.get("amount_out", 0) > 0
            ]

            if len(valid_routes) < 2:
                continue

            ranked = sorted(valid_routes, key=lambda x: x["amount_out"], reverse=True)

            best = ranked[0]
            second = ranked[1]

            spread = best["amount_out"] - second["amount_out"]
            spread_pct = (
                (spread / second["amount_out"]) * 100
                if second["amount_out"] > 0
                else 0
            )

            opportunities.append(
                {
                    "input_token": input_token,
                    "output_token": output_token,
                    "amount_in": amount_in,
                    "best_route": best["name"],
                    "best_amount_out": best["amount_out"],
                    "second_best_route": second["name"],
                    "second_best_amount_out": second["amount_out"],
                    "spread": spread,
                    "spread_pct": spread_pct,
                    "opportunity": spread_pct > 1.0,
                }
            )

    opportunities = sorted(opportunities, key=lambda x: x["spread_pct"], reverse=True)

    best_opportunity = opportunities[0] if opportunities else None

    return {
        "amount_in": amount_in,
        "threshold_pct": 1.0,
        "pool_prices": pool_prices,
        "best_opportunity": best_opportunity,
        "opportunities": opportunities,
    }

@app.get("/analytics/amm-comparison")
def analytics_amm_comparison(amount_in: float = Query(10.0)):
    contracts = load_contracts()

    pool_artifacts = {
        "constant_product": (
            "ConstantProductPool",
            BASE_DIR.parent / "artifacts" / "contracts" / "pools" / "ConstantProductPool.sol" / "ConstantProductPool.json",
        ),
        "constant_sum": (
            "ConstantSumPool",
            BASE_DIR.parent / "artifacts" / "contracts" / "pools" / "ConstantSumPool.sol" / "ConstantSumPool.json",
        ),
        "hybrid": (
            "HybridPool",
            BASE_DIR.parent / "artifacts" / "contracts" / "pools" / "HybridPool.sol" / "HybridPool.json",
        ),
    }

    # Use the same pool reserves for fair comparison.
    reserve0 = 1000.0
    reserve1 = 1000.0

    amount_in_wei = w3.to_wei(amount_in, "ether")

    cp_out = (amount_in * 997 * reserve1) / ((reserve0 * 1000) + (amount_in * 997))
    cs_out = min((amount_in * 997) / 1000, reserve1)
    hybrid_out = (cp_out + cs_out) / 2

    return {
        "amount_in": amount_in,
        "assumed_reserve0": reserve0,
        "assumed_reserve1": reserve1,
        "constant_product": {
            "amount_out": cp_out,
            "effective_rate": cp_out / amount_in if amount_in > 0 else 0,
        },
        "constant_sum": {
            "amount_out": cs_out,
            "effective_rate": cs_out / amount_in if amount_in > 0 else 0,
        },
        "hybrid": {
            "amount_out": hybrid_out,
            "effective_rate": hybrid_out / amount_in if amount_in > 0 else 0,
        },
    }



@app.get("/analytics/route-optimizer")
def analytics_route_optimizer(
    input_token: str = Query("TokenA"),
    output_token: str = Query("TokenC"),
    amount_in: float = Query(10.0),
):
    contracts = load_contracts()
    router = get_router()

    token_map = {
        "TokenA": Web3.to_checksum_address(contracts["TokenA"]),
        "TokenB": Web3.to_checksum_address(contracts["TokenB"]),
        "TokenC": Web3.to_checksum_address(contracts["TokenC"]),
        "TokenD": Web3.to_checksum_address(contracts["TokenD"]),
    }

    pool_map = {
        "PoolAB": ("TokenA", "TokenB"),
        "PoolBC": ("TokenB", "TokenC"),
        "PoolBD": ("TokenB", "TokenD"),
        "PoolCD": ("TokenC", "TokenD"),
    }

    graph = {
        "TokenA": [("TokenB", "PoolAB")],
        "TokenB": [("TokenA", "PoolAB"), ("TokenC", "PoolBC"), ("TokenD", "PoolBD")],
        "TokenC": [("TokenB", "PoolBC"), ("TokenD", "PoolCD")],
        "TokenD": [("TokenB", "PoolBD"), ("TokenC", "PoolCD")],
    }

    if input_token not in token_map or output_token not in token_map:
        return {"error": True, "detail": "Invalid token"}

    if input_token == output_token:
        return {"error": True, "detail": "Input and output tokens must be different"}

    def find_routes(start_token, end_token, max_hops=3):
        routes = []

        def dfs(current, target, path_tokens, path_pools):
            if len(path_pools) > max_hops:
                return

            if current == target:
                routes.append((path_tokens.copy(), path_pools.copy()))
                return

            for next_token, pool_name in graph.get(current, []):
                if next_token in path_tokens:
                    continue

                path_tokens.append(next_token)
                path_pools.append(pool_name)

                dfs(next_token, target, path_tokens, path_pools)

                path_tokens.pop()
                path_pools.pop()

        dfs(start_token, end_token, [start_token], [])
        return routes

    candidate_routes = find_routes(input_token, output_token)

    amount_in_wei = w3.to_wei(amount_in, "ether")
    route_results = []

    for token_path, pool_path in candidate_routes:
        current_amount = amount_in_wei

        try:
            for i, pool_name in enumerate(pool_path):
                current_input_token = token_path[i]

                current_amount = router.functions.quote(
                    Web3.to_checksum_address(contracts[pool_name]),
                    token_map[current_input_token],
                    current_amount,
                ).call()

            route_results.append(
                {
                    "name": " -> ".join([t.replace("Token", "") for t in token_path]),
                    "token_path": token_path,
                    "hops": pool_path,
                    "hop_count": len(pool_path),
                    "amount_out": float(w3.from_wei(current_amount, "ether")),
                    "amount_out_wei": str(current_amount),
                }
            )

        except Exception as e:
            route_results.append(
                {
                    "name": " -> ".join([t.replace("Token", "") for t in token_path]),
                    "token_path": token_path,
                    "hops": pool_path,
                    "hop_count": len(pool_path),
                    "amount_out": 0,
                    "error": str(e),
                }
            )

    valid_routes = [r for r in route_results if r.get("amount_out", 0) > 0]

    if not valid_routes:
        return {
            "input_token": input_token,
            "output_token": output_token,
            "amount_in": amount_in,
            "routes": route_results,
            "best_route": None,
            "best_amount_out": 0,
        }

    best = max(valid_routes, key=lambda x: x["amount_out"])

    return {
        "input_token": input_token,
        "output_token": output_token,
        "amount_in": amount_in,
        "routes": route_results,
        "best_route": best["name"],
        "best_amount_out": best["amount_out"],
        "best_hop_count": best["hop_count"],
    }

@app.get("/analytics/token-price-matrix")
def analytics_token_price_matrix(amount_in: float = Query(1.0)):
    tokens = ["TokenA", "TokenB", "TokenC", "TokenD"]
    matrix = {}

    for input_token in tokens:
        matrix[input_token] = {}

        for output_token in tokens:
            if input_token == output_token:
                matrix[input_token][output_token] = {
                    "amount_out": amount_in,
                    "best_route": input_token.replace("Token", ""),
                    "hop_count": 0,
                }
                continue

            route = analytics_route_optimizer(
                input_token=input_token,
                output_token=output_token,
                amount_in=amount_in,
            )

            matrix[input_token][output_token] = {
                "amount_out": route.get("best_amount_out", 0),
                "best_route": route.get("best_route"),
                "hop_count": route.get("best_hop_count", 0),
            }

    return {
        "amount_in": amount_in,
        "tokens": tokens,
        "matrix": matrix,
    }

@app.get("/analytics/price-impact")
def analytics_price_impact(
    pool: str = Query("PoolAB"),
    input_token: str = Query("TokenA"),
):
    contracts = load_contracts()
    router = get_router()

    trade_sizes = [1, 5, 10, 25, 50, 100, 250, 500]
    results = []

    pool_address = Web3.to_checksum_address(contracts[pool])
    token_address = Web3.to_checksum_address(contracts[input_token])

    pools_data = pools()
    pool_data = pools_data[pool]

    reserve0 = pool_data["reserve0"]
    reserve1 = pool_data["reserve1"]

    # Approximate mid price using reserve ratio.
    # If input is token0, mid = reserve1 / reserve0.
    # If input is token1, mid = reserve0 / reserve1.
    pool_token0 = Web3.to_checksum_address(pool_data["token0"])
    is_token0_input = token_address == pool_token0

    if is_token0_input:
        mid_price = reserve1 / reserve0 if reserve0 > 0 else 0
    else:
        mid_price = reserve0 / reserve1 if reserve1 > 0 else 0

    for amount in trade_sizes:
        amount_in_wei = w3.to_wei(amount, "ether")

        try:
            amount_out_wei = router.functions.quote(
                pool_address,
                token_address,
                amount_in_wei,
            ).call()

            amount_out = float(w3.from_wei(amount_out_wei, "ether"))
            execution_price = amount_out / amount if amount > 0 else 0

            price_impact_pct = (
                ((mid_price - execution_price) / mid_price) * 100
                if mid_price > 0
                else 0
            )

            results.append(
                {
                    "pool": pool,
                    "input_token": input_token,
                    "trade_size": amount,
                    "amount_out": amount_out,
                    "mid_price": mid_price,
                    "execution_price": execution_price,
                    "price_impact_pct": price_impact_pct,
                }
            )

        except Exception as e:
            results.append(
                {
                    "pool": pool,
                    "input_token": input_token,
                    "trade_size": amount,
                    "amount_out": 0,
                    "mid_price": mid_price,
                    "execution_price": 0,
                    "price_impact_pct": None,
                    "error": str(e),
                }
            )

    return {
        "pool": pool,
        "input_token": input_token,
        "mid_price": mid_price,
        "results": results,
    }

@app.get("/analytics/arbitrage-simulator")
def analytics_arbitrage_simulator(amount_in: float = Query(10.0)):
    cycles = [
        ["TokenB", "TokenC", "TokenD", "TokenB"],
        ["TokenB", "TokenD", "TokenC", "TokenB"],
    ]

    contracts = load_contracts()
    router = get_router()

    token_to_pool = {
        ("TokenA", "TokenB"): "PoolAB",
        ("TokenB", "TokenA"): "PoolAB",
        ("TokenB", "TokenC"): "PoolBC",
        ("TokenC", "TokenB"): "PoolBC",
        ("TokenB", "TokenD"): "PoolBD",
        ("TokenD", "TokenB"): "PoolBD",
        ("TokenC", "TokenD"): "PoolCD",
        ("TokenD", "TokenC"): "PoolCD",
    }

    token_map = {
        "TokenA": Web3.to_checksum_address(contracts["TokenA"]),
        "TokenB": Web3.to_checksum_address(contracts["TokenB"]),
        "TokenC": Web3.to_checksum_address(contracts["TokenC"]),
        "TokenD": Web3.to_checksum_address(contracts["TokenD"]),
    }

    results = []

    for cycle in cycles:
        current_amount_wei = w3.to_wei(amount_in, "ether")
        steps = []
        valid = True

        for i in range(len(cycle) - 1):
            token_in = cycle[i]
            token_out = cycle[i + 1]
            pool_name = token_to_pool.get((token_in, token_out))

            if pool_name is None:
                valid = False
                break

            amount_before = float(w3.from_wei(current_amount_wei, "ether"))

            try:
                current_amount_wei = router.functions.quote(
                    Web3.to_checksum_address(contracts[pool_name]),
                    token_map[token_in],
                    current_amount_wei,
                ).call()
            except Exception as e:
                valid = False
                steps.append({
                    "token_in": token_in,
                    "token_out": token_out,
                    "pool": pool_name,
                    "error": str(e),
                })
                break

            amount_after = float(w3.from_wei(current_amount_wei, "ether"))

            steps.append({
                "token_in": token_in,
                "token_out": token_out,
                "pool": pool_name,
                "amount_before": amount_before,
                "amount_after": amount_after,
            })

        if not valid:
            continue

        final_amount = float(w3.from_wei(current_amount_wei, "ether"))
        profit = final_amount - amount_in
        profit_pct = (profit / amount_in) * 100 if amount_in > 0 else 0

        results.append({
            "cycle": " -> ".join([t.replace("Token", "") for t in cycle]),
            "start_token": cycle[0],
            "amount_in": amount_in,
            "final_amount": final_amount,
            "profit": profit,
            "profit_pct": profit_pct,
            "profitable": profit > 0,
            "steps": steps,
        })

    results = sorted(results, key=lambda x: x["profit_pct"], reverse=True)

    return {
        "amount_in": amount_in,
        "best_cycle": results[0] if results else None,
        "cycles": results,
    }


@app.get("/analytics/mev-simulator")
def analytics_mev_simulator(
    pool: str = Query("PoolAB"),
    victim_input_token: str = Query("TokenA"),
    victim_amount: float = Query(100.0),
    gas_cost: float = Query(0.05),
):
    contracts = load_contracts()
    pool_data = pools()[pool]

    reserve0 = pool_data["reserve0"]
    reserve1 = pool_data["reserve1"]

    token0_address = Web3.to_checksum_address(pool_data["token0"])
    input_address = Web3.to_checksum_address(contracts[victim_input_token])

    is_token0_input = input_address == token0_address

    reserve_in = reserve0 if is_token0_input else reserve1
    reserve_out = reserve1 if is_token0_input else reserve0

    def cp_out(amount_in, r_in, r_out):
        amount_in_with_fee = amount_in * 997
        return (amount_in_with_fee * r_out) / ((r_in * 1000) + amount_in_with_fee)

    def simulate(attacker_amount):
        victim_out_baseline = cp_out(victim_amount, reserve_in, reserve_out)

        attacker_front_out = cp_out(attacker_amount, reserve_in, reserve_out)

        r_in_after_front = reserve_in + attacker_amount
        r_out_after_front = reserve_out - attacker_front_out

        victim_out_after_front = cp_out(
            victim_amount,
            r_in_after_front,
            r_out_after_front,
        )

        r_in_after_victim = r_in_after_front + victim_amount
        r_out_after_victim = r_out_after_front - victim_out_after_front

        attacker_back_out = cp_out(
            attacker_front_out,
            r_out_after_victim,
            r_in_after_victim,
        )

        gross_profit = attacker_back_out - attacker_amount
        net_profit = gross_profit - gas_cost

        victim_loss = victim_out_baseline - victim_out_after_front

        return {
            "attacker_amount": attacker_amount,
            "victim_output_without_attack": victim_out_baseline,
            "attacker_front_run_output": attacker_front_out,
            "victim_output_after_front_run": victim_out_after_front,
            "attacker_back_run_output": attacker_back_out,
            "victim_loss": victim_loss,
            "victim_loss_pct": (victim_loss / victim_out_baseline) * 100 if victim_out_baseline > 0 else 0,
            "gross_profit": gross_profit,
            "gas_cost": gas_cost,
            "net_profit": net_profit,
            "gross_profit_pct": (gross_profit / attacker_amount) * 100 if attacker_amount > 0 else 0,
            "net_profit_pct": (net_profit / attacker_amount) * 100 if attacker_amount > 0 else 0,
            "profitable_after_gas": net_profit > 0,
        }

    attacker_sizes = [
        1, 2, 5, 10, 15, 20, 25, 35, 50, 75,
        100, 125, 150, 200, 250, 300, 400, 500
    ]
    simulations = [simulate(size) for size in attacker_sizes]

    best = max(simulations, key=lambda x: x["net_profit"])

    return {
        "pool": pool,
        "victim_input_token": victim_input_token,
        "victim_amount": victim_amount,
        "gas_cost": gas_cost,
        "best_attacker_amount": best["attacker_amount"],
        "best_net_profit": best["net_profit"],
        "best_simulation": best,
        "simulations": simulations,
        "notes": "Educational local sandwich simulation. Gas cost is modeled as a simple token-denominated cost, not real chain gas.",
    }

@app.get("/analytics/mev-heatmap")
def analytics_mev_heatmap(
    pool: str = Query("PoolAB"),
    victim_input_token: str = Query("TokenA"),
    gas_cost: float = Query(0.05),
):
    victim_sizes = [10, 25, 50, 100, 250, 500]
    attacker_sizes = [
        1, 2, 5, 10, 15, 20, 25, 35, 50, 75,
        100, 125, 150, 200, 250, 300, 400, 500
    ]

    rows = []

    for victim_amount in victim_sizes:
        sim = analytics_mev_simulator(
            pool=pool,
            victim_input_token=victim_input_token,
            victim_amount=victim_amount,
            gas_cost=gas_cost,
        )

        for result in sim["simulations"]:
            rows.append({
                "victim_amount": victim_amount,
                "attacker_amount": result["attacker_amount"],
                "net_profit": result["net_profit"],
                "gross_profit": result["gross_profit"],
                "victim_loss_pct": result["victim_loss_pct"],
                "profitable_after_gas": result["profitable_after_gas"],
            })

    best = max(rows, key=lambda x: x["net_profit"]) if rows else None

    return {
        "pool": pool,
        "victim_input_token": victim_input_token,
        "gas_cost": gas_cost,
        "victim_sizes": victim_sizes,
        "attacker_sizes": attacker_sizes,
        "best": best,
        "rows": rows,
    }

@app.get("/analytics/route-heatmap")
def analytics_route_heatmap(amount_in: float = Query(10.0)):
    tokens = ["TokenA", "TokenB", "TokenC", "TokenD"]
    rows = []

    for input_token in tokens:
        for output_token in tokens:
            if input_token == output_token:
                continue

            route = analytics_route_optimizer(
                input_token=input_token,
                output_token=output_token,
                amount_in=amount_in,
            )

            rows.append({
                "input_token": input_token,
                "output_token": output_token,
                "amount_in": amount_in,
                "best_route": route.get("best_route"),
                "best_amount_out": route.get("best_amount_out", 0),
                "best_hop_count": route.get("best_hop_count", 0),
            })

    best = max(rows, key=lambda x: x["best_amount_out"]) if rows else None

    return {
        "amount_in": amount_in,
        "best": best,
        "rows": rows,
    }

@app.get("/analytics/cross-pool-mev")
def analytics_cross_pool_mev(
    input_token: str = Query("TokenA"),
    output_token: str = Query("TokenD"),
    victim_amount: float = Query(100.0),
    attacker_amount: float = Query(25.0),
    gas_cost: float = Query(0.05),
):
    route = analytics_route_optimizer(
        input_token=input_token,
        output_token=output_token,
        amount_in=victim_amount,
    )

    if not route.get("routes"):
        return {
            "error": True,
            "detail": "No route found",
        }

    best_route_name = route["best_route"]
    best_route = None

    for candidate in route["routes"]:
        if candidate["name"] == best_route_name:
            best_route = candidate
            break

    if best_route is None:
        return {
            "error": True,
            "detail": "Best route not found",
        }

    pools_used = best_route["hops"]

    if len(pools_used) < 2:
        return {
            "error": True,
            "detail": "Cross-pool MEV requires at least two pools",
            "best_route": best_route_name,
            "pools_used": pools_used,
        }

    first_pool = pools_used[0]

    # Estimate MEV on first pool of the route.
    first_pool_mev = analytics_mev_simulator(
        pool=first_pool,
        victim_input_token=input_token,
        victim_amount=victim_amount,
        gas_cost=gas_cost,
    )

    simulations = first_pool_mev.get("simulations", [])

    closest = min(
        simulations,
        key=lambda x: abs(x["attacker_amount"] - attacker_amount),
    )

    baseline_route = analytics_route_optimizer(
        input_token=input_token,
        output_token=output_token,
        amount_in=victim_amount,
    )

    impacted_route = analytics_route_optimizer(
        input_token=input_token,
        output_token=output_token,
        amount_in=max(victim_amount - closest["victim_loss"], 0.000001),
    )

    baseline_output = baseline_route.get("best_amount_out", 0)
    impacted_output = impacted_route.get("best_amount_out", 0)

    route_impact = baseline_output - impacted_output
    route_impact_pct = (
        (route_impact / baseline_output) * 100
        if baseline_output > 0
        else 0
    )

    return {
        "input_token": input_token,
        "output_token": output_token,
        "victim_amount": victim_amount,
        "attacker_amount_requested": attacker_amount,
        "attacker_amount_used": closest["attacker_amount"],
        "gas_cost": gas_cost,
        "best_route": best_route_name,
        "pools_used": pools_used,
        "first_pool_mev": closest,
        "baseline_route_output": baseline_output,
        "impacted_route_output": impacted_output,
        "route_impact": route_impact,
        "route_impact_pct": route_impact_pct,
        "estimated_cross_pool_profit": closest["net_profit"],
        "profitable_after_costs": closest["profitable_after_gas"],
        "notes": "Educational approximation. This estimates route-level impact by applying first-pool MEV impact to a multi-pool route.",
    }

@app.get("/analytics/jit-liquidity")
def analytics_jit_liquidity(
    pool: str = Query("PoolAB"),
    trader_input_token: str = Query("TokenA"),
    trader_amount: float = Query(100.0),
    jit_liquidity: float = Query(250.0),
):
    contracts = load_contracts()
    pool_data = pools()[pool]

    reserve0 = pool_data["reserve0"]
    reserve1 = pool_data["reserve1"]

    token0_address = Web3.to_checksum_address(pool_data["token0"])
    input_address = Web3.to_checksum_address(contracts[trader_input_token])

    is_token0_input = input_address == token0_address

    reserve_in = reserve0 if is_token0_input else reserve1
    reserve_out = reserve1 if is_token0_input else reserve0

    fee_rate = 0.003

    # Add balanced JIT liquidity to both sides.
    jit_reserve_in = jit_liquidity
    jit_reserve_out = jit_liquidity

    total_reserve_in_after_jit = reserve_in + jit_reserve_in
    total_reserve_out_after_jit = reserve_out + jit_reserve_out

    # JIT LP share of the active pool after adding liquidity.
    jit_share = jit_reserve_in / total_reserve_in_after_jit if total_reserve_in_after_jit > 0 else 0

    # Trader fee generated by the swap.
    total_fee = trader_amount * fee_rate
    jit_fee_earned = total_fee * jit_share

    capital_required = jit_reserve_in + jit_reserve_out
    return_on_capital_pct = (jit_fee_earned / capital_required) * 100 if capital_required > 0 else 0

    return {
        "pool": pool,
        "trader_input_token": trader_input_token,
        "trader_amount": trader_amount,
        "jit_liquidity_per_side": jit_liquidity,
        "capital_required": capital_required,
        "fee_rate": fee_rate,
        "total_fee_generated": total_fee,
        "jit_liquidity_share": jit_share,
        "jit_fee_earned": jit_fee_earned,
        "return_on_capital_pct": return_on_capital_pct,
        "notes": "Educational JIT liquidity model. It estimates temporary LP fee capture and does not model gas, LP inventory risk, or adverse selection.",
    }

