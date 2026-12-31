"""Preview the demand dashboard with historical comparisons only."""

from math import isfinite

import pandas as pd
import streamlit as st

from components.chart_card import chart_card
from components.header import FACTORIES, PRODUCTS, REGIONS, TRANSPORT_METHODS, render_header
from utils import forecast_preview as preview
from utils.data import load_orders
from utils.formatting import delta, money, percent, quantity


with st.container(gap="xsmall"):
    filters = render_header(
        title=":material/online_prediction: Dự báo nhu cầu AI",
        description="Xem trước bằng số liệu bán hàng theo tháng. Chưa chạy mô hình AI.",
        breadcrumb=("Phân tích", "Dự báo nhu cầu AI"),
        show_export=False, compact=True, key_prefix="forecast",
    )
    for key, default in (
        ("forecast_metric", "Số lượng"), ("forecast_horizon", 3), ("forecast_method", preview.AVERAGE),
    ):
        if key not in st.session_state or st.session_state.get("forecast_reset"):
            st.session_state[key] = default

    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        metric = st.segmented_control(
            "Chỉ tiêu", list(preview.METRICS), required=True,
            label_visibility="collapsed", key="forecast_metric",
        ) or "Số lượng"
        horizon = st.segmented_control(
            "Kỳ dự báo", [1, 3, 6], format_func=lambda n: f"{n} tháng",
            required=True, label_visibility="collapsed", key="forecast_horizon",
        ) or 3
        method = st.selectbox(
            "Phương pháp tham chiếu", preview.METHODS, width=203, label_visibility="collapsed",
            key="forecast_method",
        )
        st.space("stretch")
        export = st.container(width="content")
    scope = st.container(horizontal=True, vertical_alignment="center", gap="small")

orders = load_orders(source="csv")
latest = orders["Order Date"].max()
if pd.isna(latest):
    st.info("Chưa có ngày đặt hàng để hiển thị.")
    st.stop()
end = latest.to_period("M").to_timestamp()
if not latest.is_month_end:
    end -= pd.DateOffset(months=1)
months = pd.date_range(orders["Month"].min(), end, freq="MS")
if months.empty:
    st.info("Chưa có tháng trọn vẹn để đối chiếu.")
    st.stop()
future = pd.date_range(end + pd.DateOffset(months=1), periods=horizon, freq="MS")
period = filters["period"] or "12M"
window = len(months) if period == "Tất cả" else int(period.removesuffix("M"))
field = preview.METRICS[metric]
sales = field == "Sales"
selected = []
for column, key, default in (
    ("Factory", "factory", FACTORIES[0]), ("Region", "region", REGIONS[0]),
    ("Product", "product", PRODUCTS[0]), ("Transport", "transport", TRANSPORT_METHODS[0]),
):
    if filters[key] != default:
        selected.append(filters[key])
        orders = orders.loc[orders[column] == filters[key]]
orders = orders.loc[orders["Month"] <= end]
range_label = f"{future[0]:%m/%Y}" if horizon == 1 else f"{future[0]:%m/%Y} – {future[-1]:%m/%Y}"
with scope:
    st.badge(f"Lịch sử {months[-window:][0]:%m/%Y} – {end:%m/%Y}", color="blue", icon=":material/history:")
    st.badge(f"Tham chiếu {range_label}", color="violet", icon=":material/calendar_month:")
    st.caption("CSV · " + (" · ".join(selected) if selected else "Tất cả sản phẩm và khu vực"))
if orders.empty:
    st.info("Không có đơn hàng phù hợp trong các tháng đã kết thúc. Hãy đổi bộ lọc hoặc nhấn Reset.")
    st.stop()

monthly = preview.monthly_data(orders, months)
history = monthly.tail(window)
prior = monthly.iloc[-2 * window:-window][field] if filters["compare_previous"] else pd.Series(dtype=float)
if filters["compare_previous"] and len(prior) < len(history):
    st.caption("Chưa đủ lịch sử để so sánh toàn bộ kỳ trước.")
