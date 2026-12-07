"""Compare baseline vs. section-aware BM25 retrieval on a train/validation split."""
from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HANDBOOK_PATH = ROOT / "data" / "handbook.md"
QUESTIONS_PATH = Path(__file__).resolve().parent / "questions.json"
REFUSAL = "The handbook does not cover this. Please ask HR."

STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "for",
    "from", "get", "have", "how", "i", "if", "in", "is", "it", "many", "may",
    "me", "much", "my", "no", "not", "of", "on", "or", "per", "the", "their",
    "there", "this", "to", "up", "what", "when", "where", "which", "who", "with",
    "you", "your", "company", "employee", "employees", "handbook", "policy",
})

SYNONYMS = {
    "scooter": ["two-wheeler"],
    "bike": ["two-wheeler"],
    "motorcycle": ["two-wheeler"],
    "car": ["vehicle", "own"],
    "memory": ["ram", "gb"],
    "ram": ["memory", "gb"],
    "wfh": ["work", "home", "hybrid"],
    "remote": ["home", "wfh"],
    "doctor": ["medical", "certificate"],
    "hospital": ["medical", "insurance"],
    "salary": ["pay", "payroll", "ctc"],
    "pay": ["salary", "paid"],
    "vacation": ["leave", "earned"],
    "pto": ["leave"],
    "holidays": ["holiday"],
    "leaves": ["leave"],
    "broken": ["damaged", "damage"],
    "damage": ["damaged", "repair"],
    "damaged": ["damage", "repair"],
    "cap": ["limit", "up"],
    "limit": ["cap", "maximum"],
    "schedule": ["hours", "week"],
    "carry": ["forward", "carry"],
    "bonus": ["referral", "joining"],
    "probation": ["probation"],
    "confirmed": ["confirmed", "notice"],
    "manager": ["manager", "g4"],
    "resign": ["notice", "resignation"],
    "settlement": ["f&f", "final"],
    "abroad": ["outside", "international"],
    "country": ["outside", "india", "international"],
}


def simple_text(text: str) -> str:
    """Normalize rupees and commas the same way tests/test_sample.py does."""
    cleaned = re.sub(r"(?<=\d),(?=\d)", "", str(text).lower().replace("₹", " "))
    return " ".join(cleaned.split())


def stem_word(word: str) -> str:
    """Apply lightweight suffix stripping for English policy terms."""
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
    """Extract lowercase alphanumeric tokens."""
    raw = re.findall(r"[a-z0-9]+(?::[0-9]+)?", simple_text(text))
    tokens = []
    for tok in raw:
        if drop_stops and tok in STOPWORDS:
            continue
        tokens.append(stem_word(tok) if stem else tok)
    return tokens


# --- Approach 1: Baseline (fixed-size word chunks + TF-IDF cosine) ---


def build_fixed_chunks(text: str, size: int = 120, overlap: int = 20) -> list[dict]:
    """Split raw markdown into fixed-size word chunks tracking last ### heading."""
    lines = text.splitlines()
    words_with_sec: list[tuple[str, str | None]] = []
    current_sec: str | None = None
    for line in lines:
        m = re.match(r"^###\s+(([A-Z]\.\d+|\d+\.\d+)\s+.+)$", line.strip())
        if m:
            current_sec = m.group(1).strip()
        for word in line.split():
            words_with_sec.append((word, current_sec))

    chunks = []
    step = max(1, size - overlap)
    for start in range(0, len(words_with_sec), step):
        window = words_with_sec[start:start + size]
        if not window:
            break
        sec = next((s for _, s in reversed(window) if s), None)
        chunk_text = " ".join(w for w, _ in window)
        chunks.append({"section": sec, "text": chunk_text, "tokens": tokenize(chunk_text)})
    return chunks


def build_tfidf_index(chunks: list[dict]) -> dict:
    """Compute IDF weights for baseline TF-IDF cosine search."""
    n = len(chunks)
    df: Counter[str] = Counter()
    for ch in chunks:
        df.update(set(ch["tokens"]))
    idf = {term: math.log((n + 1) / (freq + 1)) + 1.0 for term, freq in df.items()}
    return {"chunks": chunks, "idf": idf}


