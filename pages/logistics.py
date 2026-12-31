"""Interactive logistics network, dispatch performance and order drill-down."""

from datetime import date, timedelta
from functools import partial
from math import isfinite
from typing import Literal

import pandas as pd
import streamlit as st

from components.header import HeaderFilters, show_ask_ai
from utils import logistics, logistics_charts
from utils.charts import SHIP_MODES
from utils.data import load_orders
from utils.formatting import percent, quantity


def focus(factory: str | None = None, destination: str | None = None) -> None:
    st.session_state.logistics_focus = (factory, destination)
    # A new widget context clears the last map, table and Sankey selections.
    st.session_state.logistics_revision = st.session_state.get("logistics_revision", 0) + 1


def reset(period: tuple[date, date]) -> None:
    defaults = {
        "dates": period, "modes": [], "factory": None, "region": None, "product": None,
        "limit": 5, "compare": True, "view": "2D", "rank": "Số đơn", "smooth": "7 ngày",
    }
    for key, value in defaults.items():
        st.session_state[f"logistics_{key}"] = value
    focus()


def select_map(key: str) -> None:
    selections = st.session_state[key].selection.objects
    for layer in ("hubs", "routes", "cities"):
        if selections.get(layer):
            item = selections[layer][0]
            focus(item["factory"], item.get("destination"))
            return


def select_row(key: str, data: pd.DataFrame) -> None:
    cells = st.session_state[key].selection.cells
    if cells and 0 <= cells[0][0] < len(data):
        row = data.iloc[cells[0][0]]
        focus(row["Factory"], row.get("Destination"))


def kpis(orders: pd.DataFrame, previous: pd.DataFrame, limit: int, compare: bool) -> None:
    values = logistics.indicators(orders)
    before = logistics.indicators(previous)
    span = (orders["Order Date"].max() - orders["Order Date"].min()).days
    spark = orders.groupby(pd.Grouper(key="Order Date", freq="W" if span > 45 else "D")).agg(
        within=("Within", "mean"), volume=("Order ID", "size"),
        above=("Above", "sum"), days=("Shipping Days", "mean"),
    )
    labels: list[tuple[str, str, str, Literal["area", "bar", "line"], Literal["normal", "off", "inverse"]]] = [
        (f"Xuất trong {limit} ngày", "verified", percent(values[0]), "area", "normal"),
        ("Tổng đơn hàng", "package_2", quantity(values[1]), "bar", "off"),
        ("Đơn vượt mốc", "warning_amber", quantity(values[2]), "bar", "inverse"),
        ("Thời gian xuất TB", "schedule", f"{values[3]:.2f} ngày" if isfinite(values[3]) else "—", "line", "inverse"),
    ]
    delta_formats = ("{:+.1f} điểm %", "{:+,.0f}", "{:+,.0f}", "{:+.2f} ngày")
    with st.grid(4, min_column_width=175, gap="xsmall"):
        for i, (label, icon, display, kind, color) in enumerate(labels):
            delta = None
            if compare and not previous.empty and isfinite(values[i]) and isfinite(before[i]):
                change = round(values[i] - before[i], (1, 0, 0, 2)[i])
                delta = delta_formats[i].format(change) if change else 0
            history = spark.iloc[:, i].dropna().tolist()
            st.metric(
                label, display, icon=f":material/{icon}:", border=True, height=190,
                delta=delta, delta_color=color, delta_description="kỳ trước" if delta is not None else None,
                chart_data=history if len(history) > 1 else None, chart_type=kind,
            )


def ranking(frame: pd.DataFrame, key: str, limit: int, *, above: bool = False) -> None:
    count = "above" if above else "volume"
    table = frame[["Factory", count, "within"]].copy()
    name, help_text = "Nhà máy", None
    if "Destination" in frame:
        name = "Tuyến"
        codes = {f: "".join(word[0] for word in f.split()) for f in frame["Factory"].unique()}
        help_text = " · ".join(f"{code} = {factory}" for factory, code in codes.items())
        city = frame["Destination"].str.split(", ").str[0]
        table["Factory"] = frame["Factory"].map(codes) + " → " + city
    st.dataframe(
        table, hide_index=True, row_height=31, height="content", key=key,
        selection_mode="single-cell", on_select=partial(select_row, key, frame),
        column_config={
            "Factory": st.column_config.TextColumn(name, width=128, help=help_text),
            count: st.column_config.NumberColumn("Vượt" if above else "Đơn", width=48, format="%,d"),
            "within": st.column_config.ProgressColumn(
                f"≤ {limit} ngày", min_value=0, max_value=100, format="%.1f%%", width=86,
            ),
        },
        alt=f"{name} theo số đơn và tỷ lệ xuất hàng trong {limit} ngày. Chọn một dòng để lọc.",
    )


