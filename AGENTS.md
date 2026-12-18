# Repository Guidelines

## Run locally on Windows

Use Python 3.12 or newer and Node 22.12 or newer. From the repository root, start the backend in PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

If using uv, substitute `uv venv --python 3.12 .venv` and `uv pip install --python .venv\Scripts\python.exe -r backend/requirements.txt` for the first two commands.

Start the frontend in a second PowerShell window from the repository root:

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Open [the workspace](http://127.0.0.1:5173). Vite forwards API requests to port 8000. The interactive API reference is at [FastAPI docs](http://127.0.0.1:8000/docs).

## Analyze, compile, and track

Paste your own master LaTeX and the job description. Analyze & Tailor preserves the master and ranks complete plain-text bullets within the same list. Complex or multiline markup stays in place. Review line moves and copy the tailored source before closing the page. The score measures deterministic keyword overlap and action-verb coverage. Missing terms are prompts for review, never additions to your resume.

Compile only your own trusted, self-contained LaTeX on this loopback service. The UI downloads pdfTeX on demand and compiles in the browser. Only the local compilation API needs pdflatex on PATH. The badge reports the actual page count. Adjust or shorten the draft yourself if it exceeds one page. Application records persist in the ignored `data/applications.db`; the tracker stores company, role, and status.

## Layout and tests

Keep text extraction in `backend/parser.py`, scoring in `ats_scorer.py`, compilation in `latex_compiler.py`, database access in `tracker.py`, and routes in `main.py`. Supply a temporary database to `create_app` in tests.

From the repository root:

```powershell
.\.venv\Scripts\python.exe -m pytest -q -rs
cd frontend
npm.cmd test
npm.cmd run build
```

The backend suite reads real PDF page trees and runs live one- and two-page compiles when `pdflatex` is on PATH. The frontend suite exercises the API client. The production bundle is written to the ignored `frontend/dist/` directory.
