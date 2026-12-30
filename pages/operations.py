"""Operations analysis page."""

import pandas as pd
import streamlit as st

from components.chart_card import chart_card
from components.header import render_header
from components.metric_card import metric_card
from utils import charts
from utils.data import get_data_source, periods
from utils.formatting import money, percent, quantity

BLUE = "#2563EB"


def _monthly_units(orders: pd.DataFrame) -> pd.DataFrame:
    return (
        orders.groupby("Month", as_index=False)["Units"].sum()
        .sort_values("Month").assign(**{"Tháng": lambda data: data["Month"].dt.strftime("%m/%y")})
        .rename(columns={"Units": "Sản lượng"})
    )


def _units_trend(monthly: pd.DataFrame, previous: pd.DataFrame) -> dict:
    source = pd.DataFrame({"Tháng": monthly["Tháng"].tolist(), "Kỳ hiện tại": monthly["Sản lượng"].tolist()})
    series = [{
        "name": "Kỳ hiện tại", "type": "line", "showSymbol": False,
        "color": BLUE, "smooth": 0.2,
        "lineStyle": {"width": 2.5},
        "encode": {"x": "Tháng", "y": "Kỳ hiện tại"},
    }]
    if not previous.empty:
        prior = previous.rename(columns={"Sản lượng": "Kỳ trước"})
        source["Kỳ trước"] = prior["Kỳ trước"].tolist()
        series.append({
            "name": "Kỳ trước", "type": "line", "showSymbol": False,
            "color": "#7B8494", "smooth": 0.2,
            "lineStyle": {"type": "dashed", "width": 2},
            "encode": {"x": "Tháng", "y": "Kỳ trước"},
        })
    return {
        "dataset": {"source": source}, "series": series,
        "grid": {"left": 8, "right": 14, "top": 34, "bottom": 5},
        "legend": {"top": 0, "left": 0},
        "tooltip": {"trigger": "axis"},
        "xAxis": {"type": "category", "boundaryGap": False},
        "yAxis": {"type": "value", "name": "SP", "axisLabel": {"formatter": "compact"}},
    }


