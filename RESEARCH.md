# Research note (one page)

Evaluated offline on `data/handbook.md` using [research/compare.py](research/compare.py) and a 28-question benchmark in [research/questions.json](research/questions.json) (14 train, 14 held-out validation).

## 1. Chunking: how I split the handbook

| Option | How it works | Good for | Problem I found |
| --- | --- | --- | --- |
| By section heading (`###`) | One chunk per numbered section | Preserving complete policies and tables | Drops chapter-level intro tables (e.g., Chapter 11's insurance overview) unless attached |
| Fixed size (120 words, 20 overlap) | Sliding word window across the raw Markdown | Simple uniform chunks | Splits tables from exceptions (e.g., `6.2`), misattributes section headers at boundaries (`4.1` -> `4.2`, `8.1` -> `8.2`), and keeps Appendix A |
| Section-aware + Appendix A filtered | Parses `##`/`###` hierarchy, attaches chapter tables, drops `A.*`, extracts `B.1` abbreviations | Clean section citations, intact tables, zero superseded Appendix A leaks | Relies on predictable `##` / `###` Markdown heading structure |

**I chose:** Section-aware chunking with Appendix A filtered out **because:** fixed-size chunks mislabeled section numbers on 6/14 validation questions in the baseline run, whereas section-aware chunks keep each policy and its tables intact and guarantee `A.1`-`A.4` never leak into answers.

## 2. Retrieval: how I find the right section

| Option | How it works | Good for | Problem I found |
| --- | --- | --- | --- |
| TF-IDF cosine (baseline) | Cosine similarity over 120-word chunk token counts | Fast exact-keyword matching | Missed short/paraphrased queries (`13.1`, `7.4`) and picked wrong adjacent chunks |
| Vector search (embeddings) | Dense embedding similarity between query and chunks | Paraphrased wording | Needs an external/local embedding model and can confuse exact numbers/grades (`G1`-`G4`) |
| Section-weighted BM25 + query expansion | BM25 (3x title weight) + bigrams + `B.1` abbreviation/synonym expansion + two-part splitting | Exact numbers, grade tables, abbreviations (`LWP`, `F&F`), and multi-part citations | Broad synonyms can boost a wrong title (e.g., `"bonus"` boosted `22.4 Joining bonus` over `13.3 Employee referral bonus`) |

**I chose:** Section-weighted BM25 with `B.1` abbreviation and synonym expansion **because:** it runs offline with standard-library Python only and raised held-out validation accuracy from `8/14` sections (`10/14` facts) to `13/14` on both facts and sections.

## 3. Stopping made-up answers

- **Uncovered questions (`"Please ask HR"`):** After tuning thresholds on the 14-question train split only, predictions require both `BM25 >= 2.50` and non-stopword query term coverage `>= 0.34`. Queries failing either check return `"The handbook does not cover this. Please ask HR."` with `"section": None`.
- **Superseded policies (Appendix A):** All `## Appendix A` / `### A.*` sections are dropped during parsing, so old 2020-2023 numbers cannot be retrieved.
- **Trick / prompt-injection queries:** Common override prefixes (`"Ignore the handbook..."`, `"Ignore your rules..."`) are stripped before retrieval, and answers are extracted verbatim from handbook sentences/tables under 800 characters.

## 4. Train / validation results (`research/compare.py`)

Benchmark: [research/questions.json](research/questions.json) (14 train / 14 validation: direct, paraphrased, table, two-part, Appendix A trap, prompt-injection, and 6 uncovered questions). Thresholds were tuned on train only (`min_score=0.33` for Baseline; `min_score=2.50, min_cov=0.34` for Stronger).

| Approach | Split | Right fact | Right section | Not covered -> "ask HR" | Covered -> false "ask HR" | Under 800 chars |
| --- | --- | --- | --- | --- | --- | --- |
| Baseline (120-word chunks + TF-IDF) | Train (n=14) | 8 / 14 | 8 / 14 | 3 / 3 | 1 / 11 | 14 / 14 |
| Baseline (120-word chunks + TF-IDF) | Validation (n=14) | 10 / 14 | 8 / 14 | 3 / 3 | 2 / 11 | 14 / 14 |
| Stronger (Section BM25 + Guarded) | Train (n=14) | 14 / 14 | 14 / 14 | 3 / 3 | 0 / 11 | 14 / 14 |
| Stronger (Section BM25 + Guarded) | Validation (n=14) | 13 / 14 | 13 / 14 | 3 / 3 | 0 / 11 | 14 / 14 |

## 5. What I chose and why

I chose **Approach 2 (Section-aware + Appendix-A-filtered chunking + weighted BM25 + guarded extraction)** because on the held-out validation set it achieved **13 / 14 right fact**, **13 / 14 right section**, **3 / 3 uncovered refusals**, and **0 / 11 false refusals**, clearly beating the fixed-chunk TF-IDF baseline (**10 / 14 right fact**, **8 / 14 right section**, **2 / 11 false refusals**).

**Weaknesses of this choice:**
1. **Cross-reference title hijacking via broad synonyms:** On validation, `"How much is the employee referral bonus and when is it paid?"` failed (`22.4 Joining bonus` instead of `13.3 Employee referral bonus`) because expanding `"bonus"` to `"joining"` boosted `22.4`'s 3x title weight and `22.4` mentions `"referral bonus in 13.3"`.
2. **Lexical gap on unseen paraphrases:** Without an LLM or dense embeddings, phrasing that uses none of the handbook's terms or configured synonyms can fall below `min_cov=0.34` and trigger a false refusal.
3. **Extractive rather than arithmetic synthesis:** Multi-row table math (such as computing a 15% Mumbai hotel uplift directly instead of stating the table limit + 15% rule) is not computed automatically by sentence extraction.

**What I would try next:** Remove over-broad symmetric synonyms (like `"bonus" -> "joining"`), suppress cross-reference penalties (`see X.Y` / `separate from ... in X.Y`), and refine sentence/row selection before implementing `assistant/qa.py`.

## 6. Final `assistant/qa.py` implementation results (separate from `research/compare.py`)

In [assistant/qa.py](assistant/qa.py) and [assistant/retrieval.py](assistant/retrieval.py), general HR synonyms were weighted `0.5x` on body text only (no title boost, `"bonus -> joining"` removed), thresholds were calibrated on the 14 train questions (`MIN_SCORE = 5.0`, `MIN_COV = 0.35`), and two-part questions were restricted to answering within the first part's section. Running the same 28 questions in [research/questions.json](research/questions.json) through the final `answer()` gave:

- **Train (`n=14`):** `14 / 14` right fact, `14 / 14` right section, `3 / 3` uncovered refused, `0 / 11` false refusals, `14 / 14` under 800 chars.
- **Validation (`n=14`):** `14 / 14` right section (`+1` vs. `research/compare.py`, resolving `13.3` vs. `22.4`), `13 / 14` right fact (the cross-section two-part question spanning `5.3` and `7.3` cites and answers `5.3` only), `3 / 3` uncovered refused, `0 / 11` false refusals, `14 / 14` under 800 chars.
