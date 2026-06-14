import requests
import pandas as pd
import streamlit as st
import plotly.express as px

API = "http://127.0.0.1:8000"

st.set_page_config(page_title="Python DEX Dashboard", layout="wide")
st.title("Python DEX Quant Dashboard")


def get(path, params=None):
    response = requests.get(f"{API}{path}", params=params, timeout=5)
    if response.status_code != 200:
        return {
            "error": True,
            "status_code": response.status_code,
            "detail": response.text,
        }
    return response.json()


health = get("/rpc-health")
tvl = get("/analytics/tvl")
prices = get("/analytics/prices")
arb = get("/analytics/arbitrage")
pools = get("/pools")

page = st.sidebar.radio(
    "Navigation",
    [
        "Overview",
        "Quote Engine",
        "Route Spread Scanner",
        "Arbitrage Simulator",
        "AMM Comparison",
        "Route Optimizer",
        "Token Price Matrix",
        "Price Impact Analytics",
        "MEV Simulator",
        "MEV Heat Map",
    ],
)

# --------------------------------------------------
# Overview
# --------------------------------------------------

if page == "Overview":
    st.header("System Overview")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("RPC Connected", str(health["connected"]))
    c2.metric("Block Number", health["block_number"])
    c3.metric("Total TVL", round(tvl["total_tvl"], 4))
    best_arb = arb.get("best_opportunity") or {}
    c4.metric("Arb Spread %", round(best_arb.get("spread_pct", 0), 4))

    st.divider()

    st.header("Wallet State")

    balance_rows = []
    allowance_rows = []

    for token in ["TokenA", "TokenB", "TokenC", "TokenD"]:
        bal = get("/balance", {"token": token})
        alw = get("/allowance", {"token": token})

        balance_rows.append({"Token": token, "Balance": bal["balance"]})
        allowance_rows.append({"Token": token, "Router Allowance": alw["allowance"]})

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Balances")
        st.dataframe(pd.DataFrame(balance_rows), width="stretch")

    with col2:
        st.subheader("Allowances")
        st.dataframe(pd.DataFrame(allowance_rows), width="stretch")

    st.divider()

    st.header("Pool Analytics")

    pool_rows = []

    for pool_name, pool in pools.items():
        pool_tvl = tvl["pools"][pool_name]["tvl"]
        price = prices[pool_name]["price_token0_in_token1"]

        pool_rows.append(
            {
                "Pool": pool_name,
                "Reserve0": pool["reserve0"],
                "Reserve1": pool["reserve1"],
                "TVL": pool_tvl,
                "Price Token0/Token1": price,
            }
        )

    pool_df = pd.DataFrame(pool_rows)
    st.dataframe(pool_df, width="stretch")

    st.subheader("TVL by Pool")
    st.bar_chart(pool_df.set_index("Pool")["TVL"])

    st.subheader("Reserve Distribution")
    reserve_df = pool_df.set_index("Pool")[["Reserve0", "Reserve1"]]
    st.bar_chart(reserve_df)

# --------------------------------------------------
# Quote Engine
# --------------------------------------------------

elif page == "Quote Engine":
    st.header("Quote Engine")

    quote_mode = st.radio(
        "Quote Type",
        ["Pool Quote", "Best Route Quote"],
        horizontal=True,
    )

    amount = st.number_input("Amount In", min_value=0.0, value=10.0)

    if quote_mode == "Pool Quote":
        pool_choice = st.selectbox(
            "Pool",
            ["PoolAB", "PoolBC", "PoolBD", "PoolCD"],
        )

        pool_tokens = {
            "PoolAB": ["TokenA", "TokenB"],
            "PoolBC": ["TokenB", "TokenC"],
            "PoolBD": ["TokenB", "TokenD"],
            "PoolCD": ["TokenC", "TokenD"],
        }

        token_choice = st.selectbox(
            "Input Token",
            pool_tokens[pool_choice],
        )

        if st.button("Get Pool Quote"):
            quote = get(
                "/quote",
                {
                    "pool": pool_choice,
                    "input_token": token_choice,
                    "amount_in": amount,
                },
            )
            st.json(quote)

    else:
        tokens = ["TokenA", "TokenB", "TokenC", "TokenD"]

        col1, col2 = st.columns(2)

        with col1:
            input_token = st.selectbox("Input Token", tokens, index=0)

        with col2:
            output_options = [t for t in tokens if t != input_token]
            output_token = st.selectbox("Output Token", output_options)

        if st.button("Get Best Route Quote"):
            route = get(
                "/analytics/route-optimizer",
                {
                    "input_token": input_token,
                    "output_token": output_token,
                    "amount_in": amount,
                },
            )

            if route.get("error"):
                st.error(route["detail"])
            else:
                c1, c2, c3 = st.columns(3)
                c1.metric("Best Route", route["best_route"])
                c2.metric("Best Amount Out", round(route["best_amount_out"], 6))
                c3.metric("Best Hop Count", route["best_hop_count"])

                routes_df = pd.DataFrame(route["routes"])
                st.dataframe(routes_df, width="stretch")

                if not routes_df.empty and "amount_out" in routes_df.columns:
                    st.subheader("Candidate Route Outputs")
                    st.bar_chart(routes_df.set_index("name")["amount_out"])

                st.json(route)