reference = preview.reference(monthly, future, method)
if reference.isna().any().any():
    st.info("Chưa đủ tháng cho phương pháp này. Hãy chọn một mốc tham chiếu khác.")
    st.stop()
totals = reference.sum()
if not totals[field]:
    st.info("Không có doanh số trong các tháng dùng làm tham chiếu. Hãy đổi phương pháp hoặc bộ lọc.")
recent = monthly.tail(horizon).sum()
year = preview.reference(monthly, future, preview.YEAR)[field].sum(min_count=horizon)
growth = (totals[field] / year - 1) * 100 if year > 0 else float("nan")
errors = preview.historical_errors(monthly[field])
scores = errors.mean().sort_values()
valid = int(errors[method].count())
report = reference.rename(columns={"Units": "Số lượng", "Sales": "Doanh thu (USD)"}).round(2)
report.insert(0, "Tháng", future.strftime("%m/%Y"))
report["Phương pháp"] = method
report = report.reset_index(drop=True)
export.download_button(
    "Xuất CSV", data=report.to_csv(index=False).encode("utf-8-sig"), mime="text/csv",
    file_name="tham-chieu-nhu-cau.csv", icon=":material/download:", key="forecast_export", on_click="ignore",
)

with st.grid(4, min_column_width=175, gap="xsmall"):
    for name, label, icon in (
        ("Sales", "Doanh thu", "payments"), ("Units", "Số lượng bán", "inventory_2"),
    ):
        value = money(totals[name], compact=True) if name == "Sales" else quantity(totals[name])
        change = delta(totals[name], recent[name], False) if len(monthly) >= horizon else None
        st.metric(
            label, value, icon=f":material/{icon}:", border=True, height=190,
            delta="0%" if change == 0 else change, delta_arrow="off" if change == 0 else "auto",
            delta_description=f"so với {horizon} tháng qua" if change is not None else None,
            delta_color="blue" if change == 0 else "normal",
            chart_data=history[name].tolist(), chart_type="area" if name == "Sales" else "bar",
            help="Tổng tham chiếu cho kỳ đã chọn. Biểu đồ nhỏ thể hiện số liệu thực tế theo tháng.",
        )
    annual = history[field].div(monthly[field].shift(12).reindex(history.index).replace(0, float("nan"))).sub(1)
    st.metric(
        "So với cùng kỳ", percent(growth), icon=":material/trending_up:", border=True, height=190,
        delta=metric, delta_color="violet", delta_arrow="off",
        chart_data=annual.dropna().mul(100).tolist() or None, chart_type="line",
        help=f"{metric} tham chiếu so với cùng kỳ năm trước. Đường nhỏ là thay đổi theo năm trong lịch sử.",
    )
    st.metric(
        "Sai số MAPE", percent(scores[method]), icon=":material/target:", border=True, height=190,
        delta=f"{valid}/{len(errors)} tháng", delta_color="orange", delta_arrow="off",
        delta_description="đối chiếu",
        chart_data=errors[method].dropna().tolist() or None, chart_type="bar",
        help=f"Sai số phần trăm tuyệt đối trung bình của {method.lower()} khi ước lượng từng tháng đã qua.",
    )

left, right = st.columns([3, 2])
with left.container(border=True, gap="xsmall", height="stretch"):
    st.markdown("**:material/show_chart: Thực tế và tham chiếu**")
    st.caption(f"{metric} theo tháng · Vùng tím là kỳ tham chiếu" + (" · USD" if sales else ""))
    st.echarts_chart(
        preview.timeline(history[field], reference[field], prior, sales), height=270,
        alt=f"{metric} thực tế và tham chiếu cho {range_label} theo {method.lower()}.",
    )
