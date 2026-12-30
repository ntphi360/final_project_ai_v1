"""ECharts options for the supply chain overview."""

from typing import Any

import pandas as pd

from utils.formatting import money

COLORS = {"Doanh thu": "#2563EB", "Chi phí": "#F59E0B", "Lợi nhuận gộp": "#10B981"}
GRID = {"left": 5, "right": 14, "top": 34, "bottom": 3}
USD = {"type": "value", "axisLabel": {"formatter": "$%,.0f"}}
DAYS = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ nhật"]
SHIP_MODES = ("Same Day", "First Class", "Second Class", "Standard Class")
SHIP_COLORS = {
    "Same Day": "#2563EB",
    "First Class": "#F59E0B",
    "Second Class": "#10B981",
    "Standard Class": "#748094",
}
DISTANCE_BINS = [-float("inf"), 1000, 2000, 3000, 4000, float("inf")]
DISTANCE_LABELS = (
    "<1,000 km", "1,000–2,000 km", "2,000–3,000 km", "3,000–4,000 km", ">4,000 km",
)

# Keep axis titles inside the chart and reserve a separate row for the legend.
SHIPPING_GRID = {**GRID, "top": 24, "bottom": 6, "outerBoundsMode": "same"}
SHIPPING_DAYS_AXIS = {"type": "value", "name": "Số ngày", "nameLocation": "middle", "nameGap": 30, "min": 0}


def shipping_bar_media(value: str = "{c}") -> list[dict[str, Any]]:
    """Use angled category labels and omit the repeated day unit on narrow cards."""
    return [
        {
            "query": {"maxWidth": 540},
            "option": {
                "xAxis": {"axisLabel": {"rotate": 36, "margin": 12}},
                "series": [{"label": {"formatter": value}}],
            },
        },
        {
            "option": {
                "xAxis": {"axisLabel": {"rotate": 0, "margin": 8}},
                "series": [{"label": {"formatter": value + " ngày"}}],
            },
        },
    ]


def trend(monthly: pd.DataFrame, previous: pd.DataFrame) -> dict[str, Any]:
    source = pd.DataFrame({"Tháng": pd.DatetimeIndex(monthly.index).strftime("%m/%y")})
    series = []
    for field, name in zip(("Sales", "Cost", "Gross Profit"), COLORS, strict=True):
        for prior, frame in ((False, monthly), (True, previous)):
            if frame.empty:
                continue
            label = name + (" kỳ trước" if prior else "")
            source[label] = frame[field].round(2).values
            series.append({
                "name": label, "type": "line", "showSymbol": False,
                "color": COLORS[name], "smooth": 0.2,
                "lineStyle": {"type": "dashed" if prior else "solid", "width": 1.5 if prior else 2.5},
                "areaStyle": {"opacity": 0 if prior else 0.10},
                "encode": {"x": "Tháng", "y": label, "tooltip": label},
            })
    return {
        "dataset": {"source": source}, "series": series,
        "tooltip": {"trigger": "axis", "valueFormatter": "$%,.2f"},
        "legend": {"type": "scroll", "left": 0, "top": 0, "itemWidth": 16},
        "grid": GRID, "xAxis": {"type": "category", "boundaryGap": False}, "yAxis": USD,
    }


def waterfall(sales: float, cost: float, profit: float) -> dict[str, Any]:
    source = pd.DataFrame({
        "Khoản mục": list(COLORS), "Nền": [0, profit, 0],
        "Giá trị": [sales, cost, profit],
        "Nhãn": [money(v, compact=True) for v in (sales, -cost, profit)],
        "USD": [money(v) for v in (sales, -cost, profit)],
    })
    bar = {"type": "bar", "stack": "bridge", "stackStrategy": "all", "barWidth": "52%"}
    return {
        "dataset": {"source": source}, "grid": GRID,
        "xAxis": {"type": "category", "axisLabel": {"interval": 0, "fontSize": 10}},
        "yAxis": {"type": "value", "axisLabel": {"formatter": "compact"}},
        "color": list(COLORS.values()),
        "tooltip": {"trigger": "item", "formatter": "{b} · {@USD}"},
        "series": [
            {**bar, "silent": True, "itemStyle": {"color": "transparent"},
             "tooltip": {"show": False}, "encode": {"x": "Khoản mục", "y": "Nền"}},
            {**bar, "name": "USD", "colorBy": "data",
             "label": {"show": True, "position": "top", "formatter": "{@Nhãn}"},
             "encode": {"x": "Khoản mục", "y": "Giá trị"}},
        ],
    }


