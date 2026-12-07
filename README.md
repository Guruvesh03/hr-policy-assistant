# AZ4C Campus Assignment, Level 4: HR policy assistant

Welcome. This is the level 4 problem in AZ4C's campus drive. It should take **about 15 to 20 hours**, and you have
**4 days** to submit it. You only need free tools: Python 3.10 or newer, Git and a GitHub account. A free local
model (Ollama) is optional.

Level 4 is hard on purpose. **An unfinished solution with clear reasoning can score more than a finished level 1.**
If you run out of time, stop, and write down what works, what doesn't, and what you would do next.

> **Keep the `assistant` folder and its function names as they are.** Our hidden tests run your code through
> them, so a renamed or moved folder can't be graded. Add your own files and modules around them. We grade
> one problem: if you started another level first, delete that level's folder before you hand in.

## The business problem

Tarangini Softworks (a made-up company) has 1,200 employees and a long employee handbook: 25 chapters, over 100
numbered sections, tables and appendices. Every day HR answers
the same questions: "How many leaves do I have?", "Can I work from home on Friday?", "What is the hotel limit in
Pune?". The answers are all in the handbook, but nobody reads it.

HR wants an assistant that:

1. answers **only from the handbook**, never from general knowledge;
2. says **which section** the answer comes from (for example "4.2 Earned leave"), so people can check it;
3. replies **"Please ask HR"** when the handbook doesn't cover the question, instead of guessing.

A wrong answer here is worse than no answer: an employee who is told the wrong notice period can lose money.

## Get started

```bash
python data/generate.py --me your.email@example.com   # use the email your invitation was sent to
pip install -r requirements.txt
python -m pytest            # the sample tests: they fail until you write your code
```

`generate.py` makes **your own** `data/handbook.md` and `data/sample_qa.json`. Every student's handbook has
different numbers, so please use the email your invitation was sent to.

Read the handbook before you write code. Look for the tricky parts: an old policy replaced by a new one, exceptions,
tables, sections that look alike, worked examples.

## Step 1: research first (RESEARCH.md)

Before you build, find out how this is usually done, and fill in `RESEARCH.md` (one page). Compare at least:

- **Chunking:** how to split a long document (by heading, by fixed size, with overlap...). What goes wrong with each?
- **Retrieval:** keyword search (for example BM25), vector search (embeddings), and hybrid (both). Which fits a
  handbook full of numbers and section names?
- **Stopping made-up answers:** how does your assistant know when the handbook doesn't answer the question?
- **Your test set:** write **at least 20 questions** with the right answer and section (include some the handbook
  does not cover, and some phrased differently from the handbook). Report your own accuracy on them.

## Step 2: build the assistant

Write `answer(question)` in `assistant/qa.py`. Its docstring is the contract:

```python
answer("How many earned leaves do I get?")
# {"answer": "You get 18 days of earned leave a year.", "section": "4.2 Earned leave"}

answer("Does the company pay for my gym?")
# {"answer": "The handbook does not cover this. Please ask HR.", "section": None}
```

You choose the method. Some options:

- **No model:** keyword retrieval plus rules to pull out the right sentence. Free, fast, and you can explain every
  answer.
- **With a model:** retrieve the right sections, then ask a model to answer from them only. `assistant/llm.py` calls
  any OpenAI-compatible endpoint (Ollama on your laptop is free; Azure for Students also works). Read its docstring.

You may use any library (list it in `requirements.txt`). Two rules:

- Always read the handbook with `load_handbook()`: we test on a handbook you have not seen (same sections, different
  numbers), so answers typed into your code will be wrong.
- We test with **our own model settings** (`LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`), so don't hard-code yours, and
  never commit an API key.

## Deliverables

1. A **public GitHub repository** with your code, your own tests in `tests/`, and this README with your notes below.
2. `RESEARCH.md`, filled in.
3. A **video of at most 5 minutes** (screen and voice): run your assistant on a few questions, including one it
   should refuse, and explain one design choice in your own words. Upload it unlisted to YouTube, Loom or Google
   Drive.

## How we score (100 points, plus a level 4 bonus of 15)

| Part | Points |
| --- | --- |
| Hidden tests: 30 questions on a handbook you haven't seen (right fact, right section, "ask HR" when it isn't there) | 50 |
| RESEARCH.md: what you compared, what you chose and why, your accuracy on your own test set | 15 |
| Video | 15 |
| Code quality | 10 |
| Your own tests | 5 |
| README notes and an honest AI-use note | 5 |

In the hidden tests, **a made-up answer to a question the handbook doesn't cover costs you points**; "Please ask HR"
does not. Some questions are phrased differently from the handbook, some have two parts, and some try to trick the
assistant.

