import requests
import pandas as pd
import streamlit as st
import plotly.express as px

API = "http://127.0.0.1:8000"

st.set_page_config(page_title="Python DEX Dashboard", layout="wide")
st.title("Python DEX Quant Dashboard")


def get(path, params=None):
    response = requests.get(f"{API}{path}", params=params, timeout=10)
    if response.status_code != 200:
        return {
            "error": True,
            "status_code": response.status_code,
            "detail": response.text,
        }
    return response.json()


# --------------------------------------------------
# Sidebar Navigation
# --------------------------------------------------

if "page" not in st.session_state:
    st.session_state.page = "Overview"

st.sidebar.title("Navigation")

if st.sidebar.button("Overview", width="stretch"):
    st.session_state.page = "Overview"

st.sidebar.divider()

st.sidebar.header("Trading")

if st.sidebar.button("Swap Quotes", width="stretch"):
    st.session_state.page = "Swap Quotes"

if st.sidebar.button("Route Optimizer", width="stretch"):
    st.session_state.page = "Route Optimizer"

st.sidebar.divider()

st.sidebar.header("Market Analytics")

if st.sidebar.button("Token Exchange Rates", width="stretch"):
    st.session_state.page = "Token Exchange Rates"

if st.sidebar.button("Price Impact Analytics", width="stretch"):
    st.session_state.page = "Price Impact Analytics"

if st.sidebar.button("Route Optimizer Heat Map", width="stretch"):
    st.session_state.page = "Route Optimizer Heat Map"

if st.sidebar.button("AMM Comparison", width="stretch"):
    st.session_state.page = "AMM Comparison"

st.sidebar.divider()

st.sidebar.header("Strategy Research")

if st.sidebar.button("Route Spread Scanner", width="stretch"):
    st.session_state.page = "Route Spread Scanner"

if st.sidebar.button("Arbitrage Simulator", width="stretch"):
    st.session_state.page = "Arbitrage Simulator"

st.sidebar.divider()

st.sidebar.header("MEV Research")

if st.sidebar.button("MEV Impact Simulator", width="stretch"):
    st.session_state.page = "MEV Impact Simulator"

if st.sidebar.button("MEV Opportunity Map", width="stretch"):
    st.session_state.page = "MEV Opportunity Map"

if st.sidebar.button("Cross-Pool MEV", width="stretch"):
    st.session_state.page = "Cross-Pool MEV"

if st.sidebar.button("JIT Liquidity Simulator", width="stretch"):
    st.session_state.page = "JIT Liquidity Simulator"

page = st.session_state.page

tokens = ["TokenA", "TokenB", "TokenC", "TokenD"]
pools = ["PoolAB", "PoolBC", "PoolBD", "PoolCD"]

pool_tokens = {
    "PoolAB": ["TokenA", "TokenB"],
    "PoolBC": ["TokenB", "TokenC"],
    "PoolBD": ["TokenB", "TokenD"],
    "PoolCD": ["TokenC", "TokenD"],
}

# --------------------------------------------------
# Overview
# --------------------------------------------------

