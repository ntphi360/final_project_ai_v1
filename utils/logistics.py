"""Order-level measures for the logistics page."""

import pandas as pd


def shipments(lines: pd.DataFrame, limit: int) -> pd.DataFrame:
    """Count each order once, even when it contains several product lines."""
    columns = [
        "Order ID", "Order Date", "Ship Date", "Factory", "Ship Mode", "City",
        "State/Province", "Region", "Shipping Days", "osrm_distance",
        "coordinates", "coordinates_factory",
    ]
    orders = lines[columns].dropna(subset=["Order ID", "Order Date"]).drop_duplicates("Order ID").copy()
    orders["Destination"] = orders["City"].str.cat(orders["State/Province"], sep=", ")
    days = orders["Shipping Days"].where(orders["Shipping Days"] >= 0)
    orders["Shipping Days"] = days
    orders["Within"] = days.le(limit).where(days.notna()).astype(float)
    orders["Above"] = days.gt(limit)
    orders["Status"] = orders["Above"].map({True: f"Trên {limit} ngày", False: f"Trong {limit} ngày"})
    orders.loc[days.isna(), "Status"] = "Thiếu ngày xuất"
    return orders


def network(orders: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Use city and state together so cities sharing a name stay distinct."""
    points = orders.copy()
    for source, lon, lat in (
        ("coordinates_factory", "fx", "fy"), ("coordinates", "lon", "lat"),
    ):
        parts = points[source].str.partition(",")
        x = pd.to_numeric(parts[0], errors="coerce")
        y = pd.to_numeric(parts[2], errors="coerce")
        valid = x.between(-180, 180) & y.between(-90, 90)
        points[lon], points[lat] = x.where(valid), y.where(valid)

    measures = {
        "volume": ("Order ID", "size"), "within": ("Within", "mean"),
        "above": ("Above", "sum"), "fx": ("fx", "mean"), "fy": ("fy", "mean"),
    }
    hubs = points.groupby("Factory", as_index=False).agg(**measures)
    lanes = points.groupby(["Factory", "Destination"], as_index=False).agg(
        **measures, lon=("lon", "mean"), lat=("lat", "mean"), km=("osrm_distance", "mean"),
    )
    for frame in (hubs, lanes):
        frame["within"] *= 100
        frame.sort_values("volume", ascending=False, kind="stable", inplace=True, ignore_index=True)
    return hubs, lanes


def indicators(orders: pd.DataFrame) -> tuple[float, int, int, float]:
    return (
        orders["Within"].mean() * 100,
        len(orders),
        int(orders["Above"].sum()),
        orders["Shipping Days"].mean(),
    )


def rate_by_mode(orders: pd.DataFrame, smooth: bool) -> pd.DataFrame:
    """Rolling share uses order counts, including dates with no orders in the calendar."""
    valid = orders.dropna(subset=["Within", "Ship Mode"])
    if valid.empty:
        return pd.DataFrame()
    daily = valid.groupby(["Order Date", "Ship Mode"])["Within"].agg(["sum", "count"]).unstack()
    daily = daily.asfreq("D", fill_value=0).fillna(0)
    if smooth:
        daily = daily.rolling(7, min_periods=1).sum()
    rates = daily["sum"].div(daily["count"].where(daily["count"] > 0)).mul(100)
    rates.index = rates.index.strftime("%d/%m/%Y")
    return rates.round(1).reset_index(names="Ngày đặt")


def order_report(orders: pd.DataFrame) -> pd.DataFrame:
    report = orders.sort_values(["Shipping Days", "Order Date"], ascending=False)
    return report[[
        "Order ID", "Factory", "Destination", "Ship Mode", "Order Date", "Ship Date",
        "Shipping Days", "osrm_distance", "Status",
    ]].rename(columns={
        "Order ID": "Mã đơn", "Factory": "Nhà máy", "Destination": "Điểm đến",
        "Ship Mode": "Dịch vụ", "Order Date": "Ngày đặt", "Ship Date": "Ngày xuất",
        "Shipping Days": "Số ngày", "osrm_distance": "Khoảng cách (km)", "Status": "Phân nhóm",
    }).reset_index(drop=True)
