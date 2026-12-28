
import base64
import time
from pathlib import Path

import requests
import streamlit as st
from app.frontend.environment import (
    render_environment,
    environment_controls
)

# Fieldwork live progress
def _fieldwork_post(url, **kwargs):
    import json
    import time
    import requests
    import streamlit as st

    labels = ["Planning research", "Collecting sources", "Analyzing evidence",
              "Verifying claims", "Detecting conflicts"]
    panel = st.empty()
    started = time.monotonic()

    def draw(count, stats):
        rows = []
        current = list(labels)
        if count == 3:
            current[3] = {"search":"Searching for missing evidence",
                          "analysis":"Analyzing new evidence",
                          "verification":"Verifying new claims"}.get(stats.get("followup"), labels[3])
        for i, label in enumerate(current):
            mark = "OK" if i < count else ">>" if i == count else "  "
            color = "#94eab0" if i < count else "#ffdc81" if i == count else "#a5bed0"
            rows.append(f'<div style="color:{color}">[{mark}] {label}</div>')
        elapsed = int(time.monotonic() - started)
        sources = int(stats["sources"]) if "sources" in stats else "-"
        claims = int(stats["claims"]) if "claims" in stats else "-"
        header = "RESEARCH COMPLETE" if count == 5 else "RESEARCH IN PROGRESS"
        panel.markdown(f"""
<section role="status" style="background:#091e30;border:1px solid #597988;padding:10px;color:#f6e8bd;font:14px/1.4 monospace;white-space:pre-wrap"><b>{header}   {count*20}%</b><div style="background:#254555;margin:6px 0"><div style="height:7px;width:{count*20}%;background:#85dcad"></div></div>{''.join(rows)}<div style="margin-top:6px">Sources {sources} | Claims {claims} | {elapsed//60:02d}:{elapsed%60:02d}</div></section>
""", unsafe_allow_html=True)

    draw(0, {})
    stats = {}
    kwargs.setdefault("timeout", (5, 300))
    try:
        with requests.post(url.rstrip("/") + "/live", stream=True, **kwargs) as response:
            response.raise_for_status()
            for chunk in response.iter_lines(chunk_size=512):
                if not chunk:
                    continue
                event = json.loads(chunk)
                if "error" in event:
                    raise requests.RequestException(event["error"])
                if "result" in event:
                    draw(5, stats)
                    final = requests.Response()
                    final.status_code = 200
                    final.url = response.url
                    final.headers["Content-Type"] = "application/json"
                    final.encoding = "utf-8"
                    final._content = json.dumps(event["result"]).encode("utf-8")
                    return final
                stats.update(event)
                draw(int(stats["completed"]), stats)
        raise requests.RequestException("Research stream ended before the report arrived.")
    except Exception:
        panel.empty()
        raise



API_BASE_URL = "http://127.0.0.1:8000"
FRONTEND_DIR = Path(__file__).resolve().parent


st.set_page_config(
    page_title="FIELDWORK OS",
    page_icon="🖥️",
    layout="wide"
)


# ==========================================
# LOAD VISUAL STYLES
# ==========================================

for stylesheet in [
    "retro.css",
    "realism.css",
    "os_theme.css"
]:

    css = (
        FRONTEND_DIR / stylesheet
    ).read_text(encoding="utf-8")

    st.html(f"<style>{css}</style>")


# ==========================================
# ROOM BACKGROUND
# ==========================================

# =========================================
# ROOM BACKGROUND
# =========================================

render_environment()

import runpy
_fw_audio = runpy.run_path(str(FRONTEND_DIR / "static" / "audio" / "fieldwork_audio.py"))


# =========================================
# PUBLIC LIBRARY THEME
# =========================================

if st.session_state.get("active_environment") == "Public Library":

    library_css = (
        FRONTEND_DIR / "library_theme.css"
    ).read_text(encoding="utf-8")

    st.html(f"<style>{library_css}</style>")


# ==========================================
# APPLICATION STATE
# ==========================================