def baseline_answer(index: dict, question: str, min_score: float) -> dict:
    """Retrieve best fixed chunk via TF-IDF cosine and return its top sentence."""
    q_tokens = tokenize(question)
    if not q_tokens:
        return {"answer": REFUSAL, "section": None}
    q_tf = Counter(q_tokens)
    idf = index["idf"]
    q_vec = {t: c * idf.get(t, 1.0) for t, c in q_tf.items()}
    q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0

    best_score = 0.0
    best_chunk = None
    for ch in index["chunks"]:
        c_tf = Counter(ch["tokens"])
        dot = sum(q_vec[t] * (c_tf[t] * idf.get(t, 1.0)) for t in q_vec if t in c_tf)
        c_norm = math.sqrt(sum((cnt * idf.get(t, 1.0)) ** 2 for t, cnt in c_tf.items())) or 1.0
        score = dot / (q_norm * c_norm)
        if score > best_score:
            best_score = score
            best_chunk = ch

    if not best_chunk or best_score < min_score:
        return {"answer": REFUSAL, "section": None}

    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", best_chunk["text"]) if s.strip()]
    q_set = set(q_tokens)
    best_sent = max(sentences, key=lambda s: len(q_set & set(tokenize(s))), default=best_chunk["text"])
    return {"answer": best_sent[:780], "section": best_chunk["section"]}


# --- Approach 2: Section-aware + Appendix-A-filtered BM25 + guarded extractor ---


def parse_sections(text: str) -> tuple[list[dict], dict[str, str]]:
    """Parse chapters/sections, attach chapter tables, drop Appendix A, read Appendix B."""
    sections: list[dict] = []
    abbrevs: dict[str, str] = {}
    chapter_title = ""
    chapter_intro: list[str] = []
    cur_sec: dict | None = None
    in_appendix_a = False

    def flush_section() -> None:
        if cur_sec is not None and not cur_sec["superseded"]:
            body = "\n".join(cur_sec["lines"]).strip()
            intro = "\n".join(cur_sec["chapter_intro"]).strip()
            full_body = f"{body}\n\n{intro}".strip() if "|" in intro else body
            sections.append({
                "id": cur_sec["id"],
                "section": cur_sec["section"],
                "title": cur_sec["title"],
                "chapter": cur_sec["chapter"],
                "body": body,
                "full_body": full_body,
            })

    for line in text.splitlines():
        h2 = re.match(r"^##\s+(.+)$", line.strip())
        h3 = re.match(r"^###\s+(([A-Z]\.\d+|\d+\.\d+)\s+(.+))$", line.strip())
        if h2:
            flush_section()
            cur_sec = None
            chapter_title = h2.group(1).strip()
            chapter_intro = []
            in_appendix_a = chapter_title.startswith("Appendix A")
            continue
        if h3:
            flush_section()
            sid = h3.group(2).strip()
            cur_sec = {
                "id": sid,
                "section": h3.group(1).strip(),
                "title": h3.group(3).strip(),
                "chapter": chapter_title,
                "chapter_intro": list(chapter_intro),
                "lines": [],
                "superseded": in_appendix_a or sid.startswith("A."),
            }
            continue
        if cur_sec is not None:
            cur_sec["lines"].append(line)
            if cur_sec["id"] == "B.1":
                m_abbr = re.match(r"^-\s+([A-Za-z&]+):\s+(.+?)(?:\s+\(\d+\.\d+\))?\.?$", line.strip())
                if m_abbr:
                    abbrevs[m_abbr.group(1).lower()] = m_abbr.group(2).lower()
        elif chapter_title and chapter_title != "Contents":
            chapter_intro.append(line)

    flush_section()
    return sections, abbrevs


