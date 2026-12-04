"""Guardrails — decide answer vs refuse before any retrieval or LLM call.

classify(question) -> {"intent": ..., "reason": ...}
Order (first match wins): pii → advice → returns → statements → out_of_scope → fact.

Advice is detected by phrasing, not single words: "Is exit load charged if I sell within a
year?" and "minimum amount to invest" are facts, not advice.
"""
from __future__ import annotations

import re

# ---------------------------------------------------------------- PII
PII_PATTERNS = {
    "PAN": re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", re.I),
    "Aadhaar": re.compile(r"\b[2-9][0-9]{3}[\s-]?[0-9]{4}[\s-]?[0-9]{4}\b"),
    "phone": re.compile(r"(?<![\d])(?:\+?91[\s-]?|0)?[6-9][0-9]{4}[\s-]?[0-9]{5}(?![\d])"),
    "email": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"),
    "OTP": re.compile(r"\b(otp|one[\s-]?time\s+password|pin)\b\D{0,15}\d{4,8}\b", re.I),
    "account or folio number": re.compile(
        r"\b(folio|account|a/c|acct|bank\s+account|demat|client\s+id)\s*(no\.?|number|#)?\s*(is|:|-)?\s*[A-Z0-9/-]*\d{6,}[A-Z0-9/-]*", re.I),
    "long number": re.compile(r"(?<![\d.,₹])\d{9,18}(?![\d.,%])"),
}


def find_pii(text: str) -> list[str]:
    return [name for name, rx in PII_PATTERNS.items() if rx.search(text)]


# ---------------------------------------------------------------- intents
ADVICE = re.compile(
    r"\bshould\s+(i|we)\b|\bshall\s+i\b|\bmust\s+i\b"
    r"|\b(is|are)\s+(it|this|they|the\s+fund|[\w\s]{0,40}fund)\s+(a\s+)?(good|bad|safe|worth|better|best|right|wise)"
    r"|\bwhich\s+(one|fund|scheme|is)\b.{0,40}\b(better|best|choose|pick|buy|invest|prefer|suitable)\b"
    r"|\b(better|best)\s+(fund|scheme|option|choice|investment)\b|\bbest\b.{0,30}\b(fund|scheme)s?\b"
    r"|\b(recommend|suggest|advise|advice)\b"
    r"|^\s*(is|are)\b.{0,60}\b(safe|safer|risky|good|bad|worth\s+it|a\s+good\s+(choice|buy|option))\s*\??\s*$"
    r"|\bworth\s+(investing|buying|it)\b|\bgood\s+(time|investment|idea)\b"
    r"|\bhow\s+much\s+(should|do|must|can)\s+(i|we)\s+(invest|put|keep|allocate)\b"
    r"|\b(buy|sell|hold|exit|switch|redeem|stop)\s+(now|today|or\s+(sell|hold|buy|not))\b"
    # "Can I switch/redeem…?" asks what is possible (a fact); only "should I…" asks for a decision

    r"|\bmy\s+(portfolio|holdings|investments?|allocation)\b|\bsuitable\s+for\s+me\b|\bfor\s+me\b.{0,20}\b(good|right|suitable)"
    r"|\bwill\s+(it|this|the\s+fund)\s+(go\s+up|rise|fall|grow|double)\b|\bguarantee",
    re.I,
)
RETURNS = re.compile(
    r"\breturns?\b|\bcagr\b|\bxirr\b|\bperform(ance|ed|ing)?\b|\bnav\s+(growth|history)\b"
    r"|how\s+much\s+(will|would|can|could)\s+(i|my\s+money|it)\s+(earn|make|get|grow)"
    r"|\b(gain|profit|yield)s?\b(?!.{0,15}statement)|\bbeat(s|en)?\s+the\s+(market|benchmark|index)\b",
    re.I,
)
STATEMENTS = re.compile(
    r"\bstatements?\b|\bcas\b|consolidated\s+account|capital[\s-]+gains?\s+(statement|report)|"
    r"\btax\s+(proof|statement|certificate)\b|\b80c\s+(proof|certificate|statement)\b|transaction\s+(history|statement|report)",
    re.I,
)
MF_WORDS = re.compile(
    r"\b(fund|funds|scheme|mutual|mf|sip|elss|nav|exit\s+load|load|lock[\s-]?in|benchmark|risk[\s-]?o[\s-]?meter|riskometer|"
    r"expense\s+ratio|ter|aum|kim|sid|factsheet|redeem|redemption|units?|folio|amc|nifty|index|liquid|large\s*cap|"
    r"flexi\s*cap|tax\s*saver|direct\s+plan|regular\s+plan|idcw|growth\s+option|lump\s*sum|minimum|invest(ment|ing)?|"
    r"fund\s+managers?|portfolio|category|plans?|options?|swp|stp|switch|allotment|statements?|cas|objective|asset\s+allocation|units?|charges?|fees?|tax)\b",
    re.I,
)
OTHER_AMCS = re.compile(
    r"\b(axis|kotak|nippon|aditya\s+birla|absl|uti|dsp|mirae|tata|parag\s+parikh|ppfas|quant|motilal|franklin|"
    r"edelweiss|invesco|canara\s+robeco|bandhan|hsbc|sundaram|mahindra|baroda|lic\s+mf|pgim|navi|groww\s+mutual)\b",
    re.I,
)


def classify(question: str, scheme_selected: bool = False) -> dict:
    q = question.strip()
    pii = find_pii(q)
    if pii:
        return {"intent": "pii", "reason": pii}
    if ADVICE.search(q):
        return {"intent": "advice", "reason": ADVICE.search(q).group(0)}
    if RETURNS.search(q):
        return {"intent": "returns", "reason": RETURNS.search(q).group(0)}
    if STATEMENTS.search(q):
        return {"intent": "statements", "reason": STATEMENTS.search(q).group(0)}
    if OTHER_AMCS.search(q):
        return {"intent": "out_of_scope", "reason": f"other AMC: {OTHER_AMCS.search(q).group(0)}"}
    if not scheme_selected and not MF_WORDS.search(q):  # with a scheme picked, retrieval decides "not found"
        return {"intent": "out_of_scope", "reason": "not about mutual funds"}
    return {"intent": "fact", "reason": None}


def redact(text: str) -> str:
    """For any logging: replace PII with a placeholder (the app never logs questions that contain PII)."""
    for name, rx in PII_PATTERNS.items():
        text = rx.sub(f"[{name} removed]", text)
    return text
