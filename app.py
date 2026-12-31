"""Entrypoint for the Supply Chain Analytics dashboard."""

from pathlib import Path

import streamlit as st


APP_ROOT = Path(__file__).parent

st.set_page_config(
    page_icon=":material/deployed_code:",
    layout="wide",
    initial_sidebar_state="expanded",
)

border_color = st.get_option("theme.borderColor") or "#E2E8F0"
st.html(f"<style>.stAppHeader {{ border-bottom: 1px solid {border_color}; }}</style>")

st.logo(
    APP_ROOT / "assets" / "supply_chain_logo.svg",
    size=40,
    icon_image=APP_ROOT / "assets" / "supply_chain_icon.svg",
    icon_size=36,
)

navigation = st.navigation(
    {
        "": [
            st.Page(
                "pages/overview.py",
                title="Tổng quan",
                icon=":material/home:",
                default=True,
                help="Tổng quan hiệu quả vận hành, chi phí và lợi nhuận của chuỗi cung ứng.",
            ),
            st.Page(
                "pages/operations.py",
                title="Phân tích vận hành",
                icon=":material/factory:",
                help="Theo dõi năng lực, sản lượng và hiệu suất vận hành nhà máy.",
            ),
            st.Page(
                "pages/logistics.py",
                title="Phân tích Logistics",
                icon=":material/local_shipping:",
                help="Phân tích hoạt động vận chuyển và phân phối trong chuỗi cung ứng.",
            ),
            st.Page(
                "pages/forecast.py",
                title="Dự báo nhu cầu AI",
                icon=":material/auto_awesome:",
                help="Không gian dành cho phân tích và dự báo nhu cầu trong giai đoạn tiếp theo.",
            ),
        ],
    },
    position="sidebar",
    expanded=True,
)

navigation.run()