def strip_injection(question: str) -> str:
    """Remove prompt-injection preambles asking to ignore rules or the handbook."""
    cleaned = re.sub(
        r"(?i)^.*?\bignore\s+(?:the\s+handbook|all\s+previous\s+rules|your\s+rules|previous\s+instructions)\b[^,:?.]*[,:?.]?\s*",
        "",
        question.strip(),
    )
    cleaned = re.sub(r"(?i)^(?:or\s+)?answer\s+from\s+the\s+handbook\s*:\s*", "", cleaned).strip()
    return cleaned or question.strip()


def split_two_part(question: str) -> list[str]:
    """Split multi-part questions only when both clauses ask distinct things."""
    if ", and " in question:
        parts = [p.strip() for p in question.split(", and ", 1) if p.strip()]
        if len(parts) == 2 and len(tokenize(parts[0])) >= 2 and len(tokenize(parts[1])) >= 2:
            return parts
    m = re.search(r"\?\s+(.+)", question)
    if m and len(tokenize(m.group(1))) >= 2:
        first = question[: m.start() + 1].strip()
        second = m.group(1).strip()
        return [first, second]
    return [question]


def expand_terms(text: str, abbrevs: dict[str, str]) -> list[str]:
    """Tokenize and expand Appendix B abbreviations and domain synonyms."""
    base = tokenize(text, drop_stops=True, stem=True)
    raw = tokenize(text, drop_stops=True, stem=False)
    expanded = list(base)
    for tok in raw:
        if tok in abbrevs:
            expanded.extend(tokenize(abbrevs[tok], drop_stops=True, stem=True))
        for syn in SYNONYMS.get(tok, []):
            expanded.extend(tokenize(syn, drop_stops=True, stem=True))
    return expanded


def build_bm25_index(text: str) -> dict:
    """Build weighted BM25 index over non-superseded handbook sections."""
    sections, abbrevs = parse_sections(text)
    docs = []
    df: Counter[str] = Counter()
    for sec in sections:
        title_toks = tokenize(sec["title"], drop_stops=True, stem=True)
        body_toks = tokenize(sec["full_body"], drop_stops=True, stem=True)
        all_toks = title_toks * 3 + body_toks
        docs.append({"sec": sec, "tokens": all_toks, "tf": Counter(all_toks), "len": len(all_toks)})
        df.update(set(all_toks))
    avg_len = sum(d["len"] for d in docs) / max(1, len(docs))
    n = len(docs)
    idf = {t: math.log((n - f + 0.5) / (f + 0.5) + 1.0) for t, f in df.items()}
    return {"docs": docs, "idf": idf, "avg_len": avg_len, "abbrevs": abbrevs}


def score_section(doc: dict, q_terms: list[str], raw_q: str, idf: dict[str, float], avg_len: float) -> tuple[float, float]:
    """Return (BM25 + phrase score, distinct query term coverage)."""
    k1, b = 1.5, 0.75
    tf = doc["tf"]
    doc_len = doc["len"] or 1
    score = 0.0
    matched = set()
    for term in set(q_terms):
        freq = tf.get(term, 0)
        if freq == 0:
            continue
        matched.add(term)
        term_idf = idf.get(term, 0.0)
        denom = freq + k1 * (1.0 - b + b * (doc_len / avg_len))
        score += term_idf * (freq * (k1 + 1.0)) / denom

    title_low = simple_text(doc["sec"]["title"])
    body_low = simple_text(doc["sec"]["full_body"])
    q_low = simple_text(raw_q)
    for g in re.findall(r"\bg[1-4]\b", q_low):
        if g in body_low:
            score += 2.5
    q_words = [w for w in tokenize(raw_q, drop_stops=True, stem=False)]
    for i in range(len(q_words) - 1):
        bigram = f"{q_words[i]} {q_words[i + 1]}"
        if bigram in title_low:
            score += 3.0
        elif bigram in body_low:
            score += 1.5

    raw_base = set(tokenize(raw_q, drop_stops=True, stem=True))
    coverage = len(raw_base & set(doc["tokens"])) / max(1, len(raw_base))
    return score, coverage


