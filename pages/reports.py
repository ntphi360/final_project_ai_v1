"""Report export page."""

from components.header import render_header


render_header(
    title="Xuất báo cáo",
    description="Chuẩn bị và xuất các báo cáo phân tích chuỗi cung ứng.",
    breadcrumb=("Tiện ích", "Xuất báo cáo"),
    show_filters=False,
    show_export=True,
    key_prefix="reports",
)
