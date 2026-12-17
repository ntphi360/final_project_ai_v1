"""Operations analysis page."""

from components.header import render_header


render_header(
    title="Phân tích vận hành",
    description="Theo dõi năng lực, sản lượng và hiệu suất vận hành theo thời gian.",
    breadcrumb=("Phân tích", "Vận hành"),
    show_filters=True,
    show_export=True,
    key_prefix="operations",
)
