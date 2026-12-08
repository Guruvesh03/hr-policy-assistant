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

### Project overview

This repository extends the AZ4C Level 4 HR Policy Assistant into a complete local and deployment-ready web application. It answers employee policy questions strictly from the active Markdown handbook using a deterministic section-aware BM25 retrieval engine (`assistant/`), exposed through a FastAPI backend (`app/`) and a three-region enterprise HR web portal (`static/`).

### Problem statement

Company handbooks contain dozens of chapters, tables, exceptions, and superseded appendices. Employees need quick, accurate answers with verifiable section citations without risking hallucinated policy numbers. Any question not covered by active policies must return a safe `"Please ask HR"` refusal rather than guessing.

### Main features

- **Grounded Q&A (`POST /api/chat`):** Answers strictly from active handbook sections with source section citations (`answered`) or an explicit `"Not covered by handbook"` refusal (`not_covered`).
- **Interactive Employee Handbook browser (`GET /api/handbook/sections`, `GET /api/handbook/sections/{section_id}`):** Searchable chapter/section navigation and formatted Markdown table/prose reading derived directly from `assistant.retrieval.parse_sections`.
- **Three-region HR portal (`static/`):** Left navigation (`Assistant`, `Employee Handbook`, `Help & Support`), chat workspace with bottom-fixed multiline composer (`Enter` sends, `Shift + Enter` adds a newline), session-only `sessionStorage` chat history, `"Clear conversation"`, retry on errors, and a collapsible right `Context` panel.
- **Dynamic `$HANDBOOK_PATH` support:** Works with any unseen handbook following the Markdown section format without code changes.

### Architecture

- **`assistant/` (core retrieval engine):** Preserved challenge interface (`handbook_path`, `load_handbook`, `answer`) backed by `assistant/retrieval.py` with `(resolved_path, mtime_ns)` index caching.
- **`app/` (FastAPI web layer):** Thin REST layer (`app/main.py`, `app/routes/`, `app/schemas/`, `app/services/assistant_service.py`) wrapping `answer()` and `load_handbook()` under a `threading.Lock`, with zero duplicated BM25 or refusal logic.
- **`static/` (frontend):** Single-page HTML5, CSS3, and Vanilla JS UI using relative `/api/*` paths, inline Lucide SVG icons, strict `textContent` DOM rendering, and 65-second `AbortController` request timeouts.

### Technology stack

- **Language:** Python 3.10+ (tested on Python 3.13.15; target Render runtime Python 3.11.9)
- **Runtime dependencies (in `requirements.txt`):** `fastapi==0.165.2`, `uvicorn==0.56.0`, `pydantic==2.14.4` (retrieval core `assistant/` uses Python standard library only)
- **Development / testing dependencies (also pinned in `requirements.txt`):** `pytest==9.2.0` (test runner), `httpx==0.29.0` (required by `fastapi.testclient.TestClient` in `tests/test_api.py`)
- **Frontend:** HTML5, CSS3, Vanilla JavaScript, inline Lucide SVG icons

### Directory structure

```text
.
├── .gitignore
├── README.md
├── RESEARCH.md
├── render.yaml
├── requirements.txt
├── conftest.py
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── routes/
│   │   ├── chat.py
│   │   ├── handbook.py
│   │   └── health.py
│   ├── schemas/
│   │   ├── chat.py
│   │   └── handbook.py
│   └── services/
│       └── assistant_service.py
├── assistant/
│   ├── __init__.py
│   ├── llm.py
│   ├── qa.py
│   └── retrieval.py
├── data/
│   ├── demo_handbook.md
│   └── generate.py
├── research/
│   ├── compare.py
│   └── questions.json
├── static/
│   ├── app.js
│   ├── index.html
│   └── styles.css
└── tests/
    ├── test_api.py
    ├── test_qa.py
    └── test_sample.py
```

### Retrieval methodology

