import streamlit as st
import time
import random
from pathlib import Path

st.set_page_config(
    page_title="Classroom Timer"
)

st.markdown(
    """
<style>
[data-testid="stMetricValue"] {
    font-size: 100px;
}
[data-testid="stProgress"] > div > div > div {
    height: 22px;
}
[data-testid="stTextInput"] div[data-baseweb="input"] {
    min-height: 84px;
}
[data-testid="stTextInput"] input {
    font-size: 32pt;
    line-height: 1.2;
    height: 84px;
    padding-top: 12px;
    padding-bottom: 12px;
}
</style>
""",
    unsafe_allow_html=True,
)

if "running" not in st.session_state:
    st.session_state.running = False
if "end_ts" not in st.session_state:
    st.session_state.end_ts = None
if "remaining_sec" not in st.session_state:
    st.session_state.remaining_sec = 0
if "finished_shown" not in st.session_state:
    st.session_state.finished_shown = False
if "total_duration_sec" not in st.session_state:
    st.session_state.total_duration_sec = 0

# Editable short message field at the top of the page.
st.text_input("", max_chars=80, key="top_message")

# Reserve the top of the page for countdown UI.
top_countdown_ph = st.empty()
top_progress_ph = st.empty()
top_image_ph = st.empty()


def render_timer(remaining_sec, total_sec):
    mm, ss = remaining_sec // 60, remaining_sec % 60
    top_countdown_ph.metric("", f"{mm:02d}:{ss:02d}")
    remaining_ratio = 0.0 if total_sec <= 0 else max(0.0, min(1.0, remaining_sec / total_sec))
    top_progress_ph.progress(remaining_ratio)

minutes = st.slider("", min_value=1, max_value=90, value=10)
duration_sec = minutes * 60

if st.button("Start"):
    # Start a fresh timer based on the currently selected duration.
    st.session_state.running = True
    st.session_state.total_duration_sec = duration_sec
    st.session_state.end_ts = time.time() + duration_sec
    st.session_state.remaining_sec = duration_sec
    st.session_state.finished_shown = False

if st.session_state.running:
    remaining = max(0, int(st.session_state.end_ts - time.time()))
else:
    remaining = st.session_state.remaining_sec

total_for_bar = st.session_state.total_duration_sec or duration_sec
render_timer(remaining, total_for_bar)

if st.session_state.running:
    # Update only the timer placeholders during the countdown to minimize page flicker.
    while st.session_state.running:
        remaining = max(0, int(st.session_state.end_ts - time.time()))
        st.session_state.remaining_sec = remaining
        render_timer(remaining, total_for_bar)

        if remaining == 0:
            st.session_state.running = False
            st.session_state.end_ts = None
            if not st.session_state.finished_shown:
                image_choices = ["happy.jpg", "thecat.jpg", "unsplash-cat.jpg"]
                existing_images = [name for name in image_choices if Path(name).exists()]
                if existing_images:
                    top_image_ph.image(random.choice(existing_images), caption="countdown finished")
                else:
                    top_image_ph.warning("Countdown finished (no image assets found).")
                st.session_state.finished_shown = True
            break

        time.sleep(1)
