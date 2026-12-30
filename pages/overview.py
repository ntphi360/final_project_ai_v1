"""Supply-chain overview page."""

from math import isclose

import pandas as pd
import streamlit as st

from components.chart_card import chart_card
from components.header import render_header
from components.metric_card import metric_card
from utils import charts
from utils.data import get_data_source, periods, summarize, top_products
from utils.formatting import money, percent, quantity

FINANCE_HEIGHT = 255
DRILLDOWN_HEIGHT = 360


@st.dialog("Chi tiết sản phẩm", position="right")
def product_details(row: pd.Series, scope: str) -> None:
    st.subheader(row["Product"], anchor=False)
    st.caption(f"{get_data_source()} · {scope} · {row['Group']}")
    st.table({
        "Sản lượng": quantity(row["Units"]),
        "Doanh thu": money(row["Sales"]),
        "Tổng chi phí": money(row["Cost"]),
        "Lợi nhuận gộp": money(row["Gross Profit"]),
        "Biên lợi nhuận gộp": percent(row["Margin"]),
        "Chi phí trên mỗi đơn vị": money(row["Unit cost"]),
    }, border="horizontal", alt=f"Hiệu quả bán hàng của {row['Product']} tại {scope}")


@st.fragment
def drilldown(orders: pd.DataFrame, chart_key: str) -> None:
    profits = orders.groupby("Factory")["Gross Profit"].sum().round(2)
    left, right = st.columns([2, 3])
    with left, chart_card(
        f"factory_{chart_key}", "Cơ cấu lợi nhuận theo nhà máy", "Chọn một nhà máy để lọc bảng bên cạnh",
        "Chọn lại để bỏ lọc. Nếu có lỗ, biểu đồ cột sẽ thể hiện cả giá trị âm.",
        profits.rename("Lợi nhuận gộp (USD)").rename_axis("Nhà máy").reset_index(),
    ):
        event = st.echarts_chart(
            charts.factories(profits), height=DRILLDOWN_HEIGHT, key=chart_key, on_select="rerun",
            alt=f"Lợi nhuận gộp theo nhà máy, cao nhất tại {profits.idxmax()}.",
        )
    factory = next((profits.index[i] for group in event.selection.selected
                    for i in group["data_indices"] if 0 <= i < len(profits)), None)
    scoped = orders if factory is None else orders.loc[orders.Factory == factory]
    scope = factory or (profits.index[0] if len(profits) == 1 else "Tất cả nhà máy")
    top = top_products(scoped)
    with right.container(border=True, height="stretch", gap="xsmall"):
        with st.container(gap=None):
            st.markdown("**Top 10 sản phẩm theo lợi nhuận**", help="Xếp theo tổng lợi nhuận gộp giảm dần.")
            st.caption(f"{scope} · USD · Xu hướng theo tháng")
        cc = st.column_config
        margin = (
            cc.ProgressColumn("Biên LN", format="%.1f%%", min_value=0, max_value=100, width=100)
            if top.Margin.dropna().between(0, 100).all()
            else cc.NumberColumn("Biên LN", format="%.1f%%")
        )
        table = top.drop(columns="Units").copy()
        table.insert(0, "View", ":material/visibility: Xem")
        st.dataframe(
            table, hide_index=True, height=DRILLDOWN_HEIGHT, row_height=31, key="overview_products",
            column_order=["View", "Product", "Group", "Sales", "Cost", "Gross Profit",
                          "Trend", "Margin", "Unit cost"],
            column_config={
                "View": cc.ButtonColumn("Chi tiết", key="overview_view", type="tertiary", pinned=True,
                                        help="Xem chi tiết sản phẩm", width=74),
                "Product": cc.TextColumn("Sản phẩm", pinned=True, width=220),
                "Group": cc.TextColumn("Nhóm", width=87),
                "Sales": cc.NumberColumn("Doanh thu", format="$%,.0f", width=96),
                "Cost": cc.NumberColumn("Tổng chi phí", format="$%,.0f", width=100),
                "Gross Profit": cc.NumberColumn("LN gộp", format="$%,.0f", width=90),
                "Trend": cc.AreaChartColumn("Xu hướng", color="#10B981", width=88),
                "Margin": margin,
                "Unit cost": cc.NumberColumn("CP/đơn vị", format="$%.2f", width=86),
            },
            alt=f"Sản phẩm có lợi nhuận gộp cao nhất tại {scope}, xếp giảm dần.",
        )
        click = st.session_state.get("overview_view")
        if click is not None and 0 <= click.row < len(top):
            product_details(top.iloc[click.row], scope)



# Content
with st.container(gap="xsmall"):
    filters = render_header(
        title="Tổng quan chuỗi cung ứng",
        description="Phân tích doanh thu, chi phí và lợi nhuận, đánh giá hiệu quả chuỗi cung ứng.",
        breadcrumb=("Phân tích", "Tổng quan"),
        compact=True,
        key_prefix="overview",
    )
    period_info = st.container(horizontal=True, vertical_alignment="center")

orders, prior = periods(filters)
if orders.empty:
    st.info("Không có đơn hàng phù hợp với bộ lọc hiện tại. Hãy thay đổi bộ lọc hoặc kiểm tra nguồn dữ liệu.")
    st.stop()

monthly = summarize(orders, "Month")
previous = summarize(prior, "Month")
start, end = monthly.index[0], monthly.index[-1]
with period_info:
    st.badge(get_data_source(), color="green", icon=":material/database:")
    note = " · Không có kỳ trước" if prior.empty else ""
    st.caption(f"{start:%m/%Y} – {end:%m/%Y} · USD{note}")

totals = monthly.sum()
before = previous.sum()
for summary in (totals, before):
    summary["Margin"] = 100 * summary["Gross Profit"] / summary.Sales if summary.Sales else float("nan")
