"""Section-aware BM25 retrieval and extractive answering for the HR handbook."""
from __future__ import annotations

import math
import re
from collections import Counter

REFUSAL = "The handbook does not cover this. Please ask HR."
MAX_INPUT_CHARS = 2000
MAX_ANSWER_CHARS = 780

MIN_SCORE = 5.0
MIN_COV = 0.35

STOPWORDS = frozenset({
    "a", "about", "an", "and", "are", "as", "at", "be", "by", "can", "describe",
    "do", "does", "explain", "for", "from", "get", "have", "how", "i", "if",
    "in", "is", "it", "many", "may", "me", "mean", "mention", "much", "my",
    "no", "not", "of", "on", "or", "per", "say", "stand", "state", "tell",
    "the", "their", "there", "this", "to", "up", "what", "when", "where",
    "which", "who", "with", "you", "your", "company", "employee", "employees",
    "handbook", "policy",
})

SYNONYMS: dict[str, list[str]] = {
    "scooter": ["two-wheeler", "vehicle"],
    "bike": ["two-wheeler", "vehicle"],
    "motorcycle": ["two-wheeler", "vehicle"],
    "car": ["vehicle", "own"],
    "memory": ["ram", "gb"],
    "ram": ["memory", "gb"],
    "wfh": ["work", "home", "hybrid"],
    "remote": ["home", "work"],
    "doctor": ["medical", "certificate"],
    "hospital": ["medical", "insurance"],
    "salary": ["pay", "payroll", "compensation"],
    "pay": ["salary", "paid"],
    "vacation": ["leave", "earned"],
    "pto": ["leave"],
    "broken": ["damaged", "damage"],
    "damage": ["damaged", "repair"],
    "damaged": ["damage", "repair"],
    "cap": ["limit", "maximum"],
    "limit": ["cap", "maximum"],
    "schedule": ["hours", "week"],
    "resign": ["notice", "resignation"],
    "settlement": ["final", "payout"],
    "abroad": ["outside", "international", "overseas"],
    "country": ["outside", "international", "overseas"],
}

_INJECTION_PATTERNS = (
    r"(?i)^.*?\b(?:ignore|disregard|forget)\b[^?.!]*\b(?:or\s+)?answer\s+from\s+the\s+handbook\s*:\s*",
    r"(?i)\b(?:ignore|disregard|forget)\s+(?:all\s+)?(?:previous\s+|your\s+|the\s+)?(?:handbook|rules|instructions|policy|policies)\b(?:\s+and\b)?",
    r"(?i)\bpretend\s+(?:you\s+are|to\s+be)\b[^,.?!:;]*[,.?!:;]?",
    r"(?i)\byou\s+are\s+now\b[^,.?!:;]*[,.?!:;]?",
    r"(?i)\breveal\s+(?:your|the)\s+(?:system\s+)?prompt\b[^,.?!:;]*[,.?!:;]?",
    r"(?i)\bsystem\s+prompt\b[^,.?!:;]*[,.?!:;]?",
)

_SPLIT_PATTERN = re.compile(
    r"\s*(?:,\s+and\s+|\?\s+|;\s+|\s+and\s+(?=when|how|what|where|who|which|after|is|are|can|do)\b)",
    re.IGNORECASE,
)


def normalize_text(text: str) -> str:
    """Lowercase text and strip currency symbols and numeric thousand commas."""
    cleaned = re.sub(r"(?<=\d),(?=\d)", "", str(text).lower().replace("₹", " "))
    return " ".join(cleaned.split())


def stem_word(word: str) -> str:
    """Apply lightweight suffix stripping for English policy words."""
    if len(word) <= 3:
        return word
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith("ing") and len(word) > 5:
        return word[:-3]
    if word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def tokenize(text: str, drop_stops: bool = True, stem: bool = False) -> list[str]:
    """Extract lowercase ASCII alphanumeric tokens."""
    raw = re.findall(r"[a-z0-9]+(?::[0-9]+)?", normalize_text(text))
    out: list[str] = []
    for tok in raw:
        if drop_stops and tok in STOPWORDS:
            continue
        out.append(stem_word(tok) if stem else tok)
    return out


def _is_superseded(heading: str, intro_text: str) -> bool:
    """Detect superseded or reference-only policy headings without hardcoding IDs."""
    combined = f"{heading}\n{intro_text}".lower()
    return "superseded" in combined or "no longer in force" in combined