# --------------------------------------------------
# Arbitrage Scanner
# --------------------------------------------------

elif page == "Route Spread Scanner":
    st.header("Route Spread Scanner")

    arb_amount = st.number_input(
        "Arbitrage Scan Amount",
        min_value=0.0,
        value=10.0,
        key="arb_amount",
    )

    arb = get(
        "/analytics/arbitrage",
        {"amount_in": arb_amount},
    )

    if arb.get("error"):
        st.error(arb["detail"])
    else:
        best = arb.get("best_opportunity")

        if best:
            a1, a2, a3, a4 = st.columns(4)

            a1.metric("Best Pair", f'{best["input_token"]} -> {best["output_token"]}')
            a2.metric("Best Route", best["best_route"])
            a3.metric("Spread %", round(best["spread_pct"], 4))
            a4.metric("Opportunity", str(best["opportunity"]))

            st.subheader("Best Opportunity")
            st.json(best)
        else:
            st.info("No multi-route arbitrage opportunities found.")

        st.subheader("All Route Spreads")

        opportunities = arb.get("opportunities", [])
        if opportunities:
            opp_df = pd.DataFrame(opportunities)
            st.dataframe(opp_df, width="stretch")

            st.subheader("Spread % by Token Pair")
            chart_df = opp_df.copy()
            chart_df["pair"] = chart_df["input_token"] + " -> " + chart_df["output_token"]
            st.bar_chart(chart_df.set_index("pair")["spread_pct"])
        else:
            st.info("No comparable routes with at least two valid paths.")

        st.subheader("Pool Prices")
        pool_prices = arb.get("pool_prices", {})
        price_rows = []

        for pool_name, data in pool_prices.items():
            price_rows.append(
                {
                    "Pool": pool_name,
                    "Token0/Token1": data["price_token0_in_token1"],
                    "Token1/Token0": data["price_token1_in_token0"],
                    "Reserve Ratio": data["reserve_ratio"],
                }
            )

        if price_rows:
            st.dataframe(pd.DataFrame(price_rows), width="stretch")

        st.json(arb)

# --------------------------------------------------
# AMM Comparison
# --------------------------------------------------

elif page == "AMM Comparison":
    st.header("AMM Comparison Engine")

    comparison_amount = st.number_input(
        "Comparison Amount In",
        min_value=0.0,
        value=10.0,
        key="comparison_amount",
    )

    comparison = get(
        "/analytics/amm-comparison",
        {"amount_in": comparison_amount},
    )

    comparison_rows = [
        {
            "AMM": "Constant Product",
            "Amount Out": comparison["constant_product"]["amount_out"],
            "Effective Rate": comparison["constant_product"]["effective_rate"],
        },
        {
            "AMM": "Constant Sum",
            "Amount Out": comparison["constant_sum"]["amount_out"],
            "Effective Rate": comparison["constant_sum"]["effective_rate"],
        },
        {
            "AMM": "Hybrid",
            "Amount Out": comparison["hybrid"]["amount_out"],
            "Effective Rate": comparison["hybrid"]["effective_rate"],
        },
    ]

    comparison_df = pd.DataFrame(comparison_rows)

    st.dataframe(comparison_df, width="stretch")

    st.subheader("Amount Out by AMM Type")
    st.bar_chart(comparison_df.set_index("AMM")["Amount Out"])

    st.subheader("Effective Rate by AMM Type")
    st.bar_chart(comparison_df.set_index("AMM")["Effective Rate"])

