"""Supply-chain overview page."""

from components.header import render_header


render_header(
    title="Tổng quan chuỗi cung ứng",
    description="Phân tích doanh thu, chi phí và lợi nhuận, đánh giá hiệu quả chuỗi cung ứng.",
    breadcrumb=("Phân tích", "Tổng quan"),
    show_filters=True,
    show_export=True,
    key_prefix="overview",
)
