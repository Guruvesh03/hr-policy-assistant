# HR Policy Assistant

Web-based HR policy assistant built for the AZ4C Campus Challenge (Level 4). Employees can ask natural-language questions about company policies, read answers drawn only from the active employee handbook with section citations, or browse the handbook directly.

## Project Demo

- **Video Walkthrough:** [Watch Project Demonstration](https://youtu.be/It0XuQM8ubU)
- **Live Application:** [Open Live HR Policy Assistant](https://hr-policy-assistant-x6ov.onrender.com/) (`https://hr-policy-assistant-x6ov.onrender.com/`)

## Problem being solved

Company handbooks often span dozens of chapters, dense tables, exceptions, and outdated policies tucked into appendices. When employees ask routine questions about leave, reimbursements, or notice periods, searching manually is slow—and guessing or quoting an obsolete rule causes real policy errors.

HR needs an assistant that:

1. Answers **only from the active handbook**, never from outside assumptions.
2. Shows **which section** supports the answer so anyone can verify it.
3. Replies **"The handbook does not cover this. Please ask HR."** whenever a question is outside the handbook.

## Main features

- **Grounded policy Q&A:** Employees can ask questions in plain words and receive short, direct answers pulled verbatim from matching handbook text and tables, along with a clickable source section tag.
- **Built-in refusal and prompt safety:** Questions outside the handbook—or prompts telling the assistant to ignore instructions—return a safe HR refusal rather than a guessed policy number.
- **Interactive Employee Handbook reader:** A built-in browser lets staff switch chapters, filter section headings, and inspect formatted Markdown tables using the exact same section parser as the assistant.
- **Configurable handbook source:** Pointing `HANDBOOK_PATH` to a different Markdown file updates both the Q&A engine and the handbook viewer without code changes, while automatically hiding superseded Appendix A policies.
- **Session-only privacy:** Chat history stays in the browser tab (`sessionStorage`) and clears on tab close or via **Clear conversation**. Nothing is written to a database and user questions are never logged on the server.

## How the application works

The application keeps the original retrieval package separate from the web server and frontend:

1. **Retrieval core (`assistant/`):** Parses the active Markdown handbook into chapters and numbered sections (`##` / `###`), removes superseded Appendix A rules, reads Appendix B abbreviations, and ranks active sections using **section-aware BM25** (a keyword-ranking method that gives rare matching words and section headings higher relevance). It does **not** depend on an external large language model (LLM), so answers stay predictable, offline-capable, and free of hallucinated numbers.
2. **FastAPI web layer (`app/`):** Serves both the API routes (`/api/health`, `/api/chat`, `/api/handbook/sections`) and the static frontend from one process. Requests go through `assistant.qa.answer()` and the shared section parser under a thread lock, with payload size checks (`8 KB`), schema validation, simple per-client rate limiting, and sanitized error responses that never reveal server paths or stack traces.
3. **Frontend portal (`static/`):** Plain HTML, CSS, and JavaScript arranged in a three-region layout (navigation sidebar, main workspace, and contextual handbook panel). User input and policy text are inserted using `textContent` rather than raw HTML, and API requests use relative URLs with a 65-second `AbortController` timeout to tolerate free-tier cold starts.

## Technology used

- **Language:** Python 3.10+ (tested locally on Python `3.13.15`; configured for `3.11.9` on Render)
- **Web runtime (`requirements.txt`):** `fastapi==0.165.2`, `uvicorn==0.56.0`, `pydantic==2.14.4` (`assistant/` uses only Python's standard library)
- **Testing tools (`requirements.txt`):** `pytest==9.2.0` and `httpx==0.29.0` (required by FastAPI's `TestClient`)
- **Frontend:** HTML5, CSS3, Vanilla JavaScript
- **Hosting target:** Render Free Web Service via `render.yaml`

## Project structure

```text
.
├── .gitignore                 # Excludes data/handbook.md, data/sample_qa.json, .venv, secrets
├── README.md
├── RESEARCH.md                # Chunking, retrieval, threshold, and benchmark notes
├── render.yaml                # Render Free Web Service blueprint
├── requirements.txt           # Pinned runtime and test dependencies
├── conftest.py
├── app/                       # FastAPI server, routes, validation schemas, service wrapper
├── assistant/                 # Core section-aware BM25 engine (qa.py, retrieval.py, llm.py)
├── data/
│   ├── demo_handbook.md       # Public synthetic demo handbook used on Render
│   └── generate.py            # Generates private per-student handbook.md & sample_qa.json
├── research/
│   ├── compare.py             # Offline baseline vs. section BM25 comparison script
│   └── questions.json         # 28-question train/validation benchmark
├── static/                    # Frontend UI (index.html, styles.css, app.js)
└── tests/
    ├── test_api.py            # Backend routes, validation, security headers, and UI checks
    ├── test_qa.py             # Behavioral, table, abbreviation, and safety tests
    └── test_sample.py         # Starter test suite (reads data/sample_qa.json)
```

`data/handbook.md` and `data/sample_qa.json` are excluded by `.gitignore` so personal challenge handbooks stay private, while `data/demo_handbook.md` is a separately authored synthetic handbook safe for public deployment.

## How to run locally (Windows)

**Prerequisites:** Python 3.10+ and Git.

1. **Clone the repository and enter the directory:**
   ```powershell
   git clone https://github.com/Guruvesh03/hr-policy-assistant.git
   cd hr-policy-assistant
   ```
2. **Create and activate a virtual environment:**
   - In **Command Prompt (`cmd.exe`)**:
     ```bat
     python -m venv .venv
     .venv\Scripts\activate.bat
     ```
   - In **PowerShell**:
     ```powershell
     python -m venv .venv
     .venv\Scripts\Activate.ps1
     ```
   *(If PowerShell blocks `Activate.ps1`, skip activation and run commands with `.venv\Scripts\python.exe -m ...` instead.)*
3. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```
4. **Select a handbook via `HANDBOOK_PATH`:**
   - **Option A — Public synthetic demo handbook:**
     ```powershell
     $env:HANDBOOK_PATH = "data/demo_handbook.md"
     ```
   - **Option B — Generate your own challenge handbook:**
     ```powershell
     python data/generate.py --me your.email@example.com
     ```
     *(Writes `data/handbook.md` and `data/sample_qa.json`; when `HANDBOOK_PATH` is unset, `assistant/qa.py` defaults to `data/handbook.md`.)*
5. **Start the local web server:**
   ```powershell
   uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```
   Open `http://127.0.0.1:8000` in your browser.

### Environment variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `HANDBOOK_PATH` | `data/handbook.md` | Path to the active Markdown handbook (`data/demo_handbook.md` on Render). |
| `PORT` | `8000` (local CLI) | Listening port assigned automatically by Render at runtime. |
| `RATE_LIMIT_MAX` | `60` | Maximum `POST /api/chat` requests allowed per client within one window. |
| `RATE_LIMIT_WINDOW_SEC` | `60` | Length of the sliding rate-limit window in seconds. |
| `TRUST_PROXY_HEADERS` | `false` | Set `true` behind Render's reverse proxy to read `X-Forwarded-For`. |
| `PYTHON_VERSION` | `3.11.9` | Python version specified in `render.yaml`. |

## How to run the tests

To run the complete test suite (`41` tests across `tests/test_api.py`, `tests/test_qa.py`, and `tests/test_sample.py`) after generating `data/sample_qa.json` with `data/generate.py`:

```powershell
python -m pytest -v
```

Because `tests/test_sample.py` exits immediately if `data/sample_qa.json` does not exist yet, you can run all independent API and synthetic unit tests (`33` tests) on a fresh clone without generating challenge data:

```powershell
python -m pytest tests/test_qa.py tests/test_api.py -v
```

*(Expect one `StarletteDeprecationWarning` regarding `httpx` with `starlette.testclient`; all 41 tests pass locally with exit code `0`.)*

## Challenge requirements

This project addresses the AZ4C Level 4 requirements as follows:

- **Preserved interface:** Kept the `assistant/` package, `load_handbook()`, `handbook_path()`, and the `{"answer": ..., "section": ...}` return shape intact in [assistant/qa.py](assistant/qa.py), with `tests/test_sample.py` unchanged.
- **Handbook-only grounding:** Every answer is extracted directly from the active handbook via `load_handbook()` rather than hardcoded responses or general model knowledge.
- **Section citation and refusal:** Matched answers cite the originating section heading, while uncovered questions and stripped prompt-injection attempts return `"The handbook does not cover this. Please ask HR."` (`section: None`).
- **Generalization and independent tests:** Evaluated against both the generated challenge handbook and temporary synthetic handbooks with altered numbers in [tests/test_qa.py](tests/test_qa.py) and [tests/test_api.py](tests/test_api.py).
- **Research and demonstration:** Documented the baseline vs. BM25 study in [RESEARCH.md](RESEARCH.md) and recorded a project walkthrough video ([Watch Project Demonstration](https://youtu.be/It0XuQM8ubU)).

## Research and testing summary

Offline evaluation on a 28-question split (`14` train, `14` held-out validation in [research/questions.json](research/questions.json)) compared a fixed 120-word TF-IDF baseline against section-aware BM25:

- **TF-IDF baseline (`research/compare.py`):** `8/14` right fact and `8/14` right section on train; `10/14` right fact and `8/14` right section on validation (`3/3` uncovered refusals, `2/11` false refusals).
- **Final `assistant.qa.answer()`:** `14/14` right fact and `14/14` right section on train (`3/3` uncovered refusals, `0/11` false refusals); `14/14` right section and `13/14` right fact on validation (see [RESEARCH.md](RESEARCH.md) for the full design details, threshold differences, and remaining edge case).
- **Automated suite (`pytest -q`):** `41 passed, 1 warning` (`14` in `tests/test_api.py`, `19` in `tests/test_qa.py`, `8` in `tests/test_sample.py`).

## Known limitations

- **Lexical matching bounds:** Because there is no LLM or embedding model, a query phrased without words or synonyms present in the handbook can still fall below the coverage threshold and trigger a refusal.
- **No calculated table arithmetic:** When a question asks for an uplift or combined figure (for example, a percentage city increase over a table limit), the system quotes the relevant row and rule rather than computing the new number.
- **Single-section scope for two-part questions:** When two parts of a question live in two different chapters, `answer()` cites and answers only within the first matched section.
- **Render Free-tier trade-offs:** Free services sleep after inactivity and can take 30–60 seconds to wake up on a cold start, run on an ephemeral filesystem with no persistent database, and store rate-limit counters in single-process memory.
- **Browser DevTools automation:** Automated screenshot verification via Chrome DevTools did not run on my local machine because `DevToolsActivePort` was unavailable, though layout CSS rules and live HTTP responses were tested directly.

## What I learned / challenges faced

The hardest part early on was seeing how easily fixed-size text chunks break policy rules—splitting tables away from their exceptions and mislabeling headers near section boundaries. Switching to section-level parsing removed those boundary errors right away, but paraphrased questions introduced a new problem: expanding broad synonyms into section titles made a question about referral bonuses jump to the joining-bonus section because of its heading weight. Separating general synonyms into body-only scoring fixed that mismatch.

On the frontend, I also caught a subtle CSS bug right after deploying to Render: grey loading skeleton bars stayed visible under the handbook search bar and topics panel because `display: flex` on `.handbook-skeleton` and `.topic-skeleton` overrode the HTML `[hidden]` attribute. Adding `[hidden] { display: none !important; }` fixed both the stuck placeholders and a stray header button cleanly.

## AI tools used

- **ChatGPT:** Used to brainstorm chunking trade-offs, plan the retrieval experiments, and review security and deployment checklists.
- **Antigravity:** Used for coding assistance when drafting and iterating on `research/compare.py`, `research/questions.json`, `assistant/`, the FastAPI backend (`app/`), the web interface (`static/`), tests (`tests/test_qa.py`, `tests/test_api.py`), and documentation drafts.
- **My decisions and verification:** I chose the LLM-free deterministic BM25 design, set up the synthetic public demo handbook (`data/demo_handbook.md`) alongside the private challenge workflow, reviewed every generated file, and ran all local `pytest`, `research/compare.py`, and live Render HTTP verification checks myself.

## Deployment instructions and live application link

The repository ships with a [render.yaml](render.yaml) blueprint for a single **Render Free Web Service** (`$0/month`, no database or disk):

1. Push the `main` branch (with `render.yaml` and `data/demo_handbook.md`, excluding generated challenge files) to GitHub (`https://github.com/Guruvesh03/hr-policy-assistant`).
2. Sign in to `https://dashboard.render.com`.
3. Click **New +** -> **Blueprint**.
4. Connect GitHub and select `Guruvesh03/hr-policy-assistant` (`main`).
5. Review the settings read from `render.yaml`:
   - **Runtime:** Python (`PYTHON_VERSION=3.11.9`)
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path:** `/api/health`
   - **Environment Variables:** `HANDBOOK_PATH=data/demo_handbook.md`, `TRUST_PROXY_HEADERS=true`
6. Confirm the **Free** plan (`plan: free`).
7. Click **Apply** to create the service.
8. Wait for the build to finish and `/api/health` to return `{"status": "healthy", "handbook_loaded": true}`.
9. Open the live `.onrender.com` URL: **https://hr-policy-assistant-x6ov.onrender.com/** *(verified live over HTTPS on `/`, `/api/health`, `/api/chat`, `/api/handbook/sections`, and `/static/*`)*.