# --------------------------------------------------
# Route Optimizer
# --------------------------------------------------

elif page == "Route Optimizer":
    st.header("Route Optimizer")

    tokens = ["TokenA", "TokenB", "TokenC", "TokenD"]

    col1, col2, col3 = st.columns(3)

    with col1:
        input_token = st.selectbox("Input Token", tokens, index=0)

    with col2:
        output_options = [t for t in tokens if t != input_token]
        output_token = st.selectbox("Output Token", output_options, index=1 if "TokenC" in output_options else 0)

    with col3:
        route_amount = st.number_input(
            "Route Amount In",
            min_value=0.0,
            value=10.0,
            key="route_amount",
        )

    route = get(
        "/analytics/route-optimizer",
        {
            "input_token": input_token,
            "output_token": output_token,
            "amount_in": route_amount,
        },
    )

    if route.get("error"):
        st.error(route["detail"])
    else:
        r1, r2, r3, r4 = st.columns(4)

        r1.metric("Input Token", route["input_token"])
        r2.metric("Output Token", route["output_token"])
        r3.metric("Best Amount Out", round(route["best_amount_out"], 6))
        r4.metric("Best Hops", route.get("best_hop_count", 0))

        st.subheader("Best Route")
        st.success(route["best_route"])

        routes_df = pd.DataFrame(route["routes"])
        st.dataframe(routes_df, width="stretch")

        st.subheader("Route Output Comparison")
        if not routes_df.empty and "amount_out" in routes_df.columns:
            st.bar_chart(routes_df.set_index("name")["amount_out"])

        st.json(route)

# --------------------------------------------------
# Token Price Matrix
# --------------------------------------------------

elif page == "Token Price Matrix":
    st.header("Token Price Matrix")

    matrix_amount = st.number_input(
        "Matrix Amount In",
        min_value=0.0,
        value=1.0,
        key="matrix_amount",
    )

    matrix = get(
        "/analytics/token-price-matrix",
        {"amount_in": matrix_amount},
    )

    tokens = matrix["tokens"]

    rows = []

    for input_token in tokens:
        row = {"Input Token": input_token}
        for output_token in tokens:
            row[output_token] = matrix["matrix"][input_token][output_token]["amount_out"]
        rows.append(row)

    matrix_df = pd.DataFrame(rows).set_index("Input Token")

    st.dataframe(matrix_df, width="stretch")

    st.subheader("Best Routes")

    route_rows = []

    for input_token in tokens:
        for output_token in tokens:
            if input_token == output_token:
                continue

            cell = matrix["matrix"][input_token][output_token]

            route_rows.append(
                {
                    "Input": input_token,
                    "Output": output_token,
                    "Best Route": cell["best_route"],
                    "Hop Count": cell["hop_count"],
                    "Amount Out": cell["amount_out"],
                }
            )

    route_df = pd.DataFrame(route_rows)
    st.dataframe(route_df, width="stretch")

    st.subheader("Pairwise Amount Out")
    st.bar_chart(route_df.set_index("Input")["Amount Out"])

    st.json(matrix)

# --------------------------------------------------
# Price Impact Analytics
# --------------------------------------------------

elif page == "Price Impact Analytics":
    st.header("Price Impact Analytics")

    pool_choice = st.selectbox(
        "Pool",
        ["PoolAB", "PoolBC", "PoolBD", "PoolCD"],
        key="impact_pool",
    )

    pool_tokens = {
        "PoolAB": ["TokenA", "TokenB"],
        "PoolBC": ["TokenB", "TokenC"],
        "PoolBD": ["TokenB", "TokenD"],
        "PoolCD": ["TokenC", "TokenD"],
    }

    input_token = st.selectbox(
        "Input Token",
        pool_tokens[pool_choice],
        key="impact_token",
    )

    impact = get(
        "/analytics/price-impact",
        {
            "pool": pool_choice,
            "input_token": input_token,
        },
    )

    if impact.get("error"):
        st.error(impact["detail"])
    else:
        st.metric("Mid Price", round(impact["mid_price"], 6))

        impact_df = pd.DataFrame(impact["results"])
        st.dataframe(impact_df, width="stretch")

        st.subheader("Trade Size vs Price Impact %")
        st.line_chart(impact_df.set_index("trade_size")["price_impact_pct"])

        st.subheader("Trade Size vs Execution Price")
        st.line_chart(impact_df.set_index("trade_size")["execution_price"])

        st.subheader("Trade Size vs Amount Out")
        st.line_chart(impact_df.set_index("trade_size")["amount_out"])