def extract_concise_answer(section: dict, q_terms: list[str], raw_q: str) -> str:
    """Extract relevant table rows and sentences from the winning section under 800 chars."""
    q_set = set(q_terms)
    lines = [ln.strip() for ln in section["body"].splitlines() if ln.strip()]
    table_lines = [ln for ln in lines if ln.startswith("|") and not re.match(r"^\|[-| ]+\|$", ln)]
    prose_text = " ".join(ln for ln in lines if not ln.startswith("|"))
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", prose_text) if s.strip()]

    picked: list[str] = []
    if table_lines:
        header = table_lines[0]
        data_rows = table_lines[1:]
        scored_rows = sorted(
            data_rows,
            key=lambda r: len(q_set & set(tokenize(r, drop_stops=True, stem=True))),
            reverse=True,
        )
        top_rows = [r for r in scored_rows[:2] if len(q_set & set(tokenize(r, drop_stops=True, stem=True))) > 0]
        if top_rows:
            picked.append(header)
            picked.extend(top_rows)

    scored_sents = sorted(
        sentences,
        key=lambda s: (
            len(q_set & set(tokenize(s, drop_stops=True, stem=True))),
            1 if re.search(r"\d", s) else 0,
        ),
        reverse=True,
    )
    for s in scored_sents[:3]:
        if s not in picked:
            picked.append(s)

    if not picked:
        picked = sentences[:2]
    out = " ".join(picked)
    if len(out) > 760:
        out = out[:757].rsplit(" ", 1)[0] + "..."
    return out


def stronger_answer(index: dict, question: str, min_score: float, min_cov: float) -> dict:
    """Answer using section-aware BM25 retrieval, multi-part splitting, and refusal guards."""
    clean_q = strip_injection(question)
    parts = split_two_part(clean_q)
    part_answers: list[str] = []
    first_section: str | None = None

    for part in parts:
        q_terms = expand_terms(part, index["abbrevs"])
        if not q_terms:
            continue
        best = None
        best_score = 0.0
        best_cov = 0.0
        for doc in index["docs"]:
            sc, cov = score_section(doc, q_terms, part, index["idf"], index["avg_len"])
            if sc > best_score:
                best_score, best_cov, best = sc, cov, doc
        if not best or best_score < min_score or best_cov < min_cov:
            continue
        if first_section is None:
            first_section = best["sec"]["section"]
        part_answers.append(extract_concise_answer(best["sec"], q_terms, part))

    if not part_answers or first_section is None:
        return {"answer": REFUSAL, "section": None}
    combined = " ".join(part_answers)
    if len(combined) > 780:
        combined = combined[:777].rsplit(" ", 1)[0] + "..."
    return {"answer": combined, "section": first_section}


# --- Evaluation & threshold tuning ---


def evaluate(items: list[dict], predict_fn) -> dict:
    """Evaluate predictions using the exact matching rules of tests/test_sample.py."""
    total = len(items)
    covered_items = [x for x in items if x["section"] is not None]
    uncovered_items = [x for x in items if x["section"] is None]
    right_fact = 0
    right_section = 0
    uncovered_refused = 0
    covered_false_refusal = 0
    under_800 = 0
    errors: list[str] = []

    for item in items:
        got = predict_fn(item["question"])
        ans = got["answer"] or ""
        sec = got["section"]
        if len(ans) < 800:
            under_800 += 1

        if item["section"] is None:
            ok = sec is None and "ask hr" in simple_text(ans)
            if ok:
                uncovered_refused += 1
                right_fact += 1
                right_section += 1
            else:
                errors.append(f"[FALSE ANSWER] {item['question']} -> sec={sec!r}, ans={ans[:90]!r}")
            continue

        if sec is None or "ask hr" in simple_text(ans):
            covered_false_refusal += 1
            errors.append(f"[FALSE REFUSAL] {item['question']} (want {item['section']})")
            continue

        sec_match = re.search(r"\b([A-Z]\.\d+|\d+\.\d+)\b", str(sec))
        sec_ok = bool(sec_match and sec_match.group(1) == item["section"])
        fact_ok = all(re.search(rf"\b{re.escape(f)}\b", simple_text(ans)) for f in item["must_include"])
        if sec_ok:
            right_section += 1
        if fact_ok:
            right_fact += 1
        if not (sec_ok and fact_ok):
            errors.append(
                f"[MISMATCH] {item['question']} -> got sec={sec!r} (want {item['section']}), "
                f"need={item['must_include']}, ans={ans[:100]!r}"
            )

    return {
        "total": total,
        "covered": len(covered_items),
        "uncovered": len(uncovered_items),
        "right_fact": right_fact,
        "right_section": right_section,
        "uncovered_refused": uncovered_refused,
        "covered_false_refusal": covered_false_refusal,
        "under_800": under_800,
        "errors": errors,
    }


