"""Sentence selection and exact quotation retrieval for the analysis agent."""
import json
import re
from collections import Counter
from pydantic import BaseModel, Field, ValidationError


class Selection(BaseModel):
    evidence_id: str
    statement: str
    theme: str


class Selections(BaseModel):
    claims: list[Selection] = Field(max_length=3)


from app.agents.quality import usable

def passages(sources):
    index = {}
    counts = Counter(s.source_id for s in sources)
    for src in sources:
        if counts[src.source_id] != 1:
            continue
        seen = set()
        for line in src.content.splitlines():
            for q in re.split(r'(?<=[.!?。！？])\s+(?=[A-Z0-9“"])', line):
                q = q.strip()
                if (not usable(q) or not 20 <= len(q) <= 520 or q in seen or
                    not re.search(r'[.!?。！？]["”’)]*$', q) or
                    re.search(r'\||…|\.{3}|view more|\[\s*\]| \* ', q, re.I) or
                    re.search(r'\b(?:and|or|with|of|the|to|that|in|for|a|an|by|from|which|but|didn|isn)\W*$',q,re.I)):
                    continue
                seen.add(q)
                index[f"E{len(index)+1}"] = (src.source_id, q)
    return index


def numbers(text):
    return Counter(re.findall(r'(?<!\w)[+−-]?\d+(?:[.,]\d+)*(?:\s*%)?',text.replace(" %","%")))


def is_forecast(text):
    text = re.sub(r"\b(?:demand|weather|sales|load|price|traffic|energy|financial) forecasting\b|\bto forecast (?:demand|weather|sales|load|prices?|traffic)\b","modeling",text,flags=re.I)
    return bool(re.search(r'\b(?:expects?|expected|anticipat(?:es?|ed|ing)(?!\s+(?:equipment |machine )?(?:failures?|faults?|breakdowns?))|predict(?:s|ed|ion|ions)?|forecast\w*|project(?:s|ed|ion|ions)|will|might|could|likely|may|potentially)\b',text,re.I))


def reason(statement, quote):
    if re.search(r"\bcan\b",quote,re.I) and not re.search(r"\b(?:can|may|might|could|potentially)\b",statement,re.I):
        return "lost capability qualifier"
    if not statement.strip() or len(re.findall(r'[.!?]\s+[A-Z]',statement)):
        return "empty or multiple statements"
    if numbers(statement)-numbers(quote):
        return "number or percentage absent from evidence"
    if is_forecast(quote) and not is_forecast(statement):
        return "lost forecast or uncertainty"
    if re.search(r'\b(?:always|everywhere|all industries|across all sectors)\b',statement,re.I) and not re.search(r'\b(?:always|everywhere|all industries|across all sectors)\b',quote,re.I):
        return "added universal scope"
    if re.search(r"\b(?:jobs?|roles?|employment|positions?)\b",statement,re.I) and re.search(r'\b(?:creating|creates?|created|creation|new jobs?|new roles?|job growth)\b',statement,re.I) and not re.search(r'\b(?:creat(?:es?|ing|ed|ion)|new|emerg\w*|growth|grow\w*|increas\w*|hiring)\b',quote,re.I):
        return "job creation not stated"
    return ""


def extract(llm, prompt, question, sources, batch_schema):
    index = passages(sources)
    if not index:
        return batch_schema(claims=[]), ["No complete passages met the evidence format rules."]
    data = {"question": question, "passages": {k:v[1] for k,v in index.items()}}
    reply = llm.generate_structured(system_prompt=prompt,user_prompt=json.dumps(data,ensure_ascii=False),
                                    schema=Selections,max_tokens=1024)
    accepted, used, notes = [], set(), []
    for item in Selections.model_validate(reply).claims:
        key = item.evidence_id.strip()
        if key not in index or key in used:
            notes.append("Skipped an unknown or repeated evidence ID.")
            continue
        sid, quote = index[key]
        problem = reason(item.statement, quote)
        if problem:
            notes.append(f"{sid} {key} skipped: {problem}.")
            continue
        try:
            draft = batch_schema(claims=[dict(statement=item.statement.strip(), theme=item.theme.strip(),
                                evidence=[dict(source_id=sid,quote=quote)])]).claims[0]
        except ValidationError:
            notes.append(f"{sid} {key} skipped: claim or evidence outside schema limits.")
            continue
        accepted.append(draft)
        used.add(key)
    return batch_schema(claims=accepted), notes
