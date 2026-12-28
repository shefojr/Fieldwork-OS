"""Render an existing Fieldwork V2 report entirely in memory."""
import re
from datetime import date
from io import BytesIO
from html import escape
from urllib.parse import urlsplit
from collections import Counter
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, KeepTogether, PageBreak, Table, TableStyle

GREEN="#10493F"
GOLD="#956022"
INK="#202F36"
GRAY="#485F60"
W,H=A4
X=48
WIDTH=W-2*X-12
sections=["EXECUTIVE SUMMARY","QUESTION COVERAGE","KEY FINDINGS AND EVIDENCE",
          "FORECASTS AND UNCERTAINTY","CONFLICTS","CONCLUSION","LIMITATIONS","SOURCES AND REVIEW NOTES"]

def safe_url(value):
    try:
        u=urlsplit(value)
        if u.scheme in ("http","https") and u.hostname and not u.username and not re.search(r'[\s<>\\"]',value):
            return value
    except ValueError:
        pass
    return ""

def make_pdf(report,result,day=None):
    if hasattr(result,"model_dump"):
        result=result.model_dump(mode="json")
    lines=report.strip().splitlines()
    question=lines[1]
    groups={s:[] for s in sections}
    section=None
    for i,line in enumerate(lines[2:],2):
        if line in groups and i+1<len(lines) and lines[i+1]=="-"*len(line):
            section=line
        elif section and line.strip() and not re.fullmatch("-+",line):
            groups[section].append(line.strip())
    if not section:
        raise ValueError("Generate a Writer V2 report first.")
    refs=[]
    for line in groups[sections[-1]]:
        m=re.match(r"^\[(S\d+)\]\s*(.*)",line)
        if m:
            refs.append([m[1],m[2]])
        elif refs:
            refs[-1].append(line)
    links={r[0]:safe_url(r[2]) for r in refs if len(r)>2}
    def cite(m):
        label=m.group()
        url=links.get(m[1])
        if url:
            return '<link href="'+escape(url)+'" color="#116955"><b>'+label+'</b></link>'
        return label
    def para(t,size=11,face="Helvetica",color=INK,after=6,lead=None,keep=False,link=None):
        text=escape(str(t))
        if link:
            text='<link color="#116955" href="'+escape(link)+'"><u>'+text+'</u></link>'
        else:
            text=re.sub(r'\[E\d+/(S\d+)\]',cite,text)
        return Paragraph(text,ParagraphStyle("text",fontName=face,fontSize=size,leading=lead or size*1.38,
                     textColor=HexColor(color),spaceAfter=after,keepWithNext=keep,splitLongWords=True))
    def heading(t):
        return para(t,16,"Times-Bold",GREEN,5,keep=True)
    def title(t):
        return para(t,24,"Times-Bold",GREEN,12,27,True)
    def tag(t):
        return para(t,9,"Courier-Bold",GOLD,4,keep=True)
    stamp=day or date.today().isoformat()
    buf=BytesIO()
    doc=SimpleDocTemplate(buf,pagesize=A4,leftMargin=X,rightMargin=X,topMargin=83,bottomMargin=65,
                          title=question,author="Fieldwork Public Library")
    def frame(c,d):
        c.saveState()
        c.setFillColor(HexColor(GREEN))
        c.rect(0,H-8,W,8,fill=1,stroke=0)
        for i,h in enumerate([13,16,14,16]):
            c.rect(X+6+4*i,H-51,2.5,h,fill=1,stroke=0)
        c.setFont("Times-Bold",14)
        c.drawString(X+29,H-50,"Fieldwork Public Library")
        c.setFont("Courier-Bold",9)
        c.drawRightString(W-X-6,H-49,"REFERENCE DEPARTMENT")
        c.setStrokeColor(HexColor("#98B3A8"))
        for y in (H-64,50):
            c.line(X+6,y,W-X-6,y)
        c.setFont("Courier",9)
        c.drawString(X+6,32,"FIELDWORK OS   /   RESEARCH REPORT     "+stamp)
        c.drawRightString(W-X-6,32,f"PAGE {d.page:02d}")
        c.restoreState()
    claims=result["analysis"]["claims"]
    checks=result["verification"]["decisions"]
    ids=Counter(c["claim_id"] for c in claims)
    decisions=Counter(c["claim_id"] for c in checks)
    counts=Counter(c["verdict"] for c in checks if ids[c["claim_id"]]==decisions[c["claim_id"]]==1)
    stats=[("Claims",len(claims)),("Supported",counts["supported"]),("Partial",counts["partially_supported"]),
           ("Unsupported",counts["unsupported"]),("Unverified",len(claims)-sum(counts.values()))]
    table=Table([[para(v,17,"Helvetica-Bold",GREEN,0) for k,v in stats],[para(k,9,"Helvetica",GRAY,0) for k,v in stats]],colWidths=[WIDTH/5]*5)
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),HexColor("#EAF2ED")),("LEFTPADDING",(0,0),(-1,-1),10),
                               ("TOPPADDING",(0,0),(-1,0),6),("TOPPADDING",(0,1),(-1,1),0),("BOTTOMPADDING",(0,1),(-1,1),7)]))
    story=[tag("01   /   RESEARCH BRIEF"),title(question),table,Spacer(1,5),
           para("These counts show automated verdicts on the collected excerpts. They do not measure factual accuracy.",9,"Helvetica",GRAY,12)]
    def add(name,key,size=11):
        story.append(heading(name))
        for line in groups[key]:
            story.append(para(line,size,after=5))
        story.append(Spacer(1,6))
    add("Executive summary",sections[0])
    add("Question coverage",sections[1],10)
    add("Conclusion",sections[5])
    story.extend([heading("Research method"),para("Fieldwork plans the search, collects web excerpts, extracts claims and checks them against quotations. It compares selected claims for conflicts. The writer uses eligible excerpts for its summary and conclusion. Select a citation to open its source.",10)])
    story.extend([PageBreak(),tag("02   /   EVIDENCE RECORD"),title("Findings and supporting excerpts")])
    for index in [2,3,4]:
        if index>2:
            story.append(heading(["Tentative statements and forecasts","Conflict review"][index-3]))
        for line in groups[sections[index]]:
            m=re.match(r'^(C\d+)\s+(.*)\s+(\[E\d+/S\d+\])$',line)
            if m:
                story.append(KeepTogether([tag(m[1]+"    "+m[3]),para(m[2],11,"Times-Roman",INK,10,14)]))
            else:
                story.append(para(line,10))
    story.extend([PageBreak(),tag("03   /   REFERENCE DESK"),title("Sources and limitations")])
    add("Review notes",sections[6],10)
    story.append(heading("Cited sources"))
    for ref in refs:
        sid,label=ref[:2]
        url=links.get(sid)
        details=[para("["+sid+"]   "+label,11,"Helvetica-Bold",GREEN,2,link=url)]
        if url:
            details.append(para(url,8.5,"Helvetica",GRAY,3,link=url))
        details += [para(t,9.5,"Helvetica",GRAY,3) for t in ref[3:]]
        story.append(KeepTogether(details+[Spacer(1,8)]))
    if not refs:
        story.append(para("No cited sources."))
    doc.build(story,onFirstPage=frame,onLaterPages=frame)
    return buf.getvalue()
