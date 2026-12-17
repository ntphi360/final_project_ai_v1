"""Entrypoint for the Supply Chain Analytics dashboard."""

from pathlib import Path

import streamlit as st


APP_ROOT = Path(__file__).parent

st.set_page_config(
    page_icon=":material/deployed_code:",
    layout="wide",
    initial_sidebar_state="expanded",
)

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
                "pages/profit.py",
                title="Phân tích lợi nhuận",
                icon=":material/monitoring:",
                help="Đánh giá doanh thu, chi phí và biên lợi nhuận theo sản phẩm.",
            ),
            st.Page(
                "pages/forecast.py",
                title="Dự báo nhu cầu AI",
                icon=":material/auto_awesome:",
                help="Không gian dành cho phân tích và dự báo nhu cầu trong giai đoạn tiếp theo.",
            ),
        ],
        "TIỆN ÍCH": [
            st.Page(
                "pages/data_management.py",
                title="Quản lý dữ liệu",
                icon=":material/database:",
                help="Quản lý nguồn dữ liệu phục vụ báo cáo và phân tích.",
            ),
            st.Page(
                "pages/reports.py",
                title="Xuất báo cáo",
                icon=":material/download:",
                help="Chuẩn bị và xuất các báo cáo chuỗi cung ứng.",
            ),
            st.Page(
                "pages/settings.py",
                title="Cài đặt",
                icon=":material/settings:",
                help="Cấu hình các tùy chọn chung của hệ thống.",
            ),
        ],
    },
    position="sidebar",
    expanded=True,
)

navigation.run()