def heatmap(orders: pd.DataFrame) -> dict[str, Any]:
    dates = orders["Order Date"].dt
    months = pd.period_range(dates.to_period("M").min(), dates.to_period("M").max(), freq="M")
    grid = pd.MultiIndex.from_product([months, range(7)], names=["Tháng", "Ngày"])
    units = orders.groupby([dates.to_period("M"), dates.weekday])["Units"].sum()
    source = units.reindex(grid, fill_value=0).rename("Sản lượng").reset_index()
    source["Tháng"] = source["Tháng"].dt.strftime("%m/%y")
    source["Ngày"] = source["Ngày"].map(dict(enumerate(DAYS)))
    return {
        "dataset": {"source": source},
        "grid": {**GRID, "top": 4, "bottom": 44},
        "xAxis": {"type": "category"}, "yAxis": {"type": "category", "inverse": True},
        "tooltip": {"formatter": "{@Ngày} · {@Tháng} · {@Sản lượng} đơn vị"},
        "visualMap": {
            "min": 0, "max": max(1, int(source["Sản lượng"].max())), "dimension": 2,
            "orient": "horizontal", "left": "center", "bottom": 0,
            "text": ["Cao", "Thấp"], "itemWidth": 10, "itemHeight": 180,
            "inRange": {"color": ["#EFF6FF", "#93C5FD", "#3B82F6", "#1E40AF"]},
        },
        "series": [{"type": "heatmap", "encode": {"x": 0, "y": 1, "value": 2},
                    "itemStyle": {"borderColor": "#FFFFFF", "borderWidth": 1}}],
    }


def shipping_days(orders: pd.DataFrame) -> dict[str, Any]:
    """Return the distribution of delivery days."""
    source = (
        orders["Shipping Days"]
        .dropna()
        .astype(int)
        .value_counts()
        .sort_index()
        .rename_axis("Số ngày giao")
        .rename("Số đơn")
        .reset_index()
    )
    source["Số ngày giao"] = source["Số ngày giao"].astype(str)
    return {
        "dataset": {"source": source},
        "grid": {**GRID, "bottom": 28},
        "xAxis": {"type": "category", "name": "Ngày"},
        "yAxis": {"type": "value", "name": "Đơn"},
        "tooltip": {"trigger": "axis"},
        "series": [{"type": "bar", "encode": {"x": "Số ngày giao", "y": "Số đơn"}}],
    }


def shipping_by_mode(orders: pd.DataFrame) -> dict[str, Any]:
    """Compare median and average delivery days by shipping mode."""
    source = (
        orders.groupby("Ship Mode", as_index=False)["Shipping Days"]
        .agg(Trung_vị="median", Trung_bình="mean")
        .rename(columns={"Ship Mode": "Phương thức"})
        .round(2)
    )
    return {
        "dataset": {"source": source},
        "grid": {**GRID, "bottom": 52},
        "xAxis": {"type": "category", "axisLabel": {"interval": 0, "rotate": 18}},
        "yAxis": {"type": "value", "name": "Ngày"},
        "legend": {"top": 0},
        "tooltip": {"trigger": "axis"},
        "series": [
            {"name": "Trung vị", "type": "bar", "encode": {"x": "Phương thức", "y": "Trung_vị"}},
            {"name": "Trung bình", "type": "bar", "encode": {"x": "Phương thức", "y": "Trung_bình"}},
        ],
    }


def shipping_time_by_mode(orders: pd.DataFrame) -> dict[str, Any]:
    """Average delivery days per shipping mode, coloured by mode."""
    days = orders.dropna(subset=["Shipping Days"])
    summary = days.groupby("Ship Mode", as_index=False)["Shipping Days"].mean().round(2)
    order = {mode: index for index, mode in enumerate(SHIP_MODES)}
    summary["_order"] = summary["Ship Mode"].map(order).fillna(len(order))
    summary = summary.sort_values("_order")
    data = [
        {
            "value": float(row["Shipping Days"]),
            "name": row["Ship Mode"],
            "itemStyle": {"color": SHIP_COLORS.get(row["Ship Mode"], COLORS["Doanh thu"])},
        }
        for _, row in summary.iterrows()
    ]
    return {
        "grid": SHIPPING_GRID,
        "media": shipping_bar_media(),
        "tooltip": {"trigger": "item", "valueFormatter": "%.1f ngày"},
        "xAxis": {"type": "category", "data": summary["Ship Mode"].tolist(), "axisLabel": {"interval": 0}},
        "yAxis": SHIPPING_DAYS_AXIS,
        "series": [{
            "type": "bar", "data": data, "barMaxWidth": 42,
            "itemStyle": {"borderRadius": [5, 5, 0, 0]},
            "label": {"show": True, "position": "top", "formatter": "{c} ngày"},
        }],
    }


