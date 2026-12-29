"""Entry point. Each page is one file in tools/, listed in PAGES below."""

import streamlit as st

from assistant.look import NAME

st.set_page_config(page_title=NAME, page_icon=":material/hub:", layout="wide")

PAGES = [
    st.Page("tools/chat.py", title="Chat", icon=":material/forum:", default=True),
    st.Page("tools/embed_test.py", title="Embedding test", icon=":material/check_circle:"),
    # Add a page: create tools/my_page.py, then add a line like the one above.
]

# No menu, to keep the page clean. The embedding test is at /embed_test
st.navigation(PAGES, position="hidden").run()
