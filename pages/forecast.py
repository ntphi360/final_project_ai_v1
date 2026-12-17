"""Demand forecasting page."""

from components.header import render_header


render_header(
    title="Dự báo nhu cầu AI",
    description="Không gian dành cho dự báo nhu cầu và hỗ trợ lập kế hoạch chuỗi cung ứng.",
    breadcrumb=("Phân tích", "Dự báo nhu cầu AI"),
    show_filters=True,
    show_export=True,
    key_prefix="forecast",
)
