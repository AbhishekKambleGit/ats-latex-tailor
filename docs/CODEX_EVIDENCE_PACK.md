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

## Stage 5 · Review

Reviewed the six FastAPI routes, request models, Vite proxy, frontend lockfile and Python requirements against the launch commands and README. Confirmed the release started on a clean main at `266172a` and that the remote had no v1.0.0 tag. The private frontend package keeps its existing package version; the release identifier is the repository tag.

## Stage 6 · Document

The root README covers prerequisites, cloning, launching, local URLs, tracker storage, optional PDF tooling, and all six API routes. It links to the contributor guide and this evidence pack.

## Stage 7 · Ship

Run `.\run.ps1` in Windows PowerShell or `./run.sh` on Linux/macOS. Both launchers create or reuse .venv, install backend requirements and locked frontend dependencies, and start both loopback services. The Bash entry point uses LF line endings and executable Git permissions.

Windows PowerShell smoke check: the backend OpenAPI endpoint returned the ATS LaTeX Tailor title, the Vite root returned HTTP 200, and stopping the launched Vite process caused the supervisor to close both ports. Git Bash validated `bash -n run.sh` on Windows. Native Linux and macOS launcher execution was not verified locally.

Release commands: `git push origin main`, `git tag -a v1.0.0 -m "ATS LaTeX Tailor v1.0.0"`, and `git push origin v1.0.0`.

## Stage 8 · Automate

The Backend tests workflow runs on pushes to main and pull requests targeting main. It installs Python 3.12, backend requirements and the LaTeX base distribution on Ubuntu, checks that pdflatex is available, and runs `python -m pytest -q -rs backend/tests`. The job has read-only repository access and a 15-minute timeout.

Local release check using that pytest invocation and portable TinyTeX: **15 passed, zero skipped, one Starlette test-client deprecation warning**. Hosted results are available in [GitHub Actions](https://github.com/AbhishekKambleGit/ats-latex-tailor/actions/workflows/ci.yml).

### Model and effort for Stages 5–8

| Work | Model | Reasoning effort |
| --- | --- | --- |
| Original Stage 5–8 implementation | Codex (GPT-6), exact variant unavailable | Unavailable in the original session |
| Stage 5–8 release review and publication for AbhishekKambleGit, 12 December 2026 | Codex (`gpt-6.3-astra`) | The session did not expose the effort setting |

The release review checked the two launchers, the executable bit on run.sh, the branch filters and the setup links. The release uses the same application and test sources as commit `4b4f721`. The backend suite passed again with 15 tests, including live PDF compilation, and one Starlette deprecation warning.

## Local integration verification · 12 December 2026

Vite was already running from the original local checkout. FastAPI initially refused connections. Starting Uvicorn in that same checkout with portable TinyTeX on its process PATH restored the API. Both services were left running. The live checkout and release commit `dbb934a` have identical Git trees for backend and frontend.

| Check | Result | Observed evidence |
| --- | --- | --- |
| Local services | Pass after API startup | GET http://127.0.0.1:8000/docs returned HTTP 200 with Swagger UI. GET http://127.0.0.1:5173/ returned HTTP 200 with the app title. |
| POST /api/analyze | Pass | Direct and Vite-proxied requests returned identical HTTP 200 responses. For a Python and SQL job description the score was 50/100, Python matched, SQL was missing, and the existing Python bullet moved first. |
| POST /api/compile | Pass | Both requests returned HTTP 200. The tailored resume passed the one-page check. An explicit page break produced two pages and failed the one-page check as expected. Reading both decoded PDFs with pypdf confirmed the reported counts. |
| /api/applications | Pass | GET returned an empty list. POST created a unique draft with HTTP 201. GET confirmed the record. DELETE returned HTTP 204. The final GET matched the original empty list. |
| Backend pytest | Pass | 15 passed in 3.26 seconds, zero skips or failures. Starlette emitted one deprecation warning about HTTPX in TestClient. |

From `backend/`, with the portable TeX bin directory on the process PATH, the test command was:

```powershell
$env:PYTHONPATH = (Resolve-Path '..').Path
..\.venv\Scripts\python.exe -m pytest -q -rs
```

## Stage 7 · Hosted API verification, 12 December 2026

Commit `6b0c63d` added the free Render Blueprint and Vite API configuration. In the only Render workspace, My Workspace, the Blueprint deployed the API from main. [Live API documentation](https://ats-latex-tailor-api.onrender.com/docs) returned HTTP 200 and the expected app title. POST `/api/analyze` returned HTTP 200 for synthetic experience text and a Python/SQL job description. Python matched, SQL was missing, and the response allowed the supplied Vercel test origin. This check exercised CORS independently of frontend deployment.

Local verification passed 16 backend tests and three client tests. The production Vite build included the supplied test API origin. The deployment session used Codex (`gpt-6.3-astra`), with reasoning effort unavailable. Render MCP and Vercel MCP plugins were installed, but their deployment tools were unavailable in the session. The Render Blueprint was applied through the authenticated dashboard. After repository access was granted, the Vercel dashboard imported the existing GitHub repository.

### Stage 7 · Production frontend and end-to-end verification

The Vercel project [ats-latex-tailor](https://ats-latex-tailor.vercel.app/) builds the `frontend/` directory on `main` with the Vite preset. Production and preview builds use `VITE_API_URL=https://ats-latex-tailor-api.onrender.com`. The existing Render CORS rule accepted the production origin without a separate `FRONTEND_URL` override.

| Live check | Observed result |
| --- | --- |
| [Vercel workspace](https://ats-latex-tailor.vercel.app/) | HTTP 200. Chrome rendered the resume editor and completed Analyze & Tailor. |
| [Render documentation](https://ats-latex-tailor-api.onrender.com/docs) | HTTP 200. |
| POST `/api/analyze` | HTTP 200. The response allowed `https://ats-latex-tailor.vercel.app`. Both the API and browser scored the two-bullet sample 50/100, identified SQL as missing and moved the Python bullet first. |
| POST `/api/compile` | The service reported missing pdflatex. Hosted PDF generation is unavailable. Local compilation remains available with TeX installed. |

The public tracker uses shared, temporary SQLite storage. Use synthetic data for demonstrations. Deployment and verification used the authenticated provider dashboards, Chrome and PowerShell HTTP requests. The Codex UI showed GPT-6.3 Astra (`gpt-6.3-astra`) with Medium reasoning effort during this deployment.
