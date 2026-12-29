"""Shows whether the app works inside a Visual Investigator page."""

from datetime import datetime

import streamlit as st

st.title("Embedding test")

if st.context.is_embedded:
    st.success("1. Embedded mode is on.")
else:
    st.info("1. Opened directly. In Visual Investigator, use the address ending in `?embed=true`.")

st.write("**2. Live connection.** Press the button. The number must go up.")
st.session_state.setdefault("clicks", 0)
if st.button("Test the connection", type="primary"):
    st.session_state.clicks += 1
st.metric("Button presses", st.session_state.clicks)
if st.session_state.clicks:
    st.caption(f"Last answer from the server: {datetime.now():%H:%M:%S}")

st.write("**3. Values sent in the address.** For example `&record_id=123`.")
values = st.query_params.to_dict()  # treat as untrusted: anyone can edit an address
if values:
    st.table([{"Name": name, "Value": value} for name, value in values.items()])
else:
    st.caption("None received.")