def distance_vs_shipping_days(orders: pd.DataFrame) -> dict[str, Any]:
    """Scatter of delivery days against shipping distance, split by mode."""
    days = orders.dropna(subset=["Shipping Days", "osrm_distance"]).copy()
    if len(days) > 3000:
        days = days.sample(3000, random_state=42)
    series = []
    for mode in SHIP_MODES:
        points = days.loc[days["Ship Mode"] == mode, ["osrm_distance", "Shipping Days"]]
        if points.empty:
            continue
        series.append({
            "name": mode, "type": "scatter", "symbolSize": 5,
            "itemStyle": {"color": SHIP_COLORS[mode], "opacity": 0.6},
            "data": points.round(2).values.tolist(),
        })
    return {
        "grid": {**SHIPPING_GRID, "top": 38},
        "legend": {"type": "scroll", "top": 0, "left": 0, "itemWidth": 16},
        "tooltip": {"trigger": "item"},
        "xAxis": {
            "type": "value", "name": "Khoảng cách (km)", "nameLocation": "middle", "nameGap": 30,
            "axisLabel": {"hideOverlap": True},
        },
        "yAxis": SHIPPING_DAYS_AXIS,
        "series": series,
    }


def shipping_days_distribution(orders: pd.DataFrame) -> dict[str, Any]:
    """Count of orders per delivery day, split by shipping mode."""
    days = orders.dropna(subset=["Shipping Days"])
    days = days.assign(Ngày=days["Shipping Days"].astype(int))
    labels = list(range(int(days["Ngày"].min()), int(days["Ngày"].max()) + 1))
    series = []
    for mode in SHIP_MODES:
        subset = days.loc[days["Ship Mode"] == mode, "Ngày"].value_counts()
        if subset.empty:
            continue
        series.append({
            "name": mode, "type": "bar", "barMaxWidth": 26,
            "itemStyle": {"color": SHIP_COLORS[mode], "borderRadius": [4, 4, 0, 0]},
            "data": [int(subset.get(label, 0)) for label in labels],
        })
    return {
        "grid": {**SHIPPING_GRID, "top": 38},
        "legend": {"type": "scroll", "top": 0, "left": 0, "itemWidth": 16},
        "tooltip": {"trigger": "axis"},
        "xAxis": {
            "type": "category", "data": [str(label) for label in labels],
            "name": "Thời gian giao (ngày)", "nameLocation": "middle", "nameGap": 30,
        },
        "yAxis": {"type": "value", "name": "Số đơn", "nameLocation": "middle", "nameGap": 46},
        "series": series,
    }


def shipping_days_by_distance(orders: pd.DataFrame) -> dict[str, Any]:
    """Average delivery days per distance band."""
    days = orders.dropna(subset=["Shipping Days", "osrm_distance"]).copy()
    days["Khoảng cách"] = pd.cut(
        days["osrm_distance"], bins=DISTANCE_BINS, labels=DISTANCE_LABELS,
    )
    summary = days.groupby("Khoảng cách", observed=False, as_index=False)["Shipping Days"].mean().round(2)
    summary = summary.dropna(subset=["Shipping Days"])
    return {
        "grid": SHIPPING_GRID,
        "media": shipping_bar_media(),
        "tooltip": {"trigger": "item", "valueFormatter": "%.2f ngày"},
        "xAxis": {"type": "category", "data": summary["Khoảng cách"].astype(str).tolist(),
                  "axisLabel": {"interval": 0}},
        "yAxis": SHIPPING_DAYS_AXIS,
        "series": [{
            "type": "bar", "barMaxWidth": 42,
            "data": [
                {"value": float(row["Shipping Days"]), "itemStyle": {"color": COLORS["Doanh thu"]}}
                for _, row in summary.iterrows()
            ],
            "itemStyle": {"borderRadius": [5, 5, 0, 0]},
            "label": {"show": True, "position": "top", "formatter": "{c} ngày"},
        }],
    }


