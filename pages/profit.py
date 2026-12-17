"""Profit analysis page."""

from components.header import render_header


render_header(
    title="Phân tích lợi nhuận",
    description="Đánh giá doanh thu, chi phí và biên lợi nhuận theo sản phẩm và khu vực.",
    breadcrumb=("Phân tích", "Lợi nhuận"),
    show_filters=True,
    show_export=True,
    key_prefix="profit",
)
