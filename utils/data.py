"""Load and prepare the supply-chain dataset for the dashboard."""

from pathlib import Path
from typing import Literal

import numpy as np
import pandas as pd
import streamlit as st
from sqlalchemy import text

from components.header import FACTORIES, PRODUCTS, REGIONS, TRANSPORT_METHODS, HeaderFilters
from database.connection import get_engine


DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "data_cleaned.csv"
TABLE_NAME = "supply_chain_orders"
SCHEMA_NAME = "dbo"
DataSource = Literal["database", "csv"]

RAW_COLUMNS = (
    "Order ID", "Order Date", "Ship Date", "Ship Mode", "Customer ID",
    "Country/Region", "City", "State/Province", "Postal Code", "Division",
    "Region", "Product ID", "Product Name", "Sales", "Units",
    "Gross Profit", "Cost", "YearOrder", "YearShip", "MonthOrder",
    "MonthShip", "coordinates", "Factory", "coordinates_factory",
    "osrm_distance",
)


def _configured_source() -> DataSource:
    """Read the configured source, defaulting to SQL Server."""
    source = str(st.secrets.get("data_source", "database")).strip().lower()
    if source not in {"database", "csv"}:
        raise ValueError("data_source phải là 'database' hoặc 'csv'.")
    return source  # type: ignore[return-value]


def _load_from_csv() -> pd.DataFrame:
    if not DATA_PATH.is_file():
        raise FileNotFoundError(f"Không tìm thấy dataset CSV: {DATA_PATH}")
    return pd.read_csv(DATA_PATH)


def _load_from_database() -> pd.DataFrame:
    """Load the raw rows from the configured SQL Server table."""
    columns = ",\n            ".join(f"[{column}]" for column in RAW_COLUMNS)
    query = text(
        f"""SELECT
            {columns}
        FROM [{SCHEMA_NAME}].[{TABLE_NAME}]"""
    )
    with get_engine().connect() as connection:
        return pd.read_sql_query(query, connection)


def _prepare_orders(orders: pd.DataFrame) -> pd.DataFrame:
    """Normalize raw rows and create shared derived features."""
    missing = sorted(set(RAW_COLUMNS) - set(orders.columns))
    if missing:
        raise ValueError(f"Thiếu cột trong nguồn dữ liệu: {', '.join(missing)}")

    orders = orders.copy()
    for column in ("Order Date", "Ship Date"):
        orders[column] = pd.to_datetime(orders[column], errors="coerce")

    numeric_columns = (
        "Sales", "Units", "Gross Profit", "Cost", "osrm_distance",
    )
    for column in numeric_columns:
        orders[column] = pd.to_numeric(orders[column], errors="coerce")

    orders["Shipping Days"] = (
        orders["Ship Date"] - orders["Order Date"]
    ).dt.days
    sales = orders["Sales"].replace(0, np.nan)
    units = orders["Units"].replace(0, np.nan)
    orders["Profit Margin"] = orders["Gross Profit"] / sales
    orders["Sales per Unit"] = orders["Sales"] / units
    orders["Cost per Unit"] = orders["Cost"] / units
    orders["Profit per Unit"] = orders["Gross Profit"] / units
    orders["YearMonth"] = orders["Order Date"].dt.to_period("M").dt.to_timestamp()
    orders["Distance Group"] = (
        pd.cut(
            orders["osrm_distance"],
            bins=[-np.inf, 100, 500, 1000, np.inf],
            labels=["0–100 km", "101–500 km", "501–1,000 km", ">1,000 km"],
        )
        .astype("string")
        .fillna("Không có dữ liệu")
    )

    # Compatibility aliases used by the existing overview components.
    orders["Month"] = orders["YearMonth"]
    orders["Product"] = orders["Product Name"]
    orders["Transport"] = orders["Ship Mode"]
    orders["Group"] = orders["Division"]

    return orders.replace([np.inf, -np.inf], np.nan)


@st.cache_data(ttl="15m", show_spinner=False)
def load_orders(source: DataSource | None = None) -> pd.DataFrame:
    """Load and prepare orders from SQL Server, or CSV when explicitly selected."""
    selected_source = source or _configured_source()
    raw_orders = (
        _load_from_database()
        if selected_source == "database"
        else _load_from_csv()
    )
    return _prepare_orders(raw_orders)


def get_data_source(source: DataSource | None = None) -> str:
    """Return a user-facing label for the active data source."""
    selected_source = source or _configured_source()
    return "SQL Server · dbo.supply_chain_orders" if selected_source == "database" else "CSV · data/data_cleaned.csv"


def periods(filters: HeaderFilters) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return the selected period and the immediately preceding comparison period."""
    orders = load_orders()
    for column, value, default in (
        ("Factory", filters["factory"], FACTORIES[0]),
        ("Region", filters["region"], REGIONS[0]),
        ("Transport", filters["transport"], TRANSPORT_METHODS[0]),
        ("Product", filters["product"], PRODUCTS[0]),
    ):
        if value != default:
            orders = orders.loc[orders[column] == value]

    period = filters["period"] or "12M"
    if orders.empty or period == "Tất cả":
        return orders, orders.iloc[:0]

    months = int(period.removesuffix("M"))
    end = orders["Month"].max() + pd.DateOffset(months=1)
    start = end - pd.DateOffset(months=months)
    previous = start - pd.DateOffset(months=months)
    return (
        orders.loc[orders["Month"] >= start],
        orders.loc[orders["Month"].between(previous, start, inclusive="left")],
    )


def summarize(orders: pd.DataFrame, by: str) -> pd.DataFrame:
    """Aggregate core financial and volume measures without infinite values."""
    totals = orders.groupby(by)[["Sales", "Cost", "Gross Profit", "Units"]].sum()
    totals["Margin"] = 100 * totals["Gross Profit"] / totals["Sales"].replace(0, np.nan)
    totals["Unit cost"] = totals["Cost"] / totals["Units"].replace(0, np.nan)
    return totals.replace([np.inf, -np.inf], np.nan)


def top_products(orders: pd.DataFrame) -> pd.DataFrame:
    """Return the ten products with the highest gross profit."""
    top = summarize(orders, "Product").nlargest(10, "Gross Profit")
    top["Group"] = orders.groupby("Product")["Group"].first()
    history = orders.groupby(["Product", "Month"])["Gross Profit"].sum().unstack(fill_value=0)
    top["Trend"] = history.reindex(index=top.index, fill_value=0).values.tolist()
    return top.reset_index()