# --------------------------------------------------
# Arbitrage Simulator
# --------------------------------------------------

elif page == "Arbitrage Simulator":
    st.header("Arbitrage Simulator")

    sim_amount = st.number_input(
        "Starting Amount",
        min_value=0.0,
        value=10.0,
        key="arb_sim_amount",
    )

    sim = get(
        "/analytics/arbitrage-simulator",
        {"amount_in": sim_amount},
    )

    best = sim.get("best_cycle")

    if best:
        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Best Cycle", best["cycle"])
        c2.metric("Final Amount", round(best["final_amount"], 6))
        c3.metric("Profit", round(best["profit"], 6))
        c4.metric("Profit %", round(best["profit_pct"], 6))

        cycles_df = pd.DataFrame(sim["cycles"])
        st.subheader("Cycle Ranking")
        st.dataframe(cycles_df.drop(columns=["steps"]), width="stretch")

        st.subheader("Profit % by Cycle")
        st.bar_chart(cycles_df.set_index("cycle")["profit_pct"])

        st.subheader("Best Cycle Steps")
        st.dataframe(pd.DataFrame(best["steps"]), width="stretch")

        st.json(sim)
    else:
        st.info("No valid arbitrage cycles found.")

# --------------------------------------------------
# MEV Simulator
# --------------------------------------------------

elif page == "MEV Simulator":
    st.header("MEV Impact Simulator")

    st.caption("Educational simulation of how large trades can create execution impact and MEV opportunities.")

    pool_choice = st.selectbox(
        "Pool",
        ["PoolAB", "PoolBC", "PoolBD", "PoolCD"],
        key="mev_pool",
    )

    pool_tokens = {
        "PoolAB": ["TokenA", "TokenB"],
        "PoolBC": ["TokenB", "TokenC"],
        "PoolBD": ["TokenB", "TokenD"],
        "PoolCD": ["TokenC", "TokenD"],
    }

    trader_token = st.selectbox(
        "Trader Input Token",
        pool_tokens[pool_choice],
        key="mev_token",
    )

    col1, col2 = st.columns(2)

    with col1:
        trader_order_size = st.number_input(
            "Trader Order Size",
            min_value=0.0,
            value=100.0,
            key="mev_victim_amount",
        )

    with col2:
        tx_cost = st.number_input(
            "Estimated Transaction Cost",
            min_value=0.0,
            value=0.05,
            key="mev_gas_cost",
        )

    mev = get(
        "/analytics/mev-simulator",
        {
            "pool": pool_choice,
            "victim_input_token": trader_token,
            "victim_amount": trader_order_size,
            "gas_cost": tx_cost,
        },
    )

    if mev.get("error"):
        st.error(mev["detail"])
    else:
        best = mev["best_simulation"]

        m1, m2, m3, m4 = st.columns(4)

        m1.metric("Most Profitable MEV Size", round(mev["best_attacker_amount"], 6))
        m2.metric("Best Net Profit", round(mev["best_net_profit"], 6))
        m3.metric("Trader Impact %", round(best["victim_loss_pct"], 6))
        m4.metric("Profitable After Costs", str(best["profitable_after_gas"]))

        sim_df = pd.DataFrame(mev["simulations"]).rename(columns={
            "attacker_amount": "MEV Trader Size",
            "victim_output_without_attack": "Trader Output Without MEV",
            "attacker_front_run_output": "MEV Front-Run Output",
            "victim_output_after_front_run": "Trader Output After MEV",
            "attacker_back_run_output": "MEV Back-Run Output",
            "victim_loss": "Trader Impact",
            "victim_loss_pct": "Trader Impact %",
            "gross_profit": "MEV Gross Profit",
            "gas_cost": "Transaction Cost",
            "net_profit": "MEV Net Profit",
            "gross_profit_pct": "MEV Gross Return %",
            "net_profit_pct": "MEV Net Return %",
            "profitable_after_gas": "Profitable After Costs",
        })

        st.subheader("MEV Size Analysis")
        st.dataframe(sim_df, width="stretch")

        st.subheader("MEV Size vs Net Profit")
        st.line_chart(sim_df.set_index("MEV Trader Size")["MEV Net Profit"])

        st.subheader("MEV Size vs Gross Profit")
        st.line_chart(sim_df.set_index("MEV Trader Size")["MEV Gross Profit"])

        st.subheader("MEV Size vs Trader Impact %")
        st.line_chart(sim_df.set_index("MEV Trader Size")["Trader Impact %"])

        st.subheader("Most Profitable Scenario")
        st.json(best)

        st.info(mev["notes"])
        st.json(mev)

# --------------------------------------------------
# MEV Heat Map
# --------------------------------------------------

elif page == "MEV Heat Map":
    st.header("MEV Opportunity Map")

    st.caption("Explore how trader order size and MEV trader size affect profitability.")

    pool_choice = st.selectbox(
        "Pool",
        ["PoolAB", "PoolBC", "PoolBD", "PoolCD"],
        key="heatmap_pool",
    )

    pool_tokens = {
        "PoolAB": ["TokenA", "TokenB"],
        "PoolBC": ["TokenB", "TokenC"],
        "PoolBD": ["TokenB", "TokenD"],
        "PoolCD": ["TokenC", "TokenD"],
    }

    victim_token = st.selectbox(
        "Trader Input Token",
        pool_tokens[pool_choice],
        key="heatmap_token",
    )

    gas_cost = st.number_input(
        "Estimated Transaction Cost",
        min_value=0.0,
        value=0.05,
        key="heatmap_gas_cost",
    )

    heatmap = get(
        "/analytics/mev-heatmap",
        {
            "pool": pool_choice,
            "victim_input_token": victim_token,
            "gas_cost": gas_cost,
        },
    )

    if heatmap.get("error"):
        st.error(heatmap["detail"])
    else:
        best = heatmap["best"]

        h1, h2, h3, h4 = st.columns(4)

        h1.metric("Highest Impact Trade Size", best["victim_amount"])
        h2.metric("Most Profitable MEV Size", best["attacker_amount"])
        h3.metric("Best Net Profit", round(best["net_profit"], 6))
        h4.metric("Trader Impact %", round(best["victim_loss_pct"], 6))

        rows_df = pd.DataFrame(heatmap["rows"]).rename(columns={
            "victim_amount": "Trader Order Size",
            "attacker_amount": "MEV Trader Size",
            "net_profit": "MEV Net Profit",
            "gross_profit": "MEV Gross Profit",
            "victim_loss_pct": "Trader Impact %",
            "profitable_after_gas": "Profitable After Costs",
        })

        st.subheader("MEV Opportunity Analysis")
        st.dataframe(rows_df, width="stretch")

        st.subheader("MEV Profit Map")

        pivot_profit = rows_df.pivot(
            index="Trader Order Size",
            columns="MEV Trader Size",
            values="MEV Net Profit",
        )

        fig_profit = px.imshow(
            pivot_profit,
            text_auto=".3f",
            aspect="auto",
            color_continuous_scale="RdYlGn",
            labels={
                "x": "MEV Trader Size",
                "y": "Trader Order Size",
                "color": "Net Profit",
            },
        )

        st.plotly_chart(fig_profit, use_container_width=True)

        st.subheader("Trader Impact Map")

        pivot_impact = rows_df.pivot(
            index="Trader Order Size",
            columns="MEV Trader Size",
            values="Trader Impact %",
        )

        fig_impact = px.imshow(
            pivot_impact,
            text_auto=".2f",
            aspect="auto",
            color_continuous_scale="Reds",
            labels={
                "x": "MEV Trader Size",
                "y": "Trader Order Size",
                "color": "Trader Impact %",
            },
        )

        st.plotly_chart(fig_impact, use_container_width=True)

        st.json(heatmap)

