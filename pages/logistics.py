"""Logistics analysis page."""

from components.header import render_header


render_header(
    title="Phân tích Logistics",
    description="Theo dõi vận chuyển, phân phối và hiệu quả giao nhận trong chuỗi cung ứng.",
    breadcrumb=("Phân tích", "Logistics"),
    show_filters=True,
    show_export=True,
    key_prefix="logistics",
)
