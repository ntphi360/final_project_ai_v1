from contextlib import contextmanager

import pandas as pd
import streamlit as st


@st.dialog("Số liệu từ dữ liệu thật", width="large")
def _show_data(title: str, data: pd.DataFrame) -> None:
    st.subheader(title, anchor=False)
    st.dataframe(data, hide_index=True, alt=f"Số liệu thực tế cho {title}")


@contextmanager
def chart_card(key: str, title: str, caption: str, help_text: str, data: pd.DataFrame):
    with st.container(border=True, height="stretch", gap="xsmall"):
        with st.container(horizontal=True, vertical_alignment="center", gap="xsmall"):
            with st.container(gap=None):
                st.markdown(f"**{title}**", help=help_text)
                st.caption(caption)
            if st.menu_button(
                ":material/more_vert:", [":material/table_view: Xem số liệu"],
                key=f"overview_{key}_menu", type="tertiary", help=f"Tùy chọn · {title}",
            ):
                _show_data(title, data)
        yield
