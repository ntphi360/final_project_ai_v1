"""Reusable page header for Supply Chain Analytics."""

from collections.abc import Sequence
from typing import TypedDict

import streamlit as st


class HeaderFilters(TypedDict):
    """Values selected in the illustrative header toolbar."""

    period: str | None
    factory: str
    region: str
    product: str
    transport: str
    compare_previous: bool


PERIODS = ("3M", "6M", "12M", "24M", "Tất cả")
FACTORIES = (
    "Tất cả nhà máy",
    "Wicked Choccy's",
    "Lot's O' Nuts",
    "Sugar Shack",
    "Secret Factory",
    "The Other Factory",
)
REGIONS = ("Tất cả khu vực", "Pacific", "Atlantic", "Interior", "Gulf")
PRODUCTS = (
    "Tất cả sản phẩm",
    "Wonka Bar - Triple Dazzle Caramel",
    "Wonka Bar -Scrumdiddlyumptious",
    "Wonka Bar - Fudge Mallows",
    "Wonka Bar - Milk Chocolate",
    "Wonka Bar - Nutty Crunch Surprise",
    "SweeTARTS",
    "Lickable Wallpaper",
    "Wonka Gum",
    "Kazookles",
    "Fizzy Lifting Drinks",
    "Nerds",
    "Fun Dip",
    "Laffy Taffy",
    "Everlasting Gobstopper",
    "Hair Toffee",
)
TRANSPORT_METHODS = ("Tất cả vận chuyển", "Standard Class", "First Class", "Second Class", "Same Day")


def _default_filters() -> HeaderFilters:
    return {
        "period": "12M",
        "factory": FACTORIES[0],
        "region": REGIONS[0],
        "product": PRODUCTS[0],
        "transport": TRANSPORT_METHODS[0],
        "compare_previous": False,
    }


def _reset_filters(key_prefix: str) -> None:
    for name, value in _default_filters().items():
        st.session_state[f"{key_prefix}_{name}"] = value


@st.dialog("Ask AI", icon=":material/auto_awesome:", position="right")
def show_ask_ai(title: str, filters: HeaderFilters, key_prefix: str) -> None:
    st.subheader(title, anchor=False)
    st.caption(
        f"{filters['period']} · {filters['factory']} · {filters['region']} · "
        f"{filters['product']} · {filters['transport']}"
        + (" · So sánh kỳ trước" if filters["compare_previous"] else "")
    )
    st.markdown("Bạn có thể soạn câu hỏi tại đây. Chưa kết nối AI nên câu hỏi sẽ không được gửi.")
    st.text_area(
        "Câu hỏi của bạn",
        placeholder="Chi phí vận chuyển thay đổi thế nào trong kỳ này?",
        key=f"{key_prefix}_question",
        persist_state="page",
    )


def _export_payload(title: str, filters: HeaderFilters) -> str:
    """Return the current filter context as a small CSV payload."""
    return "\n".join(
        (
            "trang,ky,nha_may,khu_vuc,san_pham,van_chuyen,so_sanh_ky_truoc",
            (
                f'"{title}","{filters["period"] or ""}",'
                f'"{filters["factory"]}","{filters["region"]}",'
                f'"{filters["product"]}","{filters["transport"]}",'
                f'"{"Có" if filters["compare_previous"] else "Không"}"'
            ),
        )
    )


def render_header(
    *,
    title: str,
    description: str,
    breadcrumb: Sequence[str],
    show_filters: bool = True,
    show_export: bool = True,
    compact: bool = False,
    key_prefix: str,
) -> HeaderFilters:
    """Render the shared three-row page header and return selected filters."""
    breadcrumb_text = "  :material/chevron_right:  ".join(breadcrumb)
    heading = st.container(gap=None if compact else "small")
    heading.markdown(
        f":material/home:  :material/chevron_right:  {breadcrumb_text}"
        if breadcrumb_text
        else ":material/home:"
    )

    ask_ai = False
    with heading.container(horizontal=True, vertical_alignment="center"):
        with st.container(gap=None):
            st.title(title, anchor=False)
            st.caption(description)

        if show_filters:
            with st.container(horizontal=True, width="content", gap="xsmall"):
                st.button(
                    "Reset",
                    icon=":material/restart_alt:",
                    type="tertiary",
                    help="Đặt lại bộ lọc và tắt so sánh kỳ trước",
                    key=f"{key_prefix}_reset",
                    on_click=_reset_filters,
                    args=(key_prefix,),
                )
                ask_ai = st.button(
                    "Ask AI",
                    icon=":material/auto_awesome:",
                    key=f"{key_prefix}_ask_ai",
                )

    filters = _default_filters()

    if show_filters or show_export:
        with st.container(
            horizontal=True,
            vertical_alignment="center",
            gap="small",
            wrap=not compact,
        ):
            if show_filters:
                filters["period"] = st.segmented_control(
                    "Khoảng thời gian",
                    PERIODS,
                    default=filters["period"],
                    required=True,
                    key=f"{key_prefix}_period",
                    label_visibility="collapsed",
                    wrap=False,
                )

                with st.popover(
                    "Bộ lọc",
                    icon=":material/tune:",
                    key=f"{key_prefix}_filters",
                ):
                    filters["factory"] = st.selectbox(
                        "Nhà máy",
                        FACTORIES,
                        key=f"{key_prefix}_factory",
                    )
                    filters["region"] = st.selectbox(
                        "Khu vực",
                        REGIONS,
                        key=f"{key_prefix}_region",
                    )
                    filters["product"] = st.selectbox(
                        "Sản phẩm",
                        PRODUCTS,
                        key=f"{key_prefix}_product",
                    )
                    filters["transport"] = st.selectbox(
                        "Phương thức vận chuyển",
                        TRANSPORT_METHODS,
                        key=f"{key_prefix}_transport",
                    )

                filters["compare_previous"] = st.toggle(
                    "So sánh kỳ trước",
                    key=f"{key_prefix}_compare_previous",
                )

            st.space("stretch")

            if show_export:
                st.download_button(
                    "Xuất báo cáo",
                    data=lambda: _export_payload(title, filters),
                    file_name=f"{key_prefix}_bo-loc.csv",
                    mime="text/csv",
                    icon=":material/download:",
                    key=f"{key_prefix}_export",
                    on_click="ignore",
                )

    if ask_ai:
        show_ask_ai(title, filters, key_prefix)
    return filters