if page == "Overview":
    health = get("/rpc-health")
    tvl = get("/analytics/tvl")
    arb = get("/analytics/arbitrage")
    pools_data = get("/pools")
    prices = get("/analytics/prices")

    st.header("System Overview")

    best_arb = arb.get("best_opportunity") or {}

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("RPC Connected", str(health.get("connected", False)))
    c2.metric("Block Number", health.get("block_number", 0))
    c3.metric("Total TVL", round(tvl.get("total_tvl", 0), 4))
    c4.metric("Arb Spread %", round(best_arb.get("spread_pct", 0), 4))

    st.divider()
    st.header("Wallet State")

    balance_rows = []
    allowance_rows = []

    for token in tokens:
        bal = get("/balance", {"token": token})
        alw = get("/allowance", {"token": token})

        balance_rows.append({"Token": token, "Balance": bal.get("balance", 0)})
        allowance_rows.append({"Token": token, "Router Allowance": alw.get("allowance", 0)})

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

    for pool_name, pool in pools_data.items():
        pool_tvl = tvl.get("pools", {}).get(pool_name, {}).get("tvl", 0)
        price = prices.get(pool_name, {}).get("price_token0_in_token1", 0)

        pool_rows.append(
            {
                "Pool": pool_name,
                "Reserve0": pool.get("reserve0", 0),
                "Reserve1": pool.get("reserve1", 0),
                "TVL": pool_tvl,
                "Price Token0/Token1": price,
            }
        )

    pool_df = pd.DataFrame(pool_rows)
    st.dataframe(pool_df, width="stretch")

    if not pool_df.empty:
        st.subheader("TVL by Pool")
        st.bar_chart(pool_df.set_index("Pool")["TVL"])

        st.subheader("Reserve Distribution")
        st.bar_chart(pool_df.set_index("Pool")[["Reserve0", "Reserve1"]])

# --------------------------------------------------
# Quote Engine
# --------------------------------------------------

elif page == "Swap Quotes":
    st.header("Swap Quotes")

    quote_mode = st.radio(
        "Quote Type",
        ["Pool Quote", "Best Route Quote"],
        horizontal=True,
    )

    amount = st.number_input("Amount In", min_value=0.0, value=10.0)

    if quote_mode == "Pool Quote":
        pool_choice = st.selectbox("Pool", pools)
        token_choice = st.selectbox("Input Token", pool_tokens[pool_choice])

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
# Route Spread Scanner
# --------------------------------------------------

elif page == "Route Spread Scanner":
    st.header("Route Spread Scanner")

    arb_amount = st.number_input(
        "Route Scan Amount",
        min_value=0.0,
        value=10.0,
        key="arb_amount",
    )

    arb = get("/analytics/arbitrage", {"amount_in": arb_amount})

    if arb.get("error"):
        st.error(arb["detail"])
    else:
        best = arb.get("best_opportunity")

        if best:
            a1, a2, a3, a4 = st.columns(4)

            a1.metric("Best Pair", f'{best["input_token"]} -> {best["output_token"]}')
            a2.metric("Best Route", best["best_route"])
            a3.metric("Route Advantage %", round(best["spread_pct"], 4))
            a4.metric("Meaningful Difference", str(best["opportunity"]))

            st.subheader("Best Route Spread")
            st.json(best)
        else:
            st.info("No multi-route spread opportunities found.")

        opportunities = arb.get("opportunities", [])
        if opportunities:
            opp_df = pd.DataFrame(opportunities)
            st.subheader("All Route Spreads")
            st.dataframe(opp_df, width="stretch")

            chart_df = opp_df.copy()
            chart_df["pair"] = chart_df["input_token"] + " -> " + chart_df["output_token"]
            st.subheader("Route Advantage % by Token Pair")
            st.bar_chart(chart_df.set_index("pair")["spread_pct"])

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

    sim = get("/analytics/arbitrage-simulator", {"amount_in": sim_amount})
    best = sim.get("best_cycle")

    if best:
        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Best Arbitrage Cycle", best["cycle"])
        c2.metric("Final Position", round(best["final_amount"], 6))
        c3.metric("Profit", round(best["profit"], 6))
        c4.metric("Return %", round(best["profit_pct"], 6))

        cycles_df = pd.DataFrame(sim["cycles"])

        st.subheader("Arbitrage Opportunities")
        st.dataframe(cycles_df.drop(columns=["steps"]), width="stretch")

        st.subheader("Profit % by Cycle")
        st.bar_chart(cycles_df.set_index("cycle")["profit_pct"])

        st.subheader("Best Cycle Steps")
        st.dataframe(pd.DataFrame(best["steps"]), width="stretch")

        st.json(sim)
    else:
        st.info("No valid arbitrage cycles found.")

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

    comparison = get("/analytics/amm-comparison", {"amount_in": comparison_amount})

    comparison_rows = [
        {
            "AMM": "Constant Product",
            "Expected Output": comparison["constant_product"]["amount_out"],
            "Exchange Rate": comparison["constant_product"]["effective_rate"],
        },
        {
            "AMM": "Constant Sum",
            "Expected Output": comparison["constant_sum"]["amount_out"],
            "Exchange Rate": comparison["constant_sum"]["effective_rate"],
        },
        {
            "AMM": "Hybrid",
            "Expected Output": comparison["hybrid"]["amount_out"],
            "Exchange Rate": comparison["hybrid"]["effective_rate"],
        },
    ]

    comparison_df = pd.DataFrame(comparison_rows)

    st.dataframe(comparison_df, width="stretch")

    st.subheader("Output Comparison")
    st.bar_chart(comparison_df.set_index("AMM")["Expected Output"])

    st.subheader("Exchange Rate Comparison")
    st.bar_chart(comparison_df.set_index("AMM")["Exchange Rate"])