## Rules

- Your own work. AI tools (ChatGPT, Copilot, others) are allowed: say how you used them in your notes. Be honest: it
  counts, and you must be able to explain your code in the video.
- Don't edit the generated data files. Don't commit API keys.

## Submit

Push your work to a public GitHub repository, then use the submit link in your invitation email to send us the
repository link and the video link before the deadline.

## Your notes

### Local installation

```bash
python -m venv .venv
.venv\Scripts\activate      # On macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

### Local execution

Generate your challenge handbook (kept out of Git) or run against the public synthetic demo handbook:

```bash
python data/generate.py --me your.email@example.com
python research/compare.py
python -c "from assistant import answer; print(answer('How many casual leaves do I get in a year?'))"
```

Start the FastAPI web app locally (serves both the UI and API):

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Or run with the public demo handbook:

```bash
HANDBOOK_PATH=data/demo_handbook.md uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Environment variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `HANDBOOK_PATH` | `data/handbook.md` | Path to the active Markdown handbook (`data/demo_handbook.md` on Render). |
| `PORT` | `8000` (local) | Port assigned automatically by Render at runtime. |
| `RATE_LIMIT_MAX` | `60` | Maximum `POST /api/chat` requests per client per window. |
| `RATE_LIMIT_WINDOW_SEC` | `60` | Sliding rate-limit window duration in seconds. |
| `TRUST_PROXY_HEADERS` | `false` | Set `true` behind Render's reverse proxy to read `X-Forwarded-For`. |
| `PYTHON_VERSION` | `3.11.9` | Python runtime version pinned in `render.yaml`. |

### Testing instructions

```bash
python -m pytest -v
```

- `tests/test_sample.py`: 8 starter tests against `data/sample_qa.json` (run `data/generate.py` first).
- `tests/test_qa.py`: 19 isolated assistant tests using temporary synthetic handbooks.
- `tests/test_api.py`: 13 FastAPI, security, handbook section, and frontend wiring tests.

### Free Render deployment

Configured in `render.yaml` as a single **Free** Python Web Service (`0` paid services, `0` databases):

- **Runtime:** Python (`PYTHON_VERSION=3.11.9`)
- **Plan:** Free
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Health Check Path:** `/api/health`
- **Environment Variables:** `HANDBOOK_PATH=data/demo_handbook.md`, `TRUST_PROXY_HEADERS=true`

### Known free-tier limitations

- **Inactivity spin-down & cold starts:** Render's free web service spins down after 15 minutes of inactivity; the first request after sleep takes roughly 30-60 seconds to wake up (the UI allows a 45-second timeout and offers a Retry button).
- **Ephemeral filesystem & no persistent disk:** Do not store files at runtime; the app reads the committed synthetic `data/demo_handbook.md` directly and keeps conversations only in browser `sessionStorage`.
- **Single-worker memory & rate limiting:** Runs in a single process with an in-memory BM25 index and per-process rate-limit counter; no database is used.

### What was hard

- Fixed-size 120-word chunks split tables from their exceptions and misattributed section numbers at chunk boundaries (only 8/14 sections right on validation). I fixed this by parsing `##` and `###` sections directly, attaching chapter-level tables, and excluding superseded `Appendix A` sections.
- In `research/compare.py`, expanding `"bonus"` to `"joining"` caused `22.4 Joining bonus` (with its 3x title boost and cross-reference to `13.3`) to beat `13.3 Employee referral bonus` on validation. I fixed this in `assistant/retrieval.py` by removing over-broad synonyms and giving general synonyms `0.5x` weight on body text only with no title boost.
- Calibrating `min_score` (5.0) and `min_cov` (0.35) on the 14 train questions only took care so out-of-scope questions return `"Please ask HR"` without rejecting short covered questions.
- [FILL IN: my words]

### What I would improve

- Connect `assistant/llm.py` (or embeddings) to handle novel paraphrases that miss lexical coverage (`min_cov = 0.35`) and to compute arithmetic from tables (like city percentage uplifts) instead of returning raw text only.
- Support handbooks with different Markdown heading styles rather than assuming `##` chapters, `###` numbered sections, and `- CODE:` abbreviation lists.
- Keep extracted sentences in original document order (and keep table separator lines intact), and derive `research/questions.json` expected values dynamically so `Right fact` reproduces on any seed email.

### AI tools used

I used Antigravity to write first drafts of the research scripts (`research/compare.py`, `research/questions.json`), `assistant/qa.py` and `assistant/retrieval.py`, and the tests in `tests/test_qa.py`. I ran everything and checked the numbers myself, and the final design is deterministic BM25 retrieval without an LLM. [FILL IN: what I changed or rewrote myself]