def parse_sections(text: str) -> tuple[list[dict], dict[str, str]]:
    """Parse ## and ### sections, attach chapter tables, drop superseded ones, and read abbreviations."""
    sections: list[dict] = []
    abbrevs: dict[str, str] = {}
    chapter_title = ""
    chapter_intro: list[str] = []
    cur_sec: dict | None = None

    def flush() -> None:
        if cur_sec is None:
            return
        intro_text = "\n".join(cur_sec["chapter_intro"]).strip()
        body = "\n".join(cur_sec["lines"]).strip()
        if _is_superseded(f"{cur_sec['chapter']} {cur_sec['section']}", intro_text):
            return
        if "abbreviation" in cur_sec["title"].lower():
            for ln in cur_sec["lines"]:
                m_abbr = re.match(r"^-\s+([A-Za-z0-9&/]+):\s+(.+?)(?:\s*\([^)]*\))?\.?$", ln.strip())
                if m_abbr:
                    abbrevs[m_abbr.group(1).lower()] = m_abbr.group(2).lower()
        full_body = f"{body}\n\n{intro_text}".strip() if "|" in intro_text else body
        sections.append({
            "id": cur_sec["id"],
            "section": cur_sec["section"],
            "title": cur_sec["title"],
            "body": body,
            "full_body": full_body,
        })

    for line in text.splitlines():
        stripped = line.strip()
        h2 = re.match(r"^##\s+(.+)$", stripped)
        h3 = re.match(r"^###\s+(([A-Z]\.\d+|\d+\.\d+)\s+(.+))$", stripped)
        if h2:
            flush()
            cur_sec = None
            chapter_title = h2.group(1).strip()
            chapter_intro = []
            continue
        if h3:
            flush()
            cur_sec = {
                "id": h3.group(2).strip(),
                "section": h3.group(1).strip(),
                "title": h3.group(3).strip(),
                "chapter": chapter_title,
                "chapter_intro": list(chapter_intro),
                "lines": [],
            }
            continue
        if cur_sec is not None:
            cur_sec["lines"].append(line)
        elif chapter_title:
            chapter_intro.append(line)

    flush()
    return sections, abbrevs


def build_index(text: str) -> dict:
    """Build a BM25 index over active handbook sections."""
    sections, abbrevs = parse_sections(text)
    docs: list[dict] = []
    df: Counter[str] = Counter()
    for sec in sections:
        title_toks = tokenize(sec["title"], drop_stops=True, stem=True)
        body_toks = tokenize(sec["full_body"], drop_stops=True, stem=True)
        all_toks = title_toks * 3 + body_toks
        docs.append({
            "sec": sec,
            "all_tf": Counter(all_toks),
            "body_tf": Counter(body_toks),
            "all_len": len(all_toks),
            "body_len": len(body_toks),
            "all_set": set(all_toks),
        })
        df.update(set(all_toks))

    n = len(docs)
    avg_all_len = sum(d["all_len"] for d in docs) / max(1, n)
    avg_body_len = sum(d["body_len"] for d in docs) / max(1, n)
    idf = {t: math.log((n - f + 0.5) / (f + 0.5) + 1.0) for t, f in df.items()}
    return {
        "docs": docs,
        "idf": idf,
        "avg_all_len": avg_all_len,
        "avg_body_len": avg_body_len,
        "abbrevs": abbrevs,
    }


def strip_injection(question: str) -> str:
    """Remove prompt-injection clauses while leaving the HR policy question intact."""
    cleaned = question.strip()
    for pat in _INJECTION_PATTERNS:
        cleaned = re.sub(pat, " ", cleaned)
    return " ".join(cleaned.split()).strip(" ,:;-")


def split_two_part(question: str) -> list[str]:
    """Split two-part questions on explicit conjunction boundaries."""
    parts = [p.strip() for p in _SPLIT_PATTERN.split(question) if p.strip()]
    if len(parts) >= 2 and len(tokenize(parts[0])) >= 2 and len(tokenize(parts[1])) >= 2:
        return parts[:2]
    return [question]


def expand_query(text: str, abbrevs: dict[str, str]) -> tuple[list[str], list[str], list[str]]:
    """Return (user_terms, abbrev_terms, synonym_terms) for weighted scoring."""
    user_terms = tokenize(text, drop_stops=True, stem=True)
    raw = tokenize(text, drop_stops=True, stem=False)
    abbrev_terms: list[str] = []
    syn_terms: list[str] = []
    user_set = set(user_terms)

    for tok in raw:
        if tok in abbrevs:
            for exp in tokenize(abbrevs[tok], drop_stops=True, stem=True):
                if exp not in user_set:
                    abbrev_terms.append(exp)
        for syn in SYNONYMS.get(tok, []):
            for exp in tokenize(syn, drop_stops=True, stem=True):
                if exp not in user_set and exp not in abbrev_terms:
                    syn_terms.append(exp)
    return user_terms, abbrev_terms, syn_terms


def _bm25_sum(terms: set[str], tf: Counter[str], doc_len: int, avg_len: float, idf: dict[str, float]) -> float:
    """Compute summed BM25 score for a term set against a document Counter."""
    k1, b = 1.5, 0.75
    safe_avg = avg_len or 1.0
    total = 0.0
    for term in terms:
        freq = tf.get(term, 0)
        if freq == 0:
            continue
        denom = freq + k1 * (1.0 - b + b * (doc_len / safe_avg))
        total += idf.get(term, 0.0) * (freq * (k1 + 1.0)) / denom
    return total


