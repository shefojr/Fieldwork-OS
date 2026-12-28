import hashlib
import json
import streamlit as st
from app.agents.writer import WriterAgent

from app.frontend.history_view import remember

def show_report(result):
    if not result:
        return
    fingerprint = "writer-v2-" + hashlib.sha256(json.dumps(result, sort_keys=True, default=str).encode()).hexdigest()
    st.html("""
<style>
.st-key-fw_report_panel {
  container-type: inline-size;
}
.stApp .st-key-fw_report_panel details > summary {
  display: flex !important;
  align-items: center !important;
  width: 100% !important;
  box-sizing: border-box !important;
  min-height: 46px !important;
  height: auto !important;
  padding: 8px 12px !important;
  background: linear-gradient(180deg,#ffea9b,#efbd54) !important;
  color: #10292a !important;
  border: 1px solid #fce6a6 !important;
  border-radius: 2px !important;
  box-shadow: inset 2px 2px #fff2c0,inset -2px -2px #996a2c !important;
  cursor: pointer !important;
}
.stApp .st-key-fw_report_panel details > summary * {
  color: #10292a !important;
  text-shadow: none !important;
  opacity: 1 !important;
}
.stApp .st-key-fw_report_panel details > summary p {
  font: bold 16px/1.25 "Courier New",monospace !important;
  letter-spacing: .045em !important;
  margin: 0 !important;
}
.stApp .st-key-fw_report_panel details > summary::after {
  content: "OPEN";
  margin-left: auto;
  background: #143b37;
  color: #ffebaa;
  padding: 4px 9px;
  font: bold 12px/1.2 "Courier New",monospace;
  letter-spacing: .06em;
}
.stApp .st-key-fw_report_panel details[open] > summary::after {
  content: "CLOSE";
}
.stApp .st-key-fw_report_panel details > summary:hover {
  background: #ffedaa !important;
}
.stApp .st-key-fw_report_panel details > summary:focus-visible {
  outline: 3px solid #113b39 !important;
  outline-offset: -5px !important;
}
@container (max-width: 295px) {
  .stApp .st-key-fw_report_panel details > summary::after {
    display: none;
  }
  .stApp .st-key-fw_report_panel details > summary p {
    font-size: 14px !important;
  }
}
</style>
""")
    with st.container(key="fw_report_panel"), st.expander("RESEARCH REPORT"):
        if st.button("GENERATE REPORT", key="fw_create_report"):
            with st.spinner("Preparing cited findings..."):
                try:
                    from app.llm.client import LLMClient
                    client = LLMClient()
                except (ImportError, ValueError, RuntimeError):
                    client = None
                try:
                    report = WriterAgent(client).write(result)
                except (TypeError, KeyError, AttributeError, ValueError) as error:
                    st.error(f"Cannot read research data. Check the pipeline fields. {error}")
                    return
                st.session_state["fw_saved_report"] = (fingerprint,report)
                remember(result,report)
        details = verification_details(result)
        st.download_button("DOWNLOAD VERIFICATION LOG",details.encode("utf-8-sig"),
                           "Fieldwork-Verification.txt","text/plain",key="fw_verification_log")
        saved = st.session_state.get("fw_saved_report")
        if saved and saved[0] == fingerprint:
            left, right = st.columns(2)
            with left:
                st.download_button("DOWNLOAD TXT",saved[1].encode("utf-8-sig"),
                                   "Fieldwork-Report.txt","text/plain",key="fw_report_txt")
            with right:
                try:
                    from app.frontend.report_pdf import make_pdf
                    pdf_key = (fingerprint, hashlib.sha256(saved[1].encode()).hexdigest())
                    cached = st.session_state.get("fw_pdf_export")
                    if not cached or cached[0] != pdf_key:
                        cached = (pdf_key,make_pdf(saved[1],result))
                        st.session_state["fw_pdf_export"] = cached
                except Exception as error:
                    st.warning(f"PDF unavailable ({type(error).__name__}). TXT is still available.")
                else:
                    remember(result,saved[1],cached[1])
                    _fw_download_pdf(cached[1])
            st.text(saved[1])

def verification_details(result):
    from collections import Counter
    if hasattr(result, "model_dump"):
        result = result.model_dump(mode="json")
    analysis = result["analysis"]
    claims = analysis["claims"]
    verification = result["verification"]
    decisions = verification["decisions"]
    ids = Counter(c["claim_id"] for c in claims)
    lines = ["FIELDWORK | VERIFICATION REVIEW", "Diagnostic only. Statements below are candidates, not report findings.",
             result.get("question",""), f"Claims: {len(claims)} | Decisions: {len(decisions)}"]
    counts = Counter()
    for cid, number in ids.items():
        matches = [d for d in decisions if d["claim_id"] == cid]
        if number > 1:
            status = "duplicate claim ID"
        elif len(matches)>1:
            status = "duplicate decisions"
        elif not matches:
            status = "missing decision"
        else:
            status = matches[0]["verdict"]
        counts[status] += number
        lines.extend(["", f"{cid} | {status}"])
        for c in claims:
            if c["claim_id"] == cid:
                lines.append("Candidate: "+c.get("statement",""))
                for e in c.get("evidence",[]):
                    lines.append(f'[{e["source_id"]}] {e["quote"]}')
        for d in matches:
            lines.append(f'{d["verdict"]} | {d["reasoning"]}')
    for d in decisions:
        if d["claim_id"] not in ids:
            lines.append("Unmatched decision: "+d["claim_id"])
    for label,stage in (("Verification",verification),("Analysis",analysis)):
        for warning in stage.get("warnings",[]):
            lines.append(label+" warning: "+warning)
    lines[4:4] = [f"{k}: {counts[k]}" for k in ("supported","partially_supported","unsupported","missing decision","duplicate decisions","duplicate claim ID")]
    return "\n".join(lines)+"\n"

def _fw_download_pdf(data):
    import base64
    from pathlib import Path
    from datetime import datetime
    if not data.startswith(b"%PDF-") or b"%%EOF" not in data[-1024:]:
        st.error("Invalid PDF. Generate the report again.")
        return
    payload = base64.b64encode(data).decode("ascii")
    identity = hashlib.sha256(data).hexdigest()[:20]
    markup = """
    <button type="button" id="fw-pdf-IDENTITY"
       style="font:bold 13px 'Courier New',monospace;background:#deddd2;color:#10252b;border:2px outset #ecebdf;padding:8px 12px;cursor:pointer">DOWNLOAD PDF</button>
    <script>
    (() => {
      const node = document.getElementById("fw-pdf-IDENTITY");
      if (!node) return;
      node.onclick = function () {
        const bytes = Uint8Array.from(atob("PAYLOAD"), c => c.charCodeAt(0));
        const url = URL.createObjectURL(new Blob([bytes],{type:"application/pdf"}));
        const a = document.createElement("a");
        a.href = url;
        a.download = "Fieldwork-Report.pdf";
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(url),60000);
      };
    })();
    </script>
    """.replace("IDENTITY",identity).replace("PAYLOAD",payload)
    st.html(markup, unsafe_allow_javascript=True)
    if st.button("SAVE PDF TO OUTPUTS",key="fw_local_pdf_save"):
        try:
            folder = Path(__file__).resolve().parents[2] / "outputs"
            folder.mkdir(exist_ok=True)
            path = folder / ("Fieldwork-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f") + ".pdf")
            with path.open("xb") as file:
                file.write(data)
            st.success("Saved in outputs / " + path.name)
        except OSError as error:
            st.error(f"Could not save PDF: {error}")