defaults = {
    "power_on": False,
    "boot_pending": False,
    "backend_status": "not_checked",
    "draft_question": "",
    "research_preview": None,
    "preview_question": ""
}

for key, value in defaults.items():

    if key not in st.session_state:
        st.session_state[key] = value


def toggle_power():

    st.session_state.power_on = (
        not st.session_state.power_on
    )

    st.session_state.boot_pending = (
        st.session_state.power_on
    )


def save_draft():

    st.session_state.draft_question = (
        st.session_state.research_question
    )


# ==========================================
# DESKTOP WORKSTATION
# ==========================================

with st.container(key="desk_setup"):

    with st.container(key="monitor_body"):

        with st.container(key="crt_screen"):

            # ==============================
            # POWERED OFF
            # ==============================

            if not st.session_state.power_on:

                st.html(
                    '<div class="powered-off"></div>'
                )


            # ==============================
            # STARTUP ANIMATION
            # ==============================

            elif st.session_state.boot_pending:

                st.html("""
                <div class="boot-screen">
                    <strong>FIELDWORK BIOS v0.1</strong>
                    <p>Starting local workstation...</p>
                </div>
                """)

                progress = st.progress(0)
                message = st.empty()

                if st.session_state.get(
                    "active_environment"
                ) == "Public Library":

                    stages = [
                        "FIELDWORK PUBLIC LIBRARY",
                        "Electronic Catalog System 1996",
                        "Initializing display adapter...",
                        "Checking system memory...",
                        "Loading catalog database...",
                        "Preparing reference services...",
                        "Initializing research terminal...",
                        "Welcome to Terminal 01."
                    ]

                else:

                    stages = [
                        "Initializing display...",
                        "Loading interface...",
                        "Preparing research environment...",
                        "Starting FIELDWORK OS..."
                    ]

                for index, stage in enumerate(stages, 1):

                    message.code(stage)

                    progress.progress(
                        index / len(stages)
                    )

                    time.sleep(0.4)

                st.session_state.boot_pending = False

                st.rerun()


            # ==============================
            # FIELDWORK OPERATING SYSTEM
            # ==============================

            else:

                is_library = (
                    st.session_state.get("active_environment")
                    == "Public Library"
                )

                terminal_title = (
                    "FIELDWORK PUBLIC LIBRARY"
                    if is_library
                    else "FIELDWORK OS"
                )

                terminal_version = (
                    "TERMINAL 01"
                    if is_library
                    else "v0.2"
                )

                st.html(f"""
                <div class="os-titlebar">
                    <span>{terminal_title}</span>
                    <span class="os-version">
                        {terminal_version}
                    </span>
                </div>
                """)

                research_tab, results_tab, analysis_tab, system_tab = st.tabs([
                    "Research",
                    "Results",
                    "Analysis",
                    "System"
                ])


                # ==========================
                # RESEARCH TAB
                # ==========================

                with research_tab:

                    with st.container(key="os_window"):

                        st.subheader("Research Workspace")

                        question = st.text_area(
                            "Research question",
                            value=st.session_state.draft_question,
                            placeholder="Enter your research question...",
                            height=100,
                            max_chars=1000,
                            key="research_question",
                            on_change=save_draft
                        )

                        if st.button("START RESEARCH"):

                            if len(question.strip()) < 5:

                                st.warning(
                                    "Please enter a research question."
                                )

                            else:

                                st.session_state.draft_question = (
                                    question
                                )

                                with st.spinner(
                                    "Planning and retrieving evidence..."
                                ):

                                    try:

                                        response = _fieldwork_post(
                                            f"{API_BASE_URL}/research/analyze",
                                            json={
                                                "question": question
                                            },
                                            timeout=(5, 300)
                                        )

                                        response.raise_for_status()

                                        data = response.json()

                                        if (
                                            not isinstance(data, dict)
                                            or "plan" not in data
                                            or "research" not in data
                                        ):
                                            raise ValueError(
                                                "Invalid research response."
                                            )

                                        st.session_state.research_preview = (
                                            data
                                        )

                                        st.session_state.preview_question = (
                                            question
                                        )

                                        st.success(
                                            "Research completed. Open Results."
                                        )

                                    except requests.Timeout:

                                        st.error(
                                            "Research request timed out."
                                        )

                                    except requests.RequestException:

                                        st.error(
                                            "Research request failed."
                                        )

                                    except ValueError:

                                        st.error(
                                            "Invalid research response."
                                        )

                        if st.session_state.research_preview is not None:

                            st.caption(
                                "Latest research results are available "
                                "in the Results tab."
                            )

                    from app.frontend.history_view import history_panel
                    history_panel('research_question')


                # ==========================
                # RESULTS TAB
                # ==========================

                with results_tab:

                    preview = st.session_state.get(
                        "research_preview"
                    )

                    if preview is None:

                        st.info("No research results yet.")

                    else:

                        plan = preview["plan"]
                        research = preview["research"]

                        with st.container(
                            height=270,
                            border=True
                        ):

                            st.caption("Results for:")

                            st.text(
                                st.session_state.preview_question
                            )

                            left, right = st.columns(2)

                            left.metric(
                                "Research Tasks",
                                len(plan["tasks"])
                            )

                            right.metric(
                                "Web Sources",
                                len(research["sources"])
                            )

                            st.divider()

                            st.subheader("Research Plan")

                            st.text(plan["objective"])

                            for index, task in enumerate(
                                plan["tasks"],
                                start=1
                            ):

                                with st.expander(
                                    f"Task {index}"
                                ):

                                    st.text(task["goal"])

                                    st.caption(
                                        task["search_query"]
                                    )

                            st.divider()

                            st.subheader("Collected Sources")

                            for source in research["sources"]:

                                with st.expander(
                                    f'{source["source_id"]} - Source'
                                ):

                                    st.text(source["title"])

                                    st.text(source["content"])

                                    st.link_button(
                                        f'Open {source["source_id"]}',
                                        source["url"]
                                    )

                            for warning in research["warnings"]:

                                st.warning(warning)


                # ==========================
                # SYSTEM DIAGNOSTICS
                # ==========================
                # =================================
                # ANALYSIS WORKSPACE
                # =================================

                with analysis_tab:

                    from app.frontend.report_view import show_report
                    show_report(st.session_state.get("research_preview"))
                    preview = st.session_state.research_preview

                    if not preview or "analysis" not in preview:

                        st.info(
                            "Run a research query to view analysis."
                        )

                    else:

                        analysis = preview["analysis"]

                        verification = preview.get(
                            "verification", {}
                        )

                        conflicts = preview.get(
                            "conflict_detection", {}
                        )

                        metrics = preview.get(
                            "metrics", {}
                        )

                        claims = analysis.get("claims", [])

                        decisions = {
                            item["claim_id"]: item
                            for item in verification.get(
                                "decisions", []
                            )
                        }

                        st.subheader("Research Analysis")

                        supported = sum(
                            1 for item in decisions.values()
                            if item["verdict"] == "supported"
                        )

                        partial = sum(
                            1 for item in decisions.values()
                            if item["verdict"] == "partially_supported"
                        )

                        unsupported = sum(
                            1 for item in decisions.values()
                            if item["verdict"] == "unsupported"
                        )

                        col1, col2, col3 = st.columns(3)

                        col1.metric("Supported", supported)
                        col2.metric("Partial", partial)
                        col3.metric("Unsupported", unsupported)

                        st.divider()

                        # Display individual claims

                        for claim in claims:

                            claim_id = claim["claim_id"]

                            decision = decisions.get(
                                claim_id, {}
                            )

                            verdict = decision.get(
                                "verdict",
                                "unverified"
                            )

                            with st.expander(
                                f"{claim_id} - {claim['theme']}"
                            ):

                                st.write(claim["statement"])

                                if verdict == "supported":

                                    st.success("SUPPORTED")

                                elif verdict == "partially_supported":

                                    st.warning("PARTIALLY SUPPORTED")

                                elif verdict == "unsupported":

                                    st.error("UNSUPPORTED")

                                else:

                                    st.info("UNVERIFIED")

                                st.markdown("**Verification notes**")

                                st.write(
                                    decision.get(
                                        "reasoning",
                                        "No verification available."
                                    )
                                )

                                st.markdown("**Evidence**")

                                for evidence in claim["evidence"]:

                                    st.caption(
                                        evidence["source_id"]
                                    )

                                    st.text(evidence["quote"])

                        # Conflict detection

                        st.divider()

                        st.subheader("Conflict Detection")

                        st.write(
                            f"Comparisons: "
                            f"{conflicts.get('comparisons_performed', 0)}"
                        )

                        conflict_list = conflicts.get(
                            "conflicts", []
                        )

                        if conflict_list:

                            for conflict in conflict_list:

                                st.warning(
                                    f"{conflict['claim_ids']} — "
                                    f"{conflict['explanation']}"
                                )

                        else:

                            st.info(
                                "No conflicts detected in "
                                "completed comparisons."
                            )

                        # Performance measurements

                        st.divider()

                        with st.expander("Execution Performance"):

                            for name, value in metrics.items():

                                label = name.replace(
                                    "_seconds", ""
                                ).replace("_", " ").title()

                                st.write(
                                    f"{label}: {value:.2f}s"
                                )

                        # System warnings

                        warnings = preview.get("warnings", [])

                        if warnings:

                            with st.expander(
                                f"System Warnings ({len(warnings)})"
                            ):

                                for warning in warnings:

                                    st.warning(warning)
                with system_tab:

                    st.subheader("System Diagnostics")

                    environment_controls()

                    _fw_audio["controls"]()
                    

                    st.write("Language model: Qwen3 4B")
                    st.write("Runtime: Local Ollama")
                    st.write("Search provider: Tavily")

                    if st.button("TEST BACKEND"):

                        try:

                            response = requests.get(
                                f"{API_BASE_URL}/health",
                                timeout=10
                            )

                            response.raise_for_status()

                            if response.json().get("status") == "healthy":

                                st.session_state.backend_status = (
                                    "connected"
                                )

                            else:

                                st.session_state.backend_status = (
                                    "unhealthy"
                                )

                        except (
                            requests.RequestException,
                            ValueError
                        ):

                            st.session_state.backend_status = "offline"

                    status = st.session_state.backend_status

                    if status == "connected":

                        st.success("Backend connected.")

                    elif status == "unhealthy":

                        st.warning("Backend unhealthy.")

                    elif status == "offline":

                        st.error("Backend connection failed.")

                    else:

                        st.info("Run the connection test.")


                # ==========================
                # OPERATING SYSTEM STATUS
                # ==========================

                status_text = (
                    "REFERENCE DEPARTMENT | TERMINAL 01"
                    if is_library
                    else "LOCAL RESEARCH ENVIRONMENT"
                )

                st.html(f"""
                <div class="os-statusbar">
                    <span class="os-status-light"></span>
                    <span>{status_text}</span>
                </div>
                """)


        # ==================================
        # PHYSICAL POWER BUTTON
        # ==================================

        with st.container(key="power_controls"):

            left, right = st.columns([6, 1])

            with left:

                light_class = (
                    "monitor-power-light"
                    if st.session_state.power_on
                    else "monitor-power-light off"
                )

                st.html(f"""
                <div class="monitor-controls">
                    <span>POWER</span>
                    <div class="{light_class}"></div>
                </div>
                """)

            with right:

                st.button(
                    "⏻",
                    key="physical_power_button",
                    help="Turn the virtual monitor on or off",
                    on_click=toggle_power
                )


    # ======================================
    # PHYSICAL MONITOR STAND
    # ======================================

    st.html("""
    <div class="retro-stand">
        <div class="stand-neck"></div>
        <div class="stand-base"></div>
    </div>
    """)


    # ======================================
    # INTERACTIVE KEYBOARD AND MOUSE
    # ======================================

    st.html(
        FRONTEND_DIR / "peripherals.html",
        unsafe_allow_javascript=True
    )

_fw_audio["render"]()