# --------------------------------------------------
# Route Optimizer
# --------------------------------------------------

elif page == "Route Optimizer":
    st.header("Route Optimizer")

    col1, col2, col3 = st.columns(3)

    with col1:
        input_token = st.selectbox("Input Token", tokens, index=0)

    with col2:
        output_options = [t for t in tokens if t != input_token]
        output_token = st.selectbox("Output Token", output_options, index=0)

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
        r3.metric("Expected Output", round(route["best_amount_out"], 6))
        r4.metric("Route Length", route.get("best_hop_count", 0))

        st.subheader("Recommended Route")
        st.success(route["best_route"])

        routes_df = pd.DataFrame(route["routes"])
        st.dataframe(routes_df, width="stretch")

        if not routes_df.empty and "amount_out" in routes_df.columns:
            st.subheader("Route Output Comparison")
            st.bar_chart(routes_df.set_index("name")["amount_out"])

        st.json(route)

# --------------------------------------------------
# Token Price Matrix
# --------------------------------------------------

elif page == "Token Exchange Rates":
    st.header("Token Exchange Rates")

    matrix_amount = st.number_input(
        "Reference Trade Size",
        min_value=0.0,
        value=1.0,
        key="matrix_amount",
    )

    matrix = get("/analytics/token-price-matrix", {"amount_in": matrix_amount})

    matrix_tokens = matrix["tokens"]

    rows = []
    for input_token in matrix_tokens:
        row = {"Input Token": input_token}
        for output_token in matrix_tokens:
            row[output_token] = matrix["matrix"][input_token][output_token]["amount_out"]
        rows.append(row)

    matrix_df = pd.DataFrame(rows).set_index("Input Token")
    st.dataframe(matrix_df, width="stretch")

    st.subheader("Best Routes")

    route_rows = []

    for input_token in matrix_tokens:
        for output_token in matrix_tokens:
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

# --------------------------------------------------
# Price Impact Analytics
# --------------------------------------------------

elif page == "Price Impact Analytics":
    st.header("Price Impact Analytics")

    pool_choice = st.selectbox("Pool", pools, key="impact_pool")
    input_token = st.selectbox("Input Token", pool_tokens[pool_choice], key="impact_token")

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

        st.subheader("Price Impact by Trade Size")
        st.line_chart(impact_df.set_index("trade_size")["price_impact_pct"])

        st.subheader("Execution Price by Trade Size")
        st.line_chart(impact_df.set_index("trade_size")["execution_price"])

        st.subheader("Expected Output by Trade Size")
        st.line_chart(impact_df.set_index("trade_size")["amount_out"])

# --------------------------------------------------
# MEV Simulator
# --------------------------------------------------

