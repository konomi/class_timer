import streamlit as st
import streamlit.components.v1 as components
import time
import random
import math
import io
import wave
import base64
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
if "sound_enabled" not in st.session_state:
    st.session_state.sound_enabled = True


def toggle_sound_enabled():
    st.session_state.sound_enabled = not st.session_state.sound_enabled

# Editable short message field at the top of the page.
st.text_input("", max_chars=80, key="top_message")

# Small digital clock (HH:MM) rendered client-side so it updates continuously.
components.html(
        """
        <div id="digital-clock" style="font-family: monospace; font-size: 22px; font-weight: 700; text-align: right; color: #1f2937; margin-top: 2px; margin-bottom: 8px;"></div>
        <script>
            const clockEl = document.getElementById('digital-clock');
            function updateClock() {
                const now = new Date();
                const hh = String(now.getHours()).padStart(2, '0');
                const mm = String(now.getMinutes()).padStart(2, '0');
                clockEl.textContent = `${hh}:${mm}`;
            }
            updateClock();
            setInterval(updateClock, 1000);
        </script>
        """,
        height=38,
)

# Reserve the top of the page for countdown UI.
top_countdown_ph = st.empty()
top_progress_ph = st.empty()
top_image_ph = st.empty()
top_sound_ph = st.empty()


def render_timer(remaining_sec, total_sec):
    mm, ss = remaining_sec // 60, remaining_sec % 60
    top_countdown_ph.metric("", f"{mm:02d}:{ss:02d}")
    remaining_ratio = 0.0 if total_sec <= 0 else max(0.0, min(1.0, remaining_sec / total_sec))
    top_progress_ph.progress(remaining_ratio)


def build_bell_wav_base64():
    # Synthesize a short two-tone bell as 16-bit PCM WAV.
    sample_rate = 44100
    duration_sec = 0.7
    total_samples = int(sample_rate * duration_sec)
    envelope_falloff = 4.5
    peak = 0.45
    pcm_bytes = bytearray()

    for i in range(total_samples):
        t = i / sample_rate
        env = math.exp(-envelope_falloff * t)
        tone = (
            math.sin(2 * math.pi * 880 * t)
            + 0.6 * math.sin(2 * math.pi * 1320 * t)
        )
        sample = max(-1.0, min(1.0, peak * env * tone))
        pcm_int = int(sample * 32767)
        pcm_bytes += pcm_int.to_bytes(2, byteorder="little", signed=True)

    wav_buffer = io.BytesIO()
    with wave.open(wav_buffer, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(bytes(pcm_bytes))

    return base64.b64encode(wav_buffer.getvalue()).decode("ascii")


if "bell_wav_b64" not in st.session_state:
    st.session_state.bell_wav_b64 = build_bell_wav_base64()

minutes = st.slider("", min_value=1, max_value=90, value=10)
duration_sec = minutes * 60

control_col_start, control_col_sound = st.columns(2)

if control_col_start.button("Start"):
    # Start a fresh timer based on the currently selected duration.
    st.session_state.running = True
    st.session_state.total_duration_sec = duration_sec
    st.session_state.end_ts = time.time() + duration_sec
    st.session_state.remaining_sec = duration_sec
    st.session_state.finished_shown = False
    top_image_ph.empty()
    top_sound_ph.empty()

sound_button_label = "Sound: ON" if st.session_state.sound_enabled else "Sound: OFF"
control_col_sound.button(sound_button_label, on_click=toggle_sound_enabled)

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
                image_choices = ["happy.jpg", "thecat.jpg", "unsplash-cat.jpg", "tran-cat.jpg"]
                existing_images = [name for name in image_choices if Path(name).exists()]
                if existing_images:
                    top_image_ph.image(random.choice(existing_images), caption="countdown finished")
                else:
                    top_image_ph.warning("Countdown finished (no image assets found).")
                if st.session_state.sound_enabled:
                    top_sound_ph.markdown(
                        f'<audio autoplay><source src="data:audio/wav;base64,{st.session_state.bell_wav_b64}" type="audio/wav"></audio>',
                        unsafe_allow_html=True,
                    )
                else:
                    top_sound_ph.empty()
                st.session_state.finished_shown = True
            break

        time.sleep(1)