def region_summary(orders: pd.DataFrame) -> dict[str, Any]:
    """Compare sales and gross profit by region."""
    source = (
        orders.groupby("Region", as_index=False)[["Sales", "Gross Profit"]]
        .sum()
        .sort_values("Sales", ascending=False)
        .round(2)
    )
    return {
        "dataset": {"source": source},
        "grid": {**GRID, "bottom": 30},
        "xAxis": {"type": "category"},
        "yAxis": {"type": "value", "axisLabel": {"formatter": "compact"}},
        "legend": {"top": 0},
        "tooltip": {"trigger": "axis", "valueFormatter": "$%,.0f"},
        "series": [
            {"name": "Doanh thu", "type": "bar", "encode": {"x": "Region", "y": "Sales"}},
            {"name": "Lợi nhuận gộp", "type": "bar", "encode": {"x": "Region", "y": "Gross Profit"}},
        ],
    }


def sales_profit_scatter(orders: pd.DataFrame) -> dict[str, Any]:
    """Show the relationship between sales and gross profit per order line."""
    source = orders[["Sales", "Gross Profit", "Units"]].dropna().copy()
    source = source.rename(columns={"Gross Profit": "Lợi nhuận gộp", "Sales": "Doanh thu"})
    if len(source) > 3000:
        source = source.sample(3000, random_state=42)
    return {
        "dataset": {"source": source},
        "grid": {**GRID, "top": 12, "bottom": 28},
        "xAxis": {"type": "value", "name": "Doanh thu", "axisLabel": {"formatter": "compact"}},
        "yAxis": {"type": "value", "name": "Lợi nhuận", "axisLabel": {"formatter": "compact"}},
        "tooltip": {"trigger": "item"},
        "series": [{"type": "scatter", "symbolSize": 7, "encode": {"x": "Doanh thu", "y": "Lợi nhuận gộp", "tooltip": ["Doanh thu", "Lợi nhuận gộp", "Units"]}}],
    }


def factories(profits: pd.Series) -> dict[str, Any]:
    source = profits.rename("Lợi nhuận").rename_axis("Nhà máy").reset_index()
    base = {"dataset": {"source": source}, "tooltip": {"valueFormatter": "$%,.2f"}}
    if profits.min() < 0 or profits.sum() == 0:
        return {
            **base, "grid": GRID, "xAxis": USD, "yAxis": {"type": "category"},
            "series": [{"type": "bar", "selectedMode": "single",
                        "encode": {"x": 1, "y": 0, "tooltip": 1}}],
        }
    return {
        **base, "tooltip": {"formatter": "{b} · ${@Lợi nhuận} ({d}%)"},
        "color": ["#2563EB", "#10B981", "#F59E0B", "#7C3AED", "#0891B2", "#E85979"],
        "title": {"text": money(profits.sum(), compact=True), "subtext": "Lợi nhuận gộp",
                  "textAlign": "center", "textStyle": {"fontSize": 22}},
        "legend": {"bottom": 0, "icon": "circle", "itemWidth": 9, "itemHeight": 9,
                   "selectedMode": False},
        "series": [{"type": "pie", "center": ["50%", "42%"], "radius": ["54%", "76%"],
                    "padAngle": 2, "itemStyle": {"borderRadius": 5}, "label": {"show": False},
                    "selectedMode": "single", "encode": {"itemName": 0, "value": 1}}],
        # ECharts measures the card itself, including changes when the sidebar closes.
        "media": [
            {"query": {"minWidth": 460}, "option": {
                "legend": {"orient": "vertical", "left": "auto", "right": "4%",
                           "top": "middle", "bottom": "auto", "itemGap": 16},
                "title": {"left": "36%", "top": "42%"},
                "series": [{"center": ["36%", "50%"], "radius": ["56%", "80%"]}],
            }},
            {"option": {
                "legend": {"orient": "horizontal", "left": "center", "right": "auto",
                           "top": "auto", "bottom": 0, "itemGap": 10},
                "title": {"left": "50%", "top": "34%"},
                "series": [{"center": ["50%", "42%"], "radius": ["54%", "76%"]}],
            }},
        ],
    }
