
import streamlit as st


def render_header(title: str, description: str):
    st.title(title)

    st.markdown(
        f'<p class="subtitle">{description}</p>',
        unsafe_allow_html=True
    )

    st.divider()