def network_panel(orders: pd.DataFrame, limit: int, revision: int) -> None:
    hubs, lanes = logistics.network(orders)
    left, right = st.columns([1.65, 1], gap="small")
    with right:
        with st.container(border=True, gap="xsmall"):
            st.markdown("**:material/warehouse: Nhà máy**")
            st.caption("Chọn một dòng để lọc toàn trang.")
            ranking(hubs, f"logistics_hubs_{revision}", limit)
        with st.container(border=True, gap="xsmall"):
            with st.container(horizontal=True, vertical_alignment="center", gap="xsmall"):
                st.markdown("**:material/alt_route: Tuyến**", width="stretch")
                rank = st.segmented_control(
                    "Xếp hạng tuyến", ["Số đơn", "Vượt mốc"], default="Số đơn",
                    key="logistics_rank", required=True, label_visibility="collapsed",
                )
            if rank == "Vượt mốc":
                lanes = lanes[lanes.above > 0].sort_values(["above", "volume"], ascending=False)
                st.caption(f"Xếp theo số đơn xuất sau {limit} ngày.")
            else:
                st.caption("Tối đa 6 tuyến có nhiều đơn nhất.")
            if lanes.empty:
                st.caption("Không có tuyến phù hợp.")
            else:
                ranking(lanes.head(6), f"logistics_lanes_{revision}_{rank}", limit, above=rank == "Vượt mốc")
    with left.container(border=True, height="stretch", gap="xsmall"):
        with st.container(horizontal=True, vertical_alignment="center"):
            st.markdown("**:material/map: Mạng lưới vận chuyển**", width="stretch")
            view = st.segmented_control(
                "Góc nhìn bản đồ", ["2D", "3D"], default="2D", required=True,
                key="logistics_view", label_visibility="collapsed",
            )
        st.caption(
            "Chọn nhà máy hoặc tuyến để lọc. Nét dày biểu thị nhiều đơn, "
            f"màu cam đánh dấu tuyến có dưới 80% đơn xuất trong {limit} ngày."
        )
        deck = logistics_charts.network_map(hubs, lanes, view == "3D")
        if deck is not None:
            key = f"logistics_map_{revision}_{view}_{rank}"
            st.pydeck_chart(
                deck, height=480, key=key, on_select=partial(select_map, key),
                alt=f"Sơ đồ từ {len(hubs)} nhà máy đến các thành phố. Dùng bảng bên cạnh để chọn tuyến.",
            )
        else:
            st.info("Chưa có tọa độ hợp lệ cho bản đồ.")
        km = orders["osrm_distance"].dropna()
        distance = f"{km.mean():,.0f} km/đơn (có dữ liệu cho {len(km):,}/{len(orders):,} đơn)" if len(km) else "Thiếu dữ liệu khoảng cách"
        st.caption(f"Tối đa 24 tuyến theo xếp hạng · {distance}")


def performance(orders: pd.DataFrame, limit: int) -> None:
    left, right = st.columns([3, 2])
    with left.container(border=True, gap="xsmall"):
        with st.container(horizontal=True, vertical_alignment="center"):
            st.markdown("**:material/show_chart: Tỷ lệ xuất hàng theo dịch vụ**", width="stretch")
            smooth = st.segmented_control(
                "Độ chi tiết", ["7 ngày", "Từng ngày"], default="7 ngày", required=True,
                label_visibility="collapsed", key="logistics_smooth",
            )
        st.caption(f"Tỷ lệ đơn xuất trong {limit} ngày, theo ngày đặt hàng.")
        rates = logistics.rate_by_mode(orders, smooth == "7 ngày")
        if not rates.empty:
            st.echarts_chart(
                logistics_charts.trend(rates), height=265,
                alt=f"Tỷ lệ đơn xuất trong {limit} ngày của từng phương thức vận chuyển theo thời gian.",
            )
    with right.container(border=True, gap="xsmall", height="stretch"):
        st.markdown("**:material/hourglass_bottom: Thời gian từ đặt đến xuất hàng**")
        st.caption(f"Số đơn theo thời gian xử lý · Mốc {limit} ngày")
        st.echarts_chart(
            logistics_charts.distribution(orders, limit), height=265,
            alt=f"Phân phối số ngày xử lý, có {int(orders.Above.sum())} đơn vượt mốc {limit} ngày.",
        )


