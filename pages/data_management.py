"""Data management page."""

from components.header import render_header


render_header(
    title="Quản lý dữ liệu",
    description="Quản lý nguồn dữ liệu phục vụ phân tích chuỗi cung ứng.",
    breadcrumb=("Tiện ích", "Quản lý dữ liệu"),
    show_filters=False,
    show_export=False,
    key_prefix="data_management",
)
