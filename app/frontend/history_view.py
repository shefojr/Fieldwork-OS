"""Streamlit controls for the local research archive."""
import hashlib
from datetime import datetime
import sqlite3
import streamlit as st
from app.frontend.archive import Archive, fingerprint

ERRORS=(OSError,sqlite3.Error,ValueError,TypeError,KeyError)

def remember(result,report=None,pdf=None):
    if not result:
        return
    s=st.session_state
    try:
        key=fingerprint(result)
        digest=hashlib.sha256(report.encode()).hexdigest() if report else ""
        mark=(key,digest,bool(pdf))
        prior=s.get("fw_archive_mark")
        if prior and prior[0]==key and (not report or (prior[1]==digest and (prior[2] or not pdf))):
            return
        row=Archive().save(result,report,pdf)
        s["fw_archive_mark"]=mark
        s["fw_record_id"]=row
    except ERRORS as e:
        st.warning(f"History save failed ({type(e).__name__}). Download a copy before closing.")

def reopen(row_id,widget_key):
    s=st.session_state
    try:
        data,report,pdf=Archive().load(row_id)
        key=fingerprint(data)
        question=data["question"]
        digest=hashlib.sha256(report.encode()).hexdigest() if report else ""
    except ERRORS:
        s["fw_history_notice"]="Could not read this record. Current research kept."
        return
    s["draft_question"]=question
    s["preview_question"]=question
    if widget_key:
        s[widget_key]=question
    s["research_preview"]=data
    s["fw_saved_report"]=(key,report) if report else None
    s["fw_pdf_export"]=((key,digest),pdf) if report and pdf else None
    s["fw_archive_mark"]=(key,digest,bool(pdf))
    s["fw_record_id"]=row_id
    s["fw_history_notice"]=f"Opened record {row_id}. See Results or Analysis."

def _move(offset):
    st.session_state["fw_page"]=max(0,st.session_state.get("fw_page",0)+offset)

def history_panel(widget_key=None):
    s=st.session_state
    remember(s.get("research_preview"))
    if s.get("fw_history_notice"):
        st.info(s.pop("fw_history_notice"))
    with st.expander("RESEARCH HISTORY"):
        term=st.text_input("Search saved questions",key="fw_history_search")
        if s.get("fw_last_term")!=term:
            s["fw_page"]=0
            s["fw_last_term"]=term
        page=s.get("fw_page",0)
        db=Archive()
        try:
            rows=db.entries(term,page)
        except ERRORS as e:
            st.warning(f"Archive unavailable ({type(e).__name__}).")
            return
        if not rows:
            st.caption("No matching research." if term else "Completed research will appear here.")
        for row in rows[:5]:
            stamp=datetime.fromisoformat(row["created"]).astimezone().strftime("%d %b %Y  %H:%M")
            status="REPORT SAVED" if row["ready"] else "RESEARCH SAVED"
            st.caption(f"#{row['id']}   {stamp}   /   {status}")
            st.text(row["question"])
            st.button(f"OPEN #{row['id']}",key=f"fw_open_{row['id']}",on_click=reopen,args=(row["id"],widget_key))
        if page:
            st.button("NEWER",key="fw_newer",on_click=_move,args=(-1,))
        if len(rows)>5:
            st.button("OLDER",key="fw_older",on_click=_move,args=(1,))
        if st.button("BACK UP HISTORY",key="fw_archive_backup"):
            try:
                name="Fieldwork-"+datetime.now().strftime("%Y%m%d-%H%M%S-%f")+".sqlite3"
                path=db.backup(db.path.parent/"backups"/name)
                st.success(f"Saved {path}")
            except ERRORS:
                st.warning("Backup failed. Check free space and folder permissions.")
        st.caption("Stored locally for this computer account. Anyone using this dashboard can open these records.")