@st.dialog("Chi tiết đơn hàng", position="right")
def show_order(row: pd.Series) -> None:
    st.subheader(str(row["Mã đơn"]), anchor=False)
    st.caption(f"{row['Nhà máy']} → {row['Điểm đến']}")
    fields = row.drop("Mã đơn").copy()
    for field in ("Ngày đặt", "Ngày xuất"):
        fields[field] = row[field].strftime("%d/%m/%Y") if pd.notna(row[field]) else "—"
    km = row["Khoảng cách (km)"]
    fields["Khoảng cách (km)"] = f"{km:,.0f}" if pd.notna(km) else "—"
    st.table(fields.astype("string").to_frame("Thông tin"), alt="Ngày đặt, xuất hàng, dịch vụ và khoảng cách của đơn.")


def flow_and_orders(orders: pd.DataFrame, revision: int) -> None:
    with st.container(border=True, gap="xsmall"):
        st.markdown("**:material/account_tree: Luồng đơn hàng**")
        st.caption("Nhà máy → Dịch vụ → Thời gian xuất hàng. Chọn một nút hoặc dải để xem các đơn tương ứng.")
        flow = logistics_charts.shipment_flow(orders)
        event = st.echarts_chart(
            flow, key=f"logistics_flow_{revision}", height=300, on_select="rerun",
            alt="Số đơn từ nhà máy qua từng dịch vụ, phân theo thời gian xuất hàng.",
        )
    selection = event.selection.selected
    subset = orders[orders["Above"]]
    title = "Đơn vượt mốc"
    if selection and selection[0]["data_indices"]:
        group = selection[0]
        i = group["data_indices"][0]
        series = flow["series"][0]
        edge = group["data_type"] == "edge"
        items = series["links"] if edge else series["data"]
        if 0 <= i < len(items):
            item = items[i]
            names = [item["source"], item["target"]] if edge else [item["name"]]
            subset = orders
            for name in names:
                subset = subset[subset[["Factory", "Ship Mode", "Status"]].eq(name).any(axis=1)]
            title = " → ".join(names)
    detail = logistics.order_report(subset)
    with st.container(border=True, gap="xsmall"):
        with st.container(horizontal=True, vertical_alignment="center"):
            st.markdown(f"**:material/assignment: {title}** · {len(detail):,} đơn", width="stretch")
            st.download_button(
                "Tải CSV", data=detail.to_csv(index=False).encode("utf-8-sig"),
                file_name="don-hang-logistics.csv", mime="text/csv", icon=":material/download:",
                key="logistics_download", on_click="ignore", disabled=detail.empty,
            )
        if detail.empty:
            st.caption("Không có đơn hàng trong nhóm này.")
            return
        detail.insert(0, "Xem", ":material/visibility: Xem")
        cc = st.column_config
        st.dataframe(
            detail, hide_index=True, height=min(395, len(detail) * 35 + 40), key="logistics_orders",
            column_config={
                "Xem": cc.ButtonColumn("Chi tiết", key="logistics_open", pinned=True, type="tertiary", width=75),
                "Ngày đặt": cc.DateColumn(format="DD/MM/YYYY"),
                "Ngày xuất": cc.DateColumn(format="DD/MM/YYYY"),
                "Khoảng cách (km)": cc.NumberColumn(format="%,.0f km"),
                "Số ngày": cc.NumberColumn(format="%d ngày"),
            },
            alt="Đơn hàng xếp theo số ngày từ đặt đến xuất, lâu nhất trước.",
        )
        click = st.session_state.get("logistics_open")
        if click is not None and 0 <= click.row < len(detail):
            show_order(detail.iloc[click.row].drop("Xem"))


lines = load_orders()
dates = lines["Order Date"].dropna()
if dates.empty:
    st.info("Chưa có ngày đặt hàng để phân tích Logistics.")
    st.stop()
