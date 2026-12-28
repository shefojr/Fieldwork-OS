import base64
import json
from datetime import datetime
from pathlib import Path

import streamlit as st


ASSETS_DIR = Path(__file__).resolve().parent / "assets"

SETTINGS_FILE = (
    Path.home() / ".fieldwork_os" / "preferences.json"
)

ENVIRONMENTS = {
    "Public Library": "room_library",
    "Sunny Day": "room_background",
    "Golden Sunset": "room_sunset",
    "Midnight": "room_midnight",
    "Rainy Afternoon": "room_rain"
}

OPTIONS = ["Automatic", *ENVIRONMENTS.keys()]


def load_preferences():

    try:
        data = json.loads(
            SETTINGS_FILE.read_text(encoding="utf-8")
        )

        mode = data.get("environment", "Sunny Day")

        if mode in OPTIONS:
            return mode

    except (OSError, ValueError, AttributeError):
        pass

    return "Sunny Day"


def save_preferences():

    try:
        SETTINGS_FILE.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        SETTINGS_FILE.write_text(
            json.dumps({
                "environment": st.session_state.environment_mode
            }, indent=4),
            encoding="utf-8"
        )

        st.session_state.environment_save_error = False

    except OSError:
        st.session_state.environment_save_error = True


def initialize_environment():

    if "environment_mode" not in st.session_state:

        st.session_state.environment_mode = (
            load_preferences()
        )


def get_environment():

    mode = st.session_state.environment_mode

    if mode != "Automatic":
        return mode

    hour = datetime.now().hour

    if 6 <= hour < 17:
        return "Sunny Day"

    if 17 <= hour < 19:
        return "Golden Sunset"

    return "Midnight"


def find_background(environment):

    filename = ENVIRONMENTS[environment]

    for extension in [".png", ".webp", ".jpg", ".jpeg"]:

        path = ASSETS_DIR / f"{filename}{extension}"

        if path.is_file():
            return path

    return None


@st.fragment(run_every=30)
def check_environment_time():

    if get_environment() != st.session_state.active_environment:
        st.rerun()


def render_environment():

    initialize_environment()

    active_environment = get_environment()

    st.session_state.active_environment = (
        active_environment
    )

    background_path = find_background(
        active_environment
    )

    if background_path is None:

        st.warning(
            f"Missing background: {active_environment}"
        )

        background_path = find_background("Sunny Day")

    if background_path is not None:

        mime_types = {
            ".png": "image/png",
            ".webp": "image/webp",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg"
        }

        mime_type = mime_types[
            background_path.suffix.lower()
        ]

        background_data = base64.b64encode(
            background_path.read_bytes()
        ).decode("ascii")

        st.html(f"""
        <style>
            .stApp,
            [data-testid="stAppViewContainer"] {{

                background-image:
                    url("data:{mime_type};base64,{background_data}")
                    !important;

                background-size: cover !important;
                background-position: center !important;
                background-repeat: no-repeat !important;
                background-attachment: fixed !important;
            }}
        </style>
        """)

    if st.session_state.environment_mode == "Automatic":
        check_environment_time()


def change_environment():

    st.session_state.environment_mode = (
        st.session_state.environment_selector
    )

    save_preferences()


def environment_controls():

    initialize_environment()

    with st.expander("Environment Settings"):

        if "environment_selector" not in st.session_state:

            st.session_state.environment_selector = (
                st.session_state.environment_mode
            )

        st.radio(
            "Room environment",
            options=OPTIONS,
            key="environment_selector",
            on_change=change_environment,
            horizontal=False
        )

        st.caption(
            f"Active environment: {get_environment()}"
        )

        if st.session_state.get("environment_save_error"):
            st.warning("Unable to save preferences.")

        if st.session_state.environment_mode == "Automatic":

            st.info(
                "Environment changes automatically "
                "using your computer's local time."
            )
def render_environment_effects():

    scene_names = {
        "Public Library": "library",
        "Sunny Day": "sunny",
        "Golden Sunset": "sunset",
        "Midnight": "midnight",
        "Rainy Afternoon": "rain"
    }

    scene = scene_names[get_environment()]

    css_path = (
        Path(__file__).resolve().parent
        / "environment_fx.css"
    )

    css = css_path.read_text(encoding="utf-8")

    video_path = (
        Path(__file__).resolve().parent
        / "static"
        / "wheat_sunny.mp4"
    )

    video_html = ""

    if scene == "sunny" and video_path.is_file():

        video_html = """
        <video
            class="fieldwork-window-video"
            autoplay
            muted
            loop
            playsinline
            preload="auto"
            aria-hidden="true"
        >
            <source
                src="/app/static/wheat_sunny.mp4"
                type="video/mp4"
            >
        </video>
        """

    st.html(f"""
    <style>{css}</style>

    <div class="fieldwork-scene scene-{scene}">

        {video_html}

        <div class="window-pane pane-left"></div>

        <div class="window-pane pane-right"></div>

        <div class="window-pane pane-bottom"></div>

    </div>
    """)