"""Application settings page."""

from components.header import render_header


render_header(
    title="Cài đặt",
    description="Cấu hình các tùy chọn chung của hệ thống Supply Chain Analytics.",
    breadcrumb=("Tiện ích", "Cài đặt"),
    show_filters=False,
    show_export=False,
    key_prefix="settings",
)
