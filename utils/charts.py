"""ECharts options for the supply chain overview."""

from typing import Any

import pandas as pd

from utils.formatting import money

COLORS = {"Doanh thu": "#2563EB", "Chi phí": "#F59E0B", "Lợi nhuận gộp": "#10B981"}
GRID = {"left": 5, "right": 14, "top": 34, "bottom": 3}
USD = {"type": "value", "axisLabel": {"formatter": "$%,.0f"}}
DAYS = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ nhật"]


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