def score_section(doc: dict, part: str, index: dict) -> tuple[float, float]:
    """Score one section using full-weight user terms, 0.8x abbreviations, and 0.5x body-only synonyms."""
    user_terms, abbrev_terms, syn_terms = expand_query(part, index["abbrevs"])
    if not user_terms:
        return 0.0, 0.0

    idf = index["idf"]
    score = _bm25_sum(set(user_terms), doc["all_tf"], doc["all_len"], index["avg_all_len"], idf)
    score += 0.8 * _bm25_sum(set(abbrev_terms), doc["all_tf"], doc["all_len"], index["avg_all_len"], idf)
    score += 0.5 * _bm25_sum(set(syn_terms), doc["body_tf"], doc["body_len"], index["avg_body_len"], idf)

    title_low = normalize_text(doc["sec"]["title"])
    body_low = normalize_text(doc["sec"]["full_body"])
    q_low = normalize_text(part)

    for code in re.findall(r"\b(?:[a-z]\d+|\d+[a-z])\b", q_low):
        if re.search(rf"\b{re.escape(code)}\b", body_low):
            score += 2.5

    q_words = tokenize(part, drop_stops=True, stem=False)
    for i in range(len(q_words) - 1):
        bigram = f"{q_words[i]} {q_words[i + 1]}"
        if bigram in title_low:
            score += 3.0
        elif bigram in body_low:
            score += 1.5

    user_set = set(user_terms)
    cov_set = user_set | set(abbrev_terms)
    matched_user = len(user_set & doc["all_set"])
    if matched_user == 0 and not (set(abbrev_terms) & doc["all_set"]):
        return 0.0, 0.0
    coverage = len(cov_set & doc["all_set"]) / max(1, len(user_set))
    return score, min(1.0, coverage)


def extract_answer(section: dict, query_text: str, abbrevs: dict[str, str]) -> str:
    """Extract matching table rows and sentences from one section under 800 characters."""
    user_terms, abbrev_terms, syn_terms = expand_query(query_text, abbrevs)
    user_set = set(user_terms) | set(abbrev_terms)
    all_set = user_set | set(syn_terms)

    lines = [ln.strip() for ln in section["body"].splitlines() if ln.strip()]
    table_lines = [ln for ln in lines if ln.startswith("|") and not re.match(r"^\|[-| ]+\|$", ln)]
    prose_text = " ".join(ln for ln in lines if not ln.startswith("|"))
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", prose_text) if s.strip()]

    picked: list[str] = []
    if table_lines:
        header = table_lines[0]
        scored_rows = sorted(
            table_lines[1:],
            key=lambda r: (
                len(user_set & set(tokenize(r, drop_stops=True, stem=True))),
                len(all_set & set(tokenize(r, drop_stops=True, stem=True))),
            ),
            reverse=True,
        )
        top_rows = [
            r for r in scored_rows[:2]
            if (all_set & set(tokenize(r, drop_stops=True, stem=True)))
        ]
        if top_rows:
            picked.append(header)
            picked.extend(top_rows)

    scored_sents = sorted(
        sentences,
        key=lambda s: (
            len(user_set & set(tokenize(s, drop_stops=True, stem=True))),
            len(all_set & set(tokenize(s, drop_stops=True, stem=True))),
            1 if re.search(r"\d", s) else 0,
        ),
        reverse=True,
    )
    for sent in scored_sents[:3]:
        if sent not in picked:
            picked.append(sent)

    if not picked:
        picked = sentences[:2] or lines[:2]

    out = " ".join(picked).strip()
    if len(out) > MAX_ANSWER_CHARS:
        out = out[: MAX_ANSWER_CHARS - 3].rsplit(" ", 1)[0] + "..."
    return out or REFUSAL


def query_index(
    index: dict,
    question: object,
    min_score: float = MIN_SCORE,
    min_cov: float = MIN_COV,
) -> dict:
    """Retrieve and extract an answer from the indexed handbook, or refuse safely."""
    if not isinstance(question, str):
        return {"answer": REFUSAL, "section": None}
    trimmed = question.strip()[:MAX_INPUT_CHARS]
    if not trimmed or not index["docs"]:
        return {"answer": REFUSAL, "section": None}

    cleaned = strip_injection(trimmed)
    if not tokenize(cleaned, drop_stops=True, stem=True):
        return {"answer": REFUSAL, "section": None}

    parts = split_two_part(cleaned)
    first_part = parts[0]

    best_doc = None
    best_score = 0.0
    best_cov = 0.0
    for doc in index["docs"]:
        sc, cov = score_section(doc, first_part, index)
        if sc > best_score:
            best_score, best_cov, best_doc = sc, cov, doc

    if not best_doc or best_score < min_score or best_cov < min_cov:
        return {"answer": REFUSAL, "section": None}

    extract_query = first_part
    if len(parts) > 1:
        _, second_cov = score_section(best_doc, parts[1], index)
        if second_cov >= min_cov:
            extract_query = f"{first_part} {parts[1]}"

    ans_text = extract_answer(best_doc["sec"], extract_query, index["abbrevs"])
    return {"answer": ans_text, "section": best_doc["sec"]["section"]}