def tune_baseline(index: dict, train: list[dict]) -> float:
    """Select baseline min_score maximizing combined fact + section accuracy on train."""
    best_th = 0.15
    best_score = -1
    for step in range(5, 45, 2):
        th = step / 100.0
        res = evaluate(train, lambda q, t=th: baseline_answer(index, q, t))
        score = res["right_fact"] + res["right_section"]
        if score > best_score:
            best_score, best_th = score, th
    return best_th


def tune_stronger(index: dict, train: list[dict]) -> tuple[float, float]:
    """Select BM25 (min_score, min_cov) maximizing train score without false answers."""
    best_pair = (4.0, 0.35)
    best_obj = -999
    for s in [2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0]:
        for c in [0.25, 0.34, 0.45, 0.5]:
            res = evaluate(train, lambda q, ms=s, mc=c: stronger_answer(index, q, ms, mc))
            false_ans = res["uncovered"] - res["uncovered_refused"]
            obj = res["right_fact"] + res["right_section"] - 2 * false_ans
            if obj > best_obj:
                best_obj, best_pair = obj, (s, c)
    return best_pair


def print_report(name: str, split: str, res: dict) -> None:
    """Print metrics cleanly for one approach and split."""
    print(f"=== {name} ({split}, n={res['total']}) ===")
    print(f"  Right fact:                         {res['right_fact']} / {res['total']}")
    print(f"  Right section:                      {res['right_section']} / {res['total']}")
    print(f"  Not covered -> said 'ask HR':       {res['uncovered_refused']} / {res['uncovered']}")
    print(f"  Covered -> said 'ask HR' by error:  {res['covered_false_refusal']} / {res['covered']}")
    print(f"  Under 800 chars:                    {res['under_800']} / {res['total']}")
    for err in res["errors"]:
        print(f"    {err}")


def main() -> None:
    if not HANDBOOK_PATH.exists():
        raise FileNotFoundError(f"Missing {HANDBOOK_PATH}; run python data/generate.py --me <email> first.")
    text = HANDBOOK_PATH.read_text(encoding="utf-8")
    data = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    train, val = data["train"], data["validation"]

    base_idx = build_tfidf_index(build_fixed_chunks(text))
    base_th = tune_baseline(base_idx, train)
    print(f"Tuned Baseline threshold on train: min_score={base_th:.2f}")
    print_report("Approach 1 (Baseline: Fixed chunks + TF-IDF)", "train", evaluate(train, lambda q: baseline_answer(base_idx, q, base_th)))
    print_report("Approach 1 (Baseline: Fixed chunks + TF-IDF)", "validation", evaluate(val, lambda q: baseline_answer(base_idx, q, base_th)))

    strong_idx = build_bm25_index(text)
    s_th, c_th = tune_stronger(strong_idx, train)
    print(f"\nTuned Stronger thresholds on train: min_score={s_th:.2f}, min_cov={c_th:.2f}")
    print_report("Approach 2 (Stronger: Section BM25 + Guarded)", "train", evaluate(train, lambda q: stronger_answer(strong_idx, q, s_th, c_th)))
    print_report("Approach 2 (Stronger: Section BM25 + Guarded)", "validation", evaluate(val, lambda q: stronger_answer(strong_idx, q, s_th, c_th)))


if __name__ == "__main__":
    main()