with right.container(border=True, gap="small", height="stretch"):
    with st.container(gap=None):
        st.markdown("**:material/compare_arrows: So sánh phương pháp**")
        st.caption(f"MAPE theo {metric.lower()} · Thấp hơn là tốt hơn")
    largest = max(100.0, scores.max())
    for label, score in scores.items():
        with st.container(gap="xsmall"):
            with st.container(horizontal=True, vertical_alignment="center", gap="xsmall"):
                st.markdown(f"**{label}**" if label == method else str(label), width="stretch")
                if label == method:
                    st.badge("Đang chọn", color="violet")
                st.markdown(f"**{percent(score)}**")
            if isfinite(score):
                st.progress(float(score / largest))
    st.caption("Đối chiếu từng tháng trong 6 tháng gần nhất. Bỏ qua tháng không có doanh số.")

products = preview.monthly_data(orders, months, "Product", field)
regions = preview.monthly_data(orders, months, "Region", field)
mix = preview.reference(regions, future, method).sum().sort_values(ascending=False)
amounts = preview.reference(products, future, method).sum().sort_values(ascending=False)
table = amounts.rename(metric).rename_axis("Sản phẩm").reset_index()
table["Xu hướng"] = [products[p].tail(window).tolist() for p in amounts.index]
table["Tỷ trọng"] = table[metric] / totals[field] * 100 if totals[field] else 0.0
left, right = st.columns([1.8, 1])
with left.container(border=True, gap="xsmall", height="stretch"):
    st.markdown("**:material/package_2: Nhu cầu theo sản phẩm**")
    st.caption(f"{metric} tham chiếu · {range_label} · Xu hướng {len(history)} tháng thực tế")
    cc = st.column_config
    st.dataframe(
        table, hide_index=True, height=min(276, len(table) * 34 + 40), row_height=34,
        column_config={
            "Sản phẩm": cc.TextColumn(width=214),
            metric: cc.NumberColumn(format="$%,.2f" if sales else "%,.0f", width=82),
            "Xu hướng": cc.AreaChartColumn(color="#2563EB", width=78),
            "Tỷ trọng": cc.ProgressColumn(min_value=0, max_value=100, format="%.1f%%", width=90),
        },
        alt=f"{metric} và tỷ trọng tham chiếu theo sản phẩm, xếp từ cao xuống thấp.",
    )
with right, chart_card(
    "forecast_region", "Cơ cấu theo khu vực", f"{metric} tham chiếu · {range_label}",
    "Tỷ trọng của từng khu vực trong tổng kỳ tham chiếu.",
    mix.rename(metric).rename_axis("Khu vực").reset_index(),
):
    if totals[field] > 0:
        st.echarts_chart(preview.regional_mix(mix[mix > 0], sales), height=270, alt=f"Tỷ trọng {metric.lower()} theo khu vực.")
    else:
        st.caption("Không có giá trị tham chiếu để tính tỷ trọng.")

left, right = st.columns([3, 2])
with left.container(border=True, gap="xsmall", height="stretch"):
    st.markdown("**:material/calendar_month: Chi tiết theo tháng**")
    st.caption(f"{method} · {range_label}")
    st.dataframe(
        report.drop(columns="Phương pháp"), hide_index=True, height="content",
        column_config={"Doanh thu (USD)": cc.NumberColumn(format="$%,.2f")},
        alt=f"Doanh thu và số lượng tham chiếu theo tháng từ {method.lower()}.",
    )
with right.container(border=True, gap="small", height="stretch"):
    with st.container(horizontal=True, vertical_alignment="center"):
        st.markdown("**:material/insights: Đọc nhanh**", width="stretch")
        st.badge("Từ dữ liệu", icon=":material/database:", color="blue")
    if totals[field] > 0:
        st.markdown(f"**{amounts.index[0]}** chiếm **{percent(100 * amounts.iloc[0] / totals[field])}** "
                    f"{metric.lower()} tham chiếu.")
        st.markdown(f"Khu vực **{mix.index[0]}** chiếm **{percent(100 * mix.iloc[0] / totals[field])}**.")
    else:
        st.caption("Chưa có số liệu để xác định tỷ trọng.")
    st.caption("Nhận xét tính từ bảng trên. Ask AI chưa kết nối.")