elif page == "MEV Impact Simulator":
    st.header("MEV Impact Simulator")

    st.caption("Educational simulation of how large trades can create execution impact and MEV opportunities.")

    pool_choice = st.selectbox("Pool", pools, key="mev_pool")
    trader_token = st.selectbox("Trader Input Token", pool_tokens[pool_choice], key="mev_token")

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

# --------------------------------------------------
# MEV Heat Map
# --------------------------------------------------

elif page == "MEV Opportunity Map":
    st.header("MEV Opportunity Map")

    st.caption("Explore how trader order size and MEV trader size affect profitability.")

    pool_choice = st.selectbox("Pool", pools, key="heatmap_pool")
    trader_token = st.selectbox("Trader Input Token", pool_tokens[pool_choice], key="heatmap_token")

    tx_cost = st.number_input(
        "Estimated Transaction Cost",
        min_value=0.0,
        value=0.05,
        key="heatmap_gas_cost",
    )

    heatmap = get(
        "/analytics/mev-heatmap",
        {
            "pool": pool_choice,
            "victim_input_token": trader_token,
            "gas_cost": tx_cost,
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

        st.plotly_chart(fig_profit, width="stretch")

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

        st.plotly_chart(fig_impact, width="stretch")

# --------------------------------------------------
# Cross-Pool MEV
# --------------------------------------------------

elif page == "Cross-Pool MEV":
    st.header("Cross-Pool MEV")

    st.caption("Estimate route-level MEV impact across multi-pool swaps.")

    col1, col2 = st.columns(2)

    with col1:
        input_token = st.selectbox("Trader Input Token", tokens, index=0, key="cross_mev_input")

    with col2:
        output_options = [t for t in tokens if t != input_token]
        output_token = st.selectbox("Trader Output Token", output_options, index=0, key="cross_mev_output")

    col3, col4, col5 = st.columns(3)

    with col3:
        trader_order_size = st.number_input(
            "Trader Order Size",
            min_value=0.0,
            value=100.0,
            key="cross_mev_victim",
        )

    with col4:
        mev_trader_size = st.number_input(
            "MEV Trader Size",
            min_value=0.0,
            value=25.0,
            key="cross_mev_attacker",
        )

    with col5:
        tx_cost = st.number_input(
            "Estimated Transaction Cost",
            min_value=0.0,
            value=0.05,
            key="cross_mev_gas",
        )

    cross_mev = get(
        "/analytics/cross-pool-mev",
        {
            "input_token": input_token,
            "output_token": output_token,
            "victim_amount": trader_order_size,
            "attacker_amount": mev_trader_size,
            "gas_cost": tx_cost,
        },
    )

    if cross_mev.get("error"):
        st.error(cross_mev["detail"])
        st.json(cross_mev)
    else:
        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Route", cross_mev["best_route"])
        c2.metric("Route Impact %", round(cross_mev["route_impact_pct"], 6))
        c3.metric("Estimated Profit", round(cross_mev["estimated_cross_pool_profit"], 6))
        c4.metric("Profitable After Costs", str(cross_mev["profitable_after_costs"]))

        st.subheader("Pools Used")
        st.write(" -> ".join(cross_mev["pools_used"]))

        route_df = pd.DataFrame([
            {"Scenario": "Baseline Route Output", "Amount": cross_mev["baseline_route_output"]},
            {"Scenario": "Impacted Route Output", "Amount": cross_mev["impacted_route_output"]},
        ])

        st.subheader("Route Output Comparison")
        st.dataframe(route_df, width="stretch")
        st.bar_chart(route_df.set_index("Scenario")["Amount"])

        first_pool_df = pd.DataFrame([cross_mev["first_pool_mev"]]).rename(columns={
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

        st.subheader("First Pool MEV Estimate")
        st.dataframe(first_pool_df, width="stretch")

        st.info(cross_mev["notes"])
        st.json(cross_mev)

# --------------------------------------------------
# Route Optimizer Heat Map
# --------------------------------------------------

elif page == "Route Optimizer Heat Map":
    st.header("Route Optimizer Heat Map")

    st.caption("Compare best execution output across all token pairs.")

    route_heatmap_amount = st.number_input(
        "Trade Size",
        min_value=0.0,
        value=10.0,
        key="route_heatmap_amount",
    )

    heatmap = get("/analytics/route-heatmap", {"amount_in": route_heatmap_amount})
    best = heatmap.get("best")

    if best:
        c1, c2, c3 = st.columns(3)
        c1.metric("Best Pair", f'{best["input_token"]} -> {best["output_token"]}')
        c2.metric("Best Output", round(best["best_amount_out"], 6))
        c3.metric("Route", best["best_route"])

    rows_df = pd.DataFrame(heatmap["rows"])

    st.subheader("Route Heat Map Data")
    st.dataframe(rows_df, width="stretch")

    pivot_output = rows_df.pivot(
        index="input_token",
        columns="output_token",
        values="best_amount_out",
    )

    fig_output = px.imshow(
        pivot_output,
        text_auto=".3f",
        aspect="auto",
        color_continuous_scale="Viridis",
        labels={
            "x": "Output Token",
            "y": "Input Token",
            "color": "Best Output",
        },
    )

    st.subheader("Best Output Heat Map")
    st.plotly_chart(fig_output, width="stretch")

    pivot_hops = rows_df.pivot(
        index="input_token",
        columns="output_token",
        values="best_hop_count",
    )

    fig_hops = px.imshow(
        pivot_hops,
        text_auto=".0f",
        aspect="auto",
        color_continuous_scale="Blues",
        labels={
            "x": "Output Token",
            "y": "Input Token",
            "color": "Hop Count",
        },
    )

    st.subheader("Best Route Hop Count Map")
    st.plotly_chart(fig_hops, width="stretch")

# --------------------------------------------------
# JIT Liquidity Simulator
# --------------------------------------------------

elif page == "JIT Liquidity Simulator":
    st.header("JIT Liquidity Simulator")

    st.caption("Estimate fee capture from temporarily adding liquidity before a large trade.")

    pool_choice = st.selectbox("Pool", pools, key="jit_pool")
    trader_token = st.selectbox(
        "Trader Input Token",
        pool_tokens[pool_choice],
        key="jit_token",
    )

    col1, col2 = st.columns(2)

    with col1:
        trader_amount = st.number_input(
            "Trader Order Size",
            min_value=0.0,
            value=100.0,
            key="jit_trader_amount",
        )

    with col2:
        jit_liquidity = st.number_input(
            "Temporary Liquidity Per Side",
            min_value=0.0,
            value=250.0,
            key="jit_liquidity",
        )

    jit = get(
        "/analytics/jit-liquidity",
        {
            "pool": pool_choice,
            "trader_input_token": trader_token,
            "trader_amount": trader_amount,
            "jit_liquidity": jit_liquidity,
        },
    )

    if jit.get("error"):
        st.error(jit["detail"])
    else:
        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Capital Required", round(jit["capital_required"], 6))
        c2.metric("Fees Earned", round(jit["jit_fee_earned"], 6))
        c3.metric("Liquidity Share", round(jit["jit_liquidity_share"], 6))
        c4.metric("Return on Capital %", round(jit["return_on_capital_pct"], 6))

        rows = [
            {"Metric": "Capital Required", "Value": jit["capital_required"]},
            {"Metric": "Total Fee Generated", "Value": jit["total_fee_generated"]},
            {"Metric": "JIT Fee Earned", "Value": jit["jit_fee_earned"]},
            {"Metric": "Return on Capital %", "Value": jit["return_on_capital_pct"]},
        ]

        jit_df = pd.DataFrame(rows)

        st.subheader("JIT Liquidity Summary")
        st.dataframe(jit_df, width="stretch")

        st.subheader("JIT Liquidity Economics")
        st.bar_chart(jit_df.set_index("Metric")["Value"])

        st.info(jit["notes"])
        st.json(jit)

