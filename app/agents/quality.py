"""Conservative filters before model selection. Keep exact source text for verification."""
import re

def usable(q):
    text=q.strip()
    if not text or text.rstrip('”"’)').endswith(("?","？")):
        return False
    if re.match(r"^(?:#{1,6}\s|h\d+\s*[:.]|hypothesis\b|table of contents\b|(?:but|and|therefore|however|this is because)\b)",text,re.I):
        return False
    if re.search(r"\b(?:listen listen|view more)\b|\]\(#|(?:\s\d{1,3}\s+[A-Z][^\n]{2,65}){2}",text):
        return False
    return True

def title(text):
    text=re.sub(r"</?[^>]{1,50}>|(?<!\w)b>|</b\b","",text)
    return " ".join(text.split())

def related(term,quote):
    patterns={
        "workforce skills":r"skills? (?:shortages?|gaps?|requirements?|training)|(?:up|re)skilling|training programs?|skills required",
        "job creation":r"creat(?:e|es|ing|ed) (?:[\w-]+ ){0,3}(?:jobs?|employment|roles?)|emerging (?:[\w-]+ ){0,2}(?:roles?|jobs?)",
        "wages":r"wage|salary|salaries|hourly earnings",
        "productivity":r"output per (?:employee|person|unit of labor)|labou?r productivity",
    }
    return term in patterns and bool(re.search(r"\b(?:"+patterns[term]+r")\b",quote,re.I))
