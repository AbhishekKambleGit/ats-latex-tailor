# ATS LaTeX Tailor evidence pack

## Stage 3 · Build

On 9 December 2026, the named checkout was absent and cloning the supplied GitHub remote returned an empty repository. This implementation is its initial commit. The working environment used Windows PowerShell, CPython 3.12.15, Node 24.20.0, and Vite 7.3.8.

| Component | Implementation |
| --- | --- |
| Resume and JD parser | Extracts document-body sections, bullet text and source lines. Accepts plain text or HTML job descriptions. |
| Analyzer | Counts JD terms, sorts ties alphabetically and scores weighted keyword coverage multiplied by 0.9 plus a bonus of up to 0.1 times coverage. Specifically, score = round(100 × overlap × (0.9 + 0.1 × action-verb fraction)). |
| Tailoring | Reorders complete existing bullets within a simple list. Returns the edited source, original and destination lines, and advice tied to existing text. Complex multiline lists remain intact. |
| PDF compiler | Uses a temporary working directory, disables shell escape, limits runtime to 25 seconds, and reads the resulting page tree with pypdf. Returns PDF bytes as base64 and a diagnostic. |
| Tracker and UI | FastAPI serves analysis, compile, and application CRUD. SQLite persists application metadata. The React split pane shows edits, keywords, the scoring gauge, PDF verification, and the tracker. |

Build and setup commands, executed from the repository root unless specified:

```powershell
uv venv --python 3.12 .venv
uv pip install --python .venv\Scripts\python.exe -r backend/requirements.txt
cd frontend
npm.cmd install --no-audit --no-fund
npm.cmd run build
```

Vite transformed 24 modules and emitted HTML, CSS and JavaScript into `frontend/dist/`. The lockfile is tracked. The build output, database, environments and installed dependencies are ignored.

## Stage 4 · Test

| Check | Command or procedure | Observed result |
| --- | --- | --- |
| Backend without system TeX | `.\.venv\Scripts\python.exe -m pytest -q -rs --tb=short` | 13 passed, 2 live tests skipped with an explicit reason. The missing-engine API diagnostic passed. |
| Backend with live TeX | Same command with portable TinyTeX on the process PATH | **15 passed**, zero skips, in 2.79 seconds. Real one-page output verified. Real two-page output returned two pages and a failed one-page check. |
| Client request handling | `npm.cmd test` in `frontend/` | **3 passed**. Covered JSON submission, empty delete responses and server diagnostics. |
| Production build | `npm.cmd run build` in `frontend/` | Exit 0. HTML, CSS and JS emitted. |
| Browser smoke | Headless Chrome against local Vite and Uvicorn with a disposable tracker database | Submitted a resume and JD, saw the missing term and bullet move, exercised compile status, and created, updated, reloaded and deleted an application. |
| Ignore rules | `git check-ignore data/applications.db frontend/dist/index.html frontend/node_modules/example .venv/example` | All four paths matched. |

The first mocked-compiler run exposed a fixture that affected dependency discovery inside pypdf. Narrowing the mock to the compiler's own executable lookup made those tests exercise the real PDF reader. Both final backend runs emitted one Starlette warning about the test client's future HTTPX support.

For the live run, TinyTeX-1 for Windows (release v2026.12.04) was downloaded into a temporary directory, checked against the release asset's SHA-256 digest, and extracted. Its bin directory was prepended to PATH only for the test process. To repeat with a local distribution, put its actual bin directory on PATH and run:

```powershell
Get-Command pdflatex
.\.venv\Scripts\python.exe -m pytest -q -rs --tb=short
```

## Model and effort notes

Implementation and verification used Codex (GPT-6). The session did not expose a selected reasoning-effort setting. Runtime scoring and tailoring are deterministic Python operations and require no model credentials.
