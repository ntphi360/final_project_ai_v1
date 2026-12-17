"""Synthetic monthly sales for the overview. No external data sources."""

import numpy as np
import pandas as pd
import streamlit as st

from components.header import FACTORIES, PRODUCTS, REGIONS, TRANSPORT_METHODS, HeaderFilters


@st.cache_data(show_spinner=False)
def demo_orders() -> pd.DataFrame:
    rng = np.random.default_rng(42)
    products = [f"Sản phẩm {c}" for c in "ABCDEFGHIJKLMNO"]
    dates = pd.date_range("2022-01-01", periods=48, freq="MS")
    index = pd.MultiIndex.from_product(
        [dates, FACTORIES[1:], products, REGIONS[1:], TRANSPORT_METHODS[1:]],
        names=["Month", "Factory", "Product", "Region", "Transport"],
    )
    orders = index.to_frame(index=False)
    n = len(orders)
    month, factory, product, region, transport = (code.astype(int) for code in index.codes)
    orders["Order Date"] = orders["Month"] + pd.to_timedelta(rng.integers(0, 28, n), unit="D")
    orders["Group"] = np.take(["Thực phẩm", "Đồ uống", "Gia dụng"], product % 3)
    demand = (1 + month / 90) * (1 + 0.13 * np.cos((month + 1) * np.pi / 6))
    demand *= np.where(orders["Order Date"].dt.weekday >= 5, 0.48, 1)
    demand *= (1.4 - factory / 8) * (1 - region / 10) * (1 - transport / 6)
    demand *= np.where(product % 6 == factory, 2.2, 1)
    units = np.rint(demand * rng.uniform(15, 70, n)).astype(int)
    price = 12 + product * 2
    margin = 0.2 + (product % 5) / 20 + 0.035 * np.sin(month / 2) + rng.uniform(-0.05, 0.05, n)
    orders["Units"] = units
    orders["Sales"] = units * price
    orders["Cost"] = np.round(units * price * (1 - margin), 2)
    orders["Gross Profit"] = orders["Sales"] - orders["Cost"]
    return orders


def periods(filters: HeaderFilters) -> tuple[pd.DataFrame, pd.DataFrame]:
    orders = demo_orders()
    for column, value, default in (
        ("Factory", filters["factory"], FACTORIES[0]),
        ("Region", filters["region"], REGIONS[0]),
        ("Transport", filters["transport"], TRANSPORT_METHODS[0]),
        ("Product", filters["product"], PRODUCTS[0]),
    ):
        if value != default:
            orders = orders.loc[orders[column] == value]
    period = filters["period"] or "12M"
    if period == "Tất cả":
        return orders, orders.iloc[:0]
    months = int(period.removesuffix("M"))
    end = orders["Month"].max() + pd.DateOffset(months=1)
    start = end - pd.DateOffset(months=months)
    previous = start - pd.DateOffset(months=months)
    return orders.loc[orders.Month >= start], orders.loc[orders.Month.between(previous, start, inclusive="left")]


def summarize(orders: pd.DataFrame, by: str) -> pd.DataFrame:
    totals = orders.groupby(by)[["Sales", "Cost", "Gross Profit", "Units"]].sum()
    totals["Margin"] = 100 * totals["Gross Profit"] / totals.Sales.replace(0, np.nan)
    totals["Unit cost"] = totals.Cost / totals.Units.replace(0, np.nan)
    return totals


def top_products(orders: pd.DataFrame) -> pd.DataFrame:
    top = summarize(orders, "Product").nlargest(10, "Gross Profit")
    top["Group"] = orders.groupby("Product")["Group"].first()
    history = orders.groupby(["Product", "Month"])["Gross Profit"].sum().unstack(fill_value=0)
    top["Trend"] = history.loc[top.index].values.tolist()
    return top.reset_index()
