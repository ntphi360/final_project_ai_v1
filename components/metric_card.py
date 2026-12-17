from typing import Literal

import streamlit as st

from utils.formatting import delta, money, percent


def metric_card(
    label: str, icon: str, help_text: str, current: float, previous: float,
    trend: list[float], chart_type: Literal["area", "bar", "line"],
    *, margin: bool = False, cost: bool = False,
) -> None:
    change = delta(current, previous, margin)
    st.metric(
        label, percent(current) if margin else money(current, compact=True),
        icon=f":material/{icon}:", help=help_text,
        delta=change, delta_color="off" if cost else "normal",
        delta_description="so với kỳ trước" if change is not None else None,
        chart_data=trend, chart_type=chart_type, height=190, border=True,
    )
