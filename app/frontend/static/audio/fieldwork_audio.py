"""Fieldwork audio. Loaded from the dashboard with runpy."""
from pathlib import Path
import json
import streamlit as st

def controls():
    with st.expander("Sound settings"):
        st.checkbox("Mute all sounds", key="fw_mute")
        st.slider("Room ambience", 0, 100, 25, key="fw_room")
        st.slider("Computer sounds", 0, 100, 45, key="fw_fx")
        st.caption("Click inside the page to enable audio after a refresh.")

def render():
    s = st.session_state
    track = {"Public Library":"library", "Rainy Afternoon":"rain",
             "Sunny Day":"wind", "Golden Sunset":"wind", "Midnight":"wind"}.get(s.get("active_environment"))
    config = dict(track=track, on=bool(s.get("power_on")), mute=s.get("fw_mute",False),
                  room=s.get("fw_room",25)/100, fx=s.get("fw_fx",45)/100)
    script = Path(__file__).with_name("player.js").read_text(encoding="utf-8")
    st.html("<script>" + script.replace("__CONFIG__", json.dumps(config)) + "</script>",
            unsafe_allow_javascript=True)