first, last = dates.min().date(), dates.max().date()
default_period = (max(first, last - timedelta(days=89)), last)
with st.container(gap="xsmall"):
    with st.container(horizontal=True, vertical_alignment="center", gap="xsmall"):
        with st.container(gap=None):
            st.title(":material/local_shipping: Phân tích Logistics", anchor=False)
            summary = st.empty()
        st.badge(f"Đến {last:%d/%m/%Y}", icon=":material/schedule:", color="gray")
        st.button("Reset", icon=":material/restart_alt:", type="tertiary",
                  on_click=reset, args=(default_period,), key="logistics_reset")
        ask = st.button("Ask AI", icon=":material/auto_awesome:", key="logistics_ask_ai")
        export = st.container(width="content")
    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        selected = st.date_input(
            "Ngày đặt hàng", default_period, min_value=first, max_value=last,
            format="DD/MM/YYYY", width=252, key="logistics_dates", on_change=focus, label_visibility="collapsed",
        )
        modes = st.pills(
            "Dịch vụ vận chuyển", SHIP_MODES, selection_mode="multi", key="logistics_modes",
            label_visibility="collapsed", on_change=focus,
        )
        with st.popover("Bộ lọc", icon=":material/tune:"):
            factory = st.selectbox("Nhà máy", sorted(lines.Factory.dropna().unique()), index=None,
                                   placeholder="Tất cả nhà máy", key="logistics_factory", on_change=focus)
            region = st.selectbox("Khu vực", sorted(lines.Region.dropna().unique()), index=None,
                                  placeholder="Tất cả khu vực", key="logistics_region", on_change=focus)
            product = st.selectbox("Sản phẩm", sorted(lines.Product.dropna().unique()), index=None,
                                   placeholder="Tất cả sản phẩm", key="logistics_product", on_change=focus)
            limit = st.number_input("Mốc xuất hàng (ngày)", min_value=0, value=5, step=1,
                                    key="logistics_limit", on_change=focus,
                                    help="Tính từ ngày đặt đến ngày xuất hàng. Đây là mốc phân tích do bạn chọn.")
            compare = st.toggle("So sánh kỳ trước", value=True, key="logistics_compare")

if len(selected) != 2:
    st.info("Chọn ngày kết thúc để xem kết quả.")
    st.stop()
start, end = selected
days = (end - start).days + 1
hub, destination = st.session_state.get("logistics_focus", (None, None))
if hub:
    with st.container(horizontal=True, vertical_alignment="center"):
        st.badge(f"{hub} → {destination}" if destination else hub, icon=":material/my_location:")
        st.button("Bỏ chọn", key="logistics_clear", type="tertiary", on_click=focus)

filters = HeaderFilters(
    period=f"{start:%d/%m/%Y} – {end:%d/%m/%Y}", factory=hub or factory or "Tất cả nhà máy",
    region=region or "Tất cả khu vực", product=product or "Tất cả sản phẩm",
    transport=", ".join(modes) or "Tất cả dịch vụ", compare_previous=compare,
)
summary.caption(f"{days} ngày · {filters['factory']} · {filters['region']} · Mốc xuất hàng {limit} ngày")
if ask:
    show_ask_ai("Phân tích Logistics", filters, "logistics")

for field, choice in [("Factory", hub or factory), ("Region", region), ("Product", product)]:
    if choice:
        lines = lines[lines[field] == choice]
if modes:
    lines = lines[lines["Ship Mode"].isin(modes)]
orders = logistics.shipments(lines, limit)
if destination:
    orders = orders[orders["Destination"] == destination]
ordered = orders["Order Date"].dt.date
current = orders[ordered.between(start, end)]
previous = orders[ordered.between(start - timedelta(days=days), start, inclusive="left")]
if current.empty:
    st.info("Không có đơn hàng phù hợp. Hãy đổi bộ lọc hoặc nhấn Reset.")
    st.stop()
export.download_button(
    "", data=lambda: logistics.order_report(current).to_csv(index=False).encode("utf-8-sig"),
    help="Xuất báo cáo Logistics dạng CSV",
    file_name="logistics.csv", mime="text/csv", key="logistics_export", icon=":material/download:", on_click="ignore",
)
revision = st.session_state.get("logistics_revision", 0)
kpis(current, previous, limit, compare and start - timedelta(days=days) >= first)
network_panel(current, limit, revision)
if current["Shipping Days"].notna().any():
    performance(current, limit)
flow_and_orders(current, revision)