def _top_products(orders: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    source = (
        orders.groupby("Product", as_index=False)["Units"].sum()
        .nlargest(5, "Units").sort_values("Units", ascending=True)
        .rename(columns={"Product": "Sản phẩm", "Units": "Sản lượng"})
    )
    option = {
        "dataset": {"source": source},
        "grid": {"left": 8, "right": 42, "top": 8, "bottom": 4, "containLabel": True},
        "tooltip": {"trigger": "axis"},
        "xAxis": {"type": "value", "axisLabel": {"formatter": "compact"}},
        "yAxis": {"type": "category", "axisLabel": {"width": 140, "overflow": "truncate"}},
        "series": [{
            "type": "bar", "name": "Sản lượng", "barMaxWidth": 24,
            "itemStyle": {"color": BLUE, "borderRadius": [0, 5, 5, 0]},
            "label": {"show": True, "position": "right", "formatter": "{@Sản lượng}"},
            "encode": {"x": "Sản lượng", "y": "Sản phẩm"},
        }],
    }
    return source, option


def _factory_table(orders: pd.DataFrame) -> pd.DataFrame:
    total_units = orders["Units"].sum()
    table = orders.groupby("Factory").agg(
        Orders=("Order ID", "nunique"), Units=("Units", "sum"),
        Cost=("Cost", "sum"), Profit=("Gross Profit", "sum"),
    ).reset_index().sort_values("Units", ascending=False)
    table["Share"] = 100 * table["Units"] / total_units if total_units else float("nan")
    table["Cost / SP"] = table["Cost"] / table["Units"].replace(0, float("nan"))
    table["LN gộp / SP"] = table["Profit"] / table["Units"].replace(0, float("nan"))
    table["Nhà máy"] = table["Factory"].map(lambda name: f":material/factory:  {name}")
    table["Số đơn"] = table["Orders"].map(quantity)
    table["Sản lượng"] = table["Units"].map(quantity)
    table["Tỷ trọng sản lượng"] = table["Share"].map(lambda value: f"{value:.1f}%" if pd.notna(value) else "—")
    table["Chi phí / SP"] = table["Cost / SP"].map(money)
    table["LN gộp / SP"] = table["LN gộp / SP"].map(money)
    return table[["Nhà máy", "Số đơn", "Sản lượng", "Tỷ trọng sản lượng", "Chi phí / SP", "LN gộp / SP"]]


def _shipping_charts(orders: pd.DataFrame) -> tuple[pd.DataFrame, dict, pd.DataFrame, dict]:
    days = orders.dropna(subset=["Shipping Days"])
    colors = {"Same Day": BLUE, "First Class": "#F59E0B", "Second Class": "#10B981", "Standard Class": "#748094"}
    by_mode = days.groupby("Ship Mode", as_index=False)["Shipping Days"].mean().round(2)
    by_mode = by_mode.rename(columns={"Ship Mode": "Phương thức", "Shipping Days": "Ngày giao TB"})
    mode_option = {
        "dataset": {"source": by_mode}, "grid": charts.SHIPPING_GRID,
        "media": charts.shipping_bar_media("{@Ngày giao TB}"),
        "tooltip": {"trigger": "axis", "valueFormatter": "%.1f ngày"},
        "xAxis": {"type": "category", "axisLabel": {"interval": 0}},
        "yAxis": charts.SHIPPING_DAYS_AXIS,
        "series": [{"type": "bar", "barMaxWidth": 42, "encode": {"x": "Phương thức", "y": "Ngày giao TB"},
                    "itemStyle": {"borderRadius": [5, 5, 0, 0], "color": {"function": "(p) => ['#2563EB','#F59E0B','#10B981','#748094'][p.dataIndex]"}},
                    "label": {"show": True, "position": "top", "formatter": "{@Ngày giao TB} ngày"}}],
    }
    heat = days.groupby(["Ship Mode", "Region"], as_index=False)["Shipping Days"].mean().round(1)
    heat = heat.rename(columns={"Ship Mode": "Phương thức", "Shipping Days": "Ngày giao TB"})
    regions = list(heat["Region"].drop_duplicates())
    modes = list(heat["Phương thức"].drop_duplicates())
    heat_source = heat.assign(
        RegionIndex=heat["Region"].map({value: i for i, value in enumerate(regions)}),
        ModeIndex=heat["Phương thức"].map({value: i for i, value in enumerate(modes)}),
    )
    heat_option = {
        "dataset": {"source": heat_source},
        "grid": {"left": 8, "right": 8, "top": 12, "bottom": 34, "containLabel": True},
        "xAxis": {"type": "category", "data": regions},
        "yAxis": {"type": "category", "data": modes, "inverse": True},
        "visualMap": {"min": float(heat["Ngày giao TB"].min()), "max": float(heat["Ngày giao TB"].max()),
                      "show": False, "inRange": {"color": ["#EFF6FF", "#93C5FD", "#3B82F6", "#1E40AF"]}},
        "tooltip": {"trigger": "item", "formatter": "{b} · {@Ngày giao TB} ngày"},
        "series": [{"type": "heatmap", "encode": {"x": "RegionIndex", "y": "ModeIndex", "value": "Ngày giao TB"},
                    "label": {"show": True, "formatter": "{@Ngày giao TB}"},
                    "itemStyle": {"borderColor": "#FFFFFF", "borderWidth": 2, "borderRadius": 4}}],
    }
    return by_mode, mode_option, heat, heat_option


filters = render_header(
    title="Phân tích vận hành",
    description="Theo dõi đơn hàng, sản lượng bán, hiệu quả nhà máy và vận chuyển.",
    breadcrumb=("Phân tích", "Phân tích vận hành"),
    compact=True,
    key_prefix="operations",
)
period_info = st.container(horizontal=True, vertical_alignment="center")
orders, prior = periods(filters)
if orders.empty:
    st.info("Không có đơn hàng phù hợp với bộ lọc hiện tại. Hãy thay đổi bộ lọc hoặc kiểm tra nguồn dữ liệu.")
    st.stop()

monthly = _monthly_units(orders)
previous = _monthly_units(prior) if not prior.empty else pd.DataFrame(columns=["Month", "Sản lượng", "Tháng"])
with period_info:
    st.badge(get_data_source(), color="green", icon=":material/database:")
    st.caption(f"{orders['Month'].min():%m/%Y} – {orders['Month'].max():%m/%Y} · USD")

total_orders = orders["Order ID"].nunique()
units = orders["Units"].sum()
products_per_order = units / total_orders if total_orders else float("nan")
cost_per_unit = orders["Cost"].sum() / units if units else float("nan")
prev_orders = prior["Order ID"].nunique()
prev_units = prior["Units"].sum()
prev_products_per_order = prev_units / prev_orders if prev_orders else float("nan")
prev_cost_per_unit = prior["Cost"].sum() / prev_units if prev_units else float("nan")

with st.grid(4, min_column_width=185, gap="xsmall"):
    for label, icon, hint, value, before, trend, chart_type in (
        ("Đơn hàng", "receipt_long", "Số đơn hàng duy nhất trong kỳ.", total_orders, prev_orders,
         orders.groupby("Month")["Order ID"].nunique().tolist(), "line"),
        ("Sản lượng bán (SP)", "inventory_2", "Tổng số sản phẩm bán ra trong kỳ.", units, prev_units,
         orders.groupby("Month")["Units"].sum().tolist(), "bar"),
        ("Sản phẩm / đơn", "shopping_bag", "Sản lượng chia số đơn hàng.", products_per_order, prev_products_per_order,
         (orders.groupby("Month")["Units"].sum() / orders.groupby("Month")["Order ID"].nunique().replace(0, float("nan"))).tolist(), "line"),
        ("Chi phí / SP (USD)", "payments", "Tổng chi phí sản phẩm chia sản lượng.", cost_per_unit, prev_cost_per_unit,
         (orders.groupby("Month")["Cost"].sum() / orders.groupby("Month")["Units"].sum().replace(0, float("nan"))).tolist(), "line"),
    ):
        metric_card(label, icon, hint, float(value), float(before), trend, chart_type, cost=label.startswith("Chi phí"))

compare = filters["compare_previous"] and not prior.empty
left, right = st.columns(2)
with left, chart_card(
    "shipping_time_mode", "Thời gian giao TB theo phương thức", "Số ngày · trung bình Shipping Days",
    "Số ngày trung bình từ Order Date đến Ship Date theo phương thức vận chuyển.",
    orders[["Ship Mode", "Shipping Days"]].dropna(),
):
    st.echarts_chart(charts.shipping_time_by_mode(orders), height=270,
                     alt="Thời gian giao hàng trung bình theo từng phương thức vận chuyển, tính bằng ngày.")

with right, chart_card(
    "distance_vs_days", "Khoảng cách và thời gian giao hàng", "Mỗi điểm là một đơn hàng",
    "Quan hệ giữa khoảng cách vận chuyển và số ngày giao, theo từng phương thức.",
    orders[["Ship Mode", "Shipping Days", "osrm_distance"]].dropna(),
):
    st.echarts_chart(charts.distance_vs_shipping_days(orders), height=270,
                     alt="Mỗi điểm là một đơn hàng, trục ngang là khoảng cách km và trục dọc là số ngày giao.")

dist_left, dist_right = st.columns(2)
with dist_left, chart_card(
    "shipping_days_distribution", "Phân phối thời gian giao hàng", "Số đơn theo Shipping Days",
    "Phân phối số ngày giao theo từng phương thức vận chuyển.",
    orders[["Ship Mode", "Shipping Days"]].dropna(),
):
    st.echarts_chart(charts.shipping_days_distribution(orders), height=270,
                     alt="Số đơn theo số ngày giao hàng, tách theo phương thức vận chuyển.")

with dist_right, chart_card(
    "shipping_days_distance", "Thời gian giao theo nhóm khoảng cách", "Trung bình Shipping Days",
    "Số ngày giao trung bình của từng nhóm khoảng cách vận chuyển.",
    orders[["Shipping Days", "osrm_distance"]].dropna(),
):
    st.echarts_chart(charts.shipping_days_by_distance(orders), height=270,
                     alt="Số ngày giao trung bình theo từng nhóm khoảng cách vận chuyển.")

factory = _factory_table(orders)
with chart_card(
    "factory_efficiency", "Hiệu quả theo nhà máy", "Số đơn, sản lượng và chỉ số trên mỗi sản phẩm",
    "Tỷ trọng dựa trên tổng Units trong kỳ; chi phí và lợi nhuận gộp trên mỗi sản phẩm.",
    factory,
):
    st.dataframe(
        factory, hide_index=True, height=min(360, 74 + 35 * len(factory)),
        column_config={
            "Nhà máy": st.column_config.TextColumn("NHÀ MÁY", width="large"),
            "Số đơn": st.column_config.TextColumn("SỐ ĐƠN", width="small"),
            "Sản lượng": st.column_config.TextColumn("SẢN LƯỢNG", width="small"),
            "Tỷ trọng sản lượng": st.column_config.TextColumn("TỶ TRỌNG SẢN LƯỢNG", width="medium"),
            "Chi phí / SP": st.column_config.TextColumn("CHI PHÍ / SP", width="medium"),
            "LN gộp / SP": st.column_config.TextColumn("LN GỘP / SP", width="medium"),
        },
        alt="Hiệu quả vận hành theo nhà máy, gồm đơn hàng, sản lượng, tỷ trọng và chi phí, lợi nhuận trên sản phẩm.",
    )

shipping_mode, shipping_option, shipping_heat, heat_option = _shipping_charts(orders)
ship_left, ship_right = st.columns(2)
with ship_left, chart_card(
    "shipping_by_mode", "Thời gian giao TB theo phương thức", "Số ngày · trung bình Shipping Days",
    "Số ngày trung bình từ Order Date đến Ship Date theo phương thức vận chuyển.", shipping_mode,
):
    st.echarts_chart(shipping_option, height=270, alt="Thời gian giao hàng trung bình theo từng phương thức vận chuyển, tính bằng ngày.")

with ship_right, chart_card(
    "shipping_heatmap", "Thời gian giao TB: Phương thức × Khu vực", "Trung bình Shipping Days",
    "Mỗi ô thể hiện số ngày giao trung bình của một phương thức và khu vực.", shipping_heat,
):
    st.echarts_chart(heat_option, height=270, alt="Heatmap số ngày giao trung bình theo phương thức vận chuyển và khu vực.")