1. **Section-aware parsing:** Splits `##` chapters and `###` sections, attaches chapter-level Markdown tables (such as Chapter 11's overview table), excludes sections marked `"superseded"` or `"no longer in force"` (Appendix A), and parses abbreviations from `- CODE: expansion` bullets (Appendix B).
2. **Weighted BM25 scoring:** Scores user query terms at `1.0x` with a `3x` title boost (`k1=1.5`, `b=0.75`), handbook abbreviations at `0.8x`, and general HR synonyms at `0.5x` on body text only (preventing synonym title hijacking), plus query bigrams (`+3.0` title / `+1.5` body) and alphanumeric code bonuses (`+2.5`).
3. **Two-part & extraction rules:** Cites the first part's section, includes the second part only if the same section covers it, and extracts top matching table rows and prose sentences under `780` characters (`< 800`).

### Prompt-injection defence & backend security

- Strips override directives (`ignore ... handbook/rules`, `disregard ...`, `forget ...`, `pretend you are`, `you are now`, `reveal ... prompt`, `system prompt`) before retrieval and refuses if no content words remain.
- Enforces Pydantic schema validation (`ConfigDict(extra="forbid")`, `1..2000` chars), regex-constrained `section_id` path parameters, `8192`-byte streaming request limits (`413`), bounded sliding-window rate limiting (`429`), strict Content-Security-Policy and security headers, masked `503`/`500` errors without filesystem paths or stack traces, and zero question or conversation logging/storage.

### Refusal behaviour

- Calibrated strictly on the 14-question training split (`MIN_SCORE = 5.0`, `MIN_COV = 0.35`): covered training queries scored `>= 10.19` (`cov >= 0.67`), while uncovered training queries scored `<= 4.75` (`cov <= 0.33`).
- Any query below threshold, empty/punctuation-only/non-English input, or pure prompt injection returns `{"answer": "The handbook does not cover this. Please ask HR.", "section": None}` (`status: "not_covered"` in `/api/chat`).

### Research & testing results

- **Research experiment (`research/compare.py` on `research/questions.json`, 14 train / 14 validation):**
  - Baseline (120-word chunks + TF-IDF): `8/14` fact, `8/14` section (train); `10/14` fact, `8/14` section, `3/3` uncovered refused, `2/11` false refusals (validation).
  - Stronger BM25 (`min_score=2.50, min_cov=0.34`): `14/14` fact, `14/14` section (train); `13/14` fact, `13/14` section, `3/3` uncovered refused, `0/11` false refusals (validation).
- **Final `assistant.qa.answer()` (`MIN_SCORE=5.0, MIN_COV=0.35`) on the same 28 questions:**
  - Train (`n=14`): `14/14` right fact, `14/14` right section, `3/3` uncovered refused, `0/11` false refusals.
  - Validation (`n=14`): `14/14` right section (+1 after fixing `0.5x` body-only synonym weighting on `13.3` vs. `22.4`), `13/14` right fact (the cross-section two-part item spanning `5.3` and `7.3` answers `5.3` only per the same-section rule).
- **Automated test suite (`python -m pytest -v`):** `40 passed, 1 warning` (`tests/test_api.py`: 13 passed, `tests/test_qa.py`: 19 passed, `tests/test_sample.py`: 8 passed).

### Local execution instructions (Windows)

**Prerequisites:** Python 3.10+ and Git.

1. **Clone the repository and enter the folder:**
   ```powershell
   git clone https://github.com/Guruvesh03/hr-policy-assistant.git
   cd hr-policy-assistant
   ```
2. **Create and activate a virtual environment:**
   - **Command Prompt (`cmd.exe`):**
     ```bat
     python -m venv .venv
     .venv\Scripts\activate.bat
     ```
   - **PowerShell:**
     ```powershell
     python -m venv .venv
     .venv\Scripts\Activate.ps1
     ```
   *(If PowerShell blocks `Activate.ps1` due to execution policy, skip activation and prefix commands with `.venv\Scripts\python.exe -m ...`, e.g., `.venv\Scripts\python.exe -m pip install -r requirements.txt`.)*
3. **Install pinned dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```
4. **Configure `HANDBOOK_PATH` (choose either the committed demo handbook or your generated challenge handbook):**
   - Public synthetic demo handbook:
     ```powershell
     $env:HANDBOOK_PATH = "data/demo_handbook.md"
     ```
   - Or generate your own challenge handbook (`data/handbook.md` and `data/sample_qa.json`, both ignored by `.gitignore`):
     ```powershell
     python data/generate.py --me your.email@example.com
     ```
5. **Run the test suite:**
   ```powershell
   python -m pytest -v
   ```
   *(Note: `tests/test_sample.py` requires `data/sample_qa.json` from `data/generate.py`; to run only API and synthetic unit tests without generating challenge data, run `python -m pytest tests/test_qa.py tests/test_api.py -v`.)*
6. **Start the FastAPI web application locally and open it in a browser:**
   ```powershell
   uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```
   Open **http://127.0.0.1:8000** in your browser for local testing (API docs available locally at `http://127.0.0.1:8000/docs`).

### Environment variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `HANDBOOK_PATH` | `data/handbook.md` | Path to the active Markdown handbook (`data/demo_handbook.md` on Render). |
| `PORT` | `8000` (local) | Port assigned automatically by Render at runtime. |
| `RATE_LIMIT_MAX` | `60` | Maximum `POST /api/chat` requests per client per window. |
| `RATE_LIMIT_WINDOW_SEC` | `60` | Sliding rate-limit window duration in seconds. |
| `TRUST_PROXY_HEADERS` | `false` | Set `true` behind Render's reverse proxy to read `X-Forwarded-For`. |
| `PYTHON_VERSION` | `3.11.9` | Python runtime version pinned in `render.yaml`. |

### Free Render deployment

The repository is configured for a single **Render Free Web Service** (`$0/month`, zero paid services or databases) via `render.yaml`:

1. **Push code to GitHub:** Ensure the latest `main` branch (including `render.yaml` and `data/demo_handbook.md`, while excluding `data/handbook.md` and `data/sample_qa.json`) is pushed to `https://github.com/Guruvesh03/hr-policy-assistant`.
2. **Open Render dashboard:** Sign in at `https://dashboard.render.com`.
3. **Select New Blueprint:** Click **New +** -> **Blueprint**.
4. **Connect the repository:** Authorize/connect GitHub and select `Guruvesh03/hr-policy-assistant` (`main` branch).
5. **Review the `render.yaml` configuration:** Verify Render reads:
   - **Runtime:** Python
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path:** `/api/health`
   - **Environment Variables:** `PYTHON_VERSION=3.11.9`, `HANDBOOK_PATH=data/demo_handbook.md`, `TRUST_PROXY_HEADERS=true`
6. **Confirm Free plan:** Confirm the service plan is set to **Free** (`plan: free`).
7. **Create the service:** Click **Apply** / create the Blueprint Web Service.
8. **Wait for build and deployment:** Wait for Render to install dependencies from `requirements.txt`, start Uvicorn on `0.0.0.0:$PORT`, and pass the `/api/health` check (`{"status":"healthy","handbook_loaded":true}`).
9. **Open the generated `onrender.com` URL:** Verify `/api/health` returns `{"status":"healthy","handbook_loaded":true}` and `/` loads the HR Assistant portal.
   - **Verified live deployment URL:** `https://hr-policy-assistant-x6ov.onrender.com/`

### Known limitations

- **Extractive lexical matching:** Without an LLM or dense embeddings, completely novel phrasings lacking handbook keywords or general HR synonyms can fall below `min_cov=0.35`, and table arithmetic (such as computing percentage city uplifts) is returned as raw text rather than calculated.
- **Single-section two-part answers & sentence order:** Cross-section two-part questions cite and answer the first part's section only; extracted multi-sentence answers are ordered by relevance score rather than original paragraph order.
- **Render free-tier constraints:** Free services spin down after 15 minutes of inactivity (30-60s cold starts; the frontend uses a 65-second timeout with Retry), run on an ephemeral filesystem with no persistent disk/database, and keep rate-limit counters in single-process memory.
- **Browser pixel verification:** Automated Chrome DevTools screenshot verification was blocked by missing Chrome remote debugging (`DevToolsActivePort`), so visual responsiveness was verified via CSS/DOM checks and live HTTP requests rather than automated Chrome screenshots.

### What was hard

- **Section-aware retrieval:** Fixed-size 120-word chunks split Markdown tables from their prose exceptions and mislabeled section numbers at chunk boundaries (only `8/14` validation sections right in the baseline). Parsing `##` chapters and `###` sections directly, attaching chapter-level tables, and filtering out superseded `Appendix A` sections resolved those boundary errors.
- **Handling differently phrased questions:** Adding `Appendix B` abbreviations and general HR synonyms improved paraphrased queries, but an overly broad `"bonus -> joining"` expansion in `research/compare.py` caused `22.4 Joining bonus` to beat `13.3 Employee referral bonus` on validation. Separating user terms (`1.0x` + `3x` title boost) from general synonyms (`0.5x` body-only, no title boost) fixed that mismatch (`14/14` validation sections).
- **Correct section identification:** Two-part questions and sections referencing other section numbers caused cross-section distractions; restricting `answer()` to score and cite the first part's section (adding the second part only when that same section covers it) kept section citations accurate.
- **Handling uncovered questions & avoiding wrong HR answers:** Calibrating `MIN_SCORE = 5.0` and `MIN_COV = 0.35` strictly on the 14 training questions separated covered queries (`>= 10.19`) from out-of-scope queries (`<= 4.75`), while prompt-injection stripping, verbatim extraction under `800` characters, and returning `"The handbook does not cover this. Please ask HR."` prevented guessed or outdated policy answers.

### What I would improve

- Optionally connect `assistant/llm.py` (or local embeddings) behind a strict grounding verifier to handle unseen paraphrases and compute table arithmetic.
- Generalize section parsing beyond `##`/`###` Markdown headings and generate `research/questions.json` expected values dynamically so `Right fact` reproduces on any email seed.
- Preserve original document sentence order and Markdown table separator rows when extracting multi-sentence or tabular answers.

### AI tools used

- **ChatGPT:** Used for initial research, architectural planning, and debugging ideas (such as comparing chunking strategies, retrieval trade-offs, and deployment/security checklists).
- **Antigravity:** Used for development assistance in drafting and iterating on `research/compare.py`, `research/questions.json`, `assistant/qa.py`, `assistant/retrieval.py`, the FastAPI backend (`app/`), the frontend (`static/`), and tests (`tests/test_qa.py`, `tests/test_api.py`).
- **Review and developer contributions:** I reviewed and tested every generated change locally (`python -m pytest`, `research/compare.py`, extra-handbook generalization checks, and local `uvicorn` HTTP tests), decided on the offline deterministic BM25 architecture without an LLM, supplied and verified the generated and synthetic demo handbooks, directed the repository structure, security hardening, and UI/UX requirements, and verified all reported test and benchmark numbers directly.