sales, cost, profit = totals.Sales, totals.Cost, totals["Gross Profit"]
if not isclose(sales - cost, profit, abs_tol=0.01, rel_tol=0):
    st.error("Doanh thu trừ chi phí không khớp với lợi nhuận gộp. Hãy kiểm tra nguồn dữ liệu.")
    st.stop()

with st.grid(4, min_column_width=185, gap="xsmall"):
    for field, title, icon, hint, kind in (
        ("Sales", "Tổng doanh thu", "payments", "Tổng giá trị bán hàng trong kỳ.", "area"),
        ("Cost", "Tổng chi phí sản phẩm", "inventory_2", "Tổng chi phí sản phẩm. Cần xét thêm sản lượng khi đánh giá biến động.", "bar"),
        ("Gross Profit", "Tổng lợi nhuận gộp", "monitoring", "Doanh thu trừ chi phí sản phẩm.", "line"),
        ("Margin", "Biên lợi nhuận gộp", "percent", "Lợi nhuận gộp chia doanh thu. Chênh lệch tính bằng điểm phần trăm.", "line"),
    ):
        metric_card(title, icon, hint, totals[field], before[field] if len(previous) else float("nan"),
                    monthly[field].tolist(), kind, margin=field == "Margin", cost=field == "Cost")

compare = filters["compare_previous"] and not prior.empty
trend = charts.trend(monthly, previous if compare else previous.iloc[:0])
left, right = st.columns([3, 2])
with left, chart_card(
    "trend", "Xu hướng doanh thu, chi phí và lợi nhuận",
    "USD theo tháng" + (" · Nét đứt biểu thị kỳ trước" if compare else ""),
    "Ba chỉ số được vẽ độc lập. Chọn chú giải để ẩn hoặc hiện từng đường.",
    trend["dataset"]["source"],
):
    st.echarts_chart(trend, height=FINANCE_HEIGHT, alt="Doanh thu, chi phí sản phẩm và lợi nhuận gộp từng tháng bằng USD.")

with right, chart_card(
    "bridge", "Cơ cấu tài chính", "Từ doanh thu đến lợi nhuận gộp · USD",
    "Khoản trừ chỉ gồm chi phí sản phẩm.",
    pd.DataFrame({"Khoản mục": list(charts.COLORS), "USD": [sales, -cost, profit]}),
):
    st.echarts_chart(charts.waterfall(sales, cost, profit), height=FINANCE_HEIGHT,
                     alt=f"Doanh thu {money(sales)} trừ {money(cost)} chi phí còn {money(profit)} lợi nhuận gộp.")

heat = charts.heatmap(orders)
with chart_card(
    "units", "Phân bố sản lượng bán theo thời gian", "Số đơn vị bán theo tháng và thứ trong tuần",
    "Mỗi ô cộng sản lượng của các đơn hàng theo ngày đặt hàng trong tháng.",
    heat["dataset"]["source"],
):
    st.echarts_chart(heat, height=235, alt="Tổng số đơn vị bán từ thứ Hai đến Chủ nhật theo từng tháng đặt hàng.")

# A new selection context prevents an old slice index from filtering another factory.
if st.session_state.get("overview_reset"):
    st.session_state["overview_revision"] = st.session_state.get("overview_revision", 0) + 1
revision = st.session_state.get("overview_revision", 0)
drilldown(orders, f"overview_mix_{revision}_{filters['factory']}")

# EDA section: exploratory distributions and relationships.
st.subheader("Khám phá dữ liệu EDA", anchor=False)
st.caption("Phân phối thời gian giao hàng, so sánh phương thức vận chuyển, khu vực và quan hệ doanh thu – lợi nhuận.")

eda_left, eda_right = st.columns(2)
with eda_left, chart_card(
    "shipping_days", "Phân phối thời gian giao hàng", "Số đơn theo Shipping Days",
    "Phân phối số ngày từ Order Date đến Ship Date.",
    orders[["Shipping Days", "Order ID"]].dropna(),
):
    st.echarts_chart(
        charts.shipping_days(orders), height=270,
        alt="Phân phối số đơn theo số ngày giao hàng.",
    )

with eda_right, chart_card(
    "shipping_mode", "Shipping Days theo phương thức", "Trung vị và trung bình số ngày giao",
    "So sánh tốc độ giao hàng giữa các Ship Mode.",
    orders[["Ship Mode", "Shipping Days"]].dropna(),
):
    st.echarts_chart(
        charts.shipping_by_mode(orders), height=270,
        alt="So sánh trung vị và trung bình số ngày giao theo phương thức vận chuyển.",
    )

eda_region, eda_scatter = st.columns(2)
with eda_region, chart_card(
    "eda_region", "Doanh thu và lợi nhuận theo khu vực", "So sánh hiệu quả giữa các Region",
    "Doanh thu và lợi nhuận gộp được tổng hợp theo khu vực.",
    orders.groupby("Region")[["Sales", "Gross Profit"]].sum().reset_index(),
):
    st.echarts_chart(
        charts.region_summary(orders), height=270,
        alt="So sánh doanh thu và lợi nhuận gộp theo khu vực.",
    )

with eda_scatter, chart_card(
    "eda_scatter", "Quan hệ doanh thu và lợi nhuận", "Mỗi điểm là một dòng đơn hàng",
    "Dùng để phát hiện quan hệ và các điểm có lợi nhuận bất thường.",
    orders[["Sales", "Gross Profit", "Units"]].dropna().head(3000),
):
    st.echarts_chart(
        charts.sales_profit_scatter(orders), height=270,
        alt="Quan hệ giữa doanh thu và lợi nhuận gộp của các dòng đơn hàng.",
    )
