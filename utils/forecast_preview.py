"""Historical references for the forecast screen. No trained model or saved predictions."""

from typing import Any

import pandas as pd

from utils.formatting import money, quantity


AVERAGE = "Trung bình 3 tháng"
LAST = "Tháng gần nhất"
YEAR = "Cùng kỳ năm trước"
METHODS = (AVERAGE, LAST, YEAR)
METRICS = {"Số lượng": "Units", "Doanh thu": "Sales"}


def monthly_data(
    lines: pd.DataFrame, months: pd.DatetimeIndex, by: str | None = None, field: str = "Units",
) -> pd.DataFrame:
    """Keep a common monthly calendar, even if a product didn't sell in a month."""
    if by:
        data = lines.groupby(["Month", by])[field].sum().unstack(fill_value=0)
    else:
        data = lines.groupby("Month")[["Units", "Sales"]].sum()
    return data.reindex(months, fill_value=0)


def reference(data: pd.DataFrame, future: pd.DatetimeIndex, method: str) -> pd.DataFrame:
    """Repeat a historical level or retrieve the corresponding months a year earlier."""
    if method == YEAR:
        return data.reindex(future - pd.DateOffset(years=1)).set_axis(future)
    count = 3 if method == AVERAGE else 1
    base = data.tail(count).mean() if len(data) >= count else data.iloc[:0].mean()
    return pd.DataFrame([base] * len(future), index=future)


def historical_errors(values: pd.Series) -> pd.DataFrame:
    """Absolute percentage error of each one-month reference over the last six months."""
    previous = values.shift(1)
    estimates = pd.DataFrame({
        AVERAGE: previous.rolling(3).mean(),
        LAST: previous,
        YEAR: values.shift(12),
    })
    return estimates.sub(values, axis=0).abs().div(values.abs().replace(0, float("nan")), axis=0).tail(6) * 100


def timeline(history: pd.Series, preview: pd.Series, previous: pd.Series, sales: bool) -> dict[str, Any]:
    dates = pd.DatetimeIndex(history.index.append(preview.index))
    frame = pd.DataFrame({"Thực tế": history, "Tham chiếu": preview}, index=dates)
    frame.loc[history.index[-1], "Tham chiếu"] = history.iloc[-1]
    frame.insert(0, "Tháng", dates.strftime("%m/%y"))
    series = [
        {
            "name": "Thực tế", "type": "line", "color": "#2563EB",
            "encode": {"x": "Tháng", "y": "Thực tế", "tooltip": "Thực tế"},
            "lineStyle": {"width": 3}, "areaStyle": {"opacity": 0.09},
            "showSymbol": len(history) <= 12, "symbolSize": 6, "smooth": 0.15,
        },
        {
            "name": "Tham chiếu", "type": "line", "color": "#7C3AED",
            "encode": {"x": "Tháng", "y": "Tham chiếu", "tooltip": "Tham chiếu"},
            "symbol": "circle", "symbolSize": 8,
            "lineStyle": {"width": 3, "type": "dashed"},
            "markArea": {"silent": True, "itemStyle": {"color": "rgba(124,58,237,0.07)"},
                         "data": [[{"xAxis": len(history) - 1}, {"xAxis": len(dates) - 1}]]},
        },
    ]
    if not previous.empty:
        frame["Kỳ trước"] = pd.Series(previous.to_numpy(), index=history.index[-len(previous):])
        series.append({
            "name": "Kỳ trước", "type": "line", "color": "#94A3B8",
            "encode": {"x": "Tháng", "y": "Kỳ trước", "tooltip": "Kỳ trước"},
            "showSymbol": False, "lineStyle": {"type": "dotted", "width": 2},
        })
    return {
        "dataset": {"source": frame.reset_index(drop=True)}, "series": series,
        "legend": {"top": 0, "left": 0, "itemWidth": 18, "type": "scroll"},
        "grid": {"top": 46, "bottom": 6, "left": 4, "right": 24},
        "tooltip": {"trigger": "axis", "valueFormatter": "$%,.2f" if sales else "%,.0f"},
        "xAxis": {"type": "category", "boundaryGap": False, "axisLabel": {"hideOverlap": True}},
        "yAxis": {"type": "value", "axisLabel": {"formatter": "$%,.0f" if sales else "%,.0f"}},
    }


def regional_mix(totals: pd.Series, sales: bool) -> dict[str, Any]:
    label = "Doanh thu" if sales else "Số lượng"
    value = money(totals.sum(), compact=True) if sales else quantity(totals.sum())
    return {
        "dataset": {"source": totals.rename(label).rename_axis("Khu vực").reset_index()},
        "color": ["#2563EB", "#14B8A6", "#8B5CF6", "#F59E0B"],
        "tooltip": {"trigger": "item", "formatter": "{b} · {d}%"},
        "legend": {"bottom": 3, "type": "scroll", "icon": "circle", "itemWidth": 10, "itemHeight": 10,
                   "selectedMode": False},
        "title": {"text": value, "subtext": label, "left": "center", "top": "34%",
                  "textStyle": {"fontSize": 22}},
        "series": [{
            "type": "pie", "center": ["50%", "45%"], "radius": ["54%", "79%"],
            "label": {"show": False}, "padAngle": 2, "itemStyle": {"borderRadius": 5},
            "encode": {"itemName": "Khu vực", "value": label},
        }],
    }
