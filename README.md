# ATS LaTeX Tailor

Compare a master LaTeX resume with a job description, review suggested bullet moves, verify the PDF fits on one page, and track applications locally. Tailoring reorders existing bullets within their original list. Missing keywords are suggestions for review.

## Set up in three steps

1. Install Git, Python 3.12 or newer with venv and pip, and Node.js 22.12 or newer with npm. The frontend build needs curl and tar. It downloads and verifies a pinned TeX Live archive (about 522 MB) on the first build after npm ci.
2. Clone the repository and enter it.
   ```sh
   git clone https://github.com/AbhishekKambleGit/ats-latex-tailor.git
   cd ats-latex-tailor
   ```
3. Run `.\run.ps1` in Windows PowerShell or `./run.sh` on Linux/macOS. The launcher prepares the virtual environment, installs dependencies, and starts both services. Open [the resume workspace](http://127.0.0.1:5173). Press Ctrl+C in the launcher terminal to stop.

Paste your own trusted, self-contained LaTeX and the job description, select **Analyze & Tailor**, then **Compile PDF**. Review the page count before downloading. The tracker saves company, role, and status in `data/applications.db`.

## Live demo and API

Open [ATS LaTeX Tailor](https://ats-latex-tailor.vercel.app/) to analyze a sample resume, or try the [Render API documentation](https://ats-latex-tailor-api.onrender.com/docs). Compile PDF uses [TeXlyre BusyTeX](https://github.com/TeXlyre/texlyre-busytex) in a browser worker with shell escape off. The first compilation downloads the engine and basic TeX Live files. Only self-contained templates using the bundled packages are supported. Analyze & Tailor still sends your source and job description to the API. The demo tracker is shared and uses temporary SQLite storage. Use sample records only. For private tracking, run the app locally. The optional local /api/compile endpoint still requires pdflatex on PATH.

To connect a hosted Vite build, set `VITE_API_URL` to `https://ats-latex-tailor-api.onrender.com` before building the `frontend/` directory.

## Local API

The API listens on port 8000. Try requests in the [interactive API docs](http://127.0.0.1:8000/docs).

| Method | Endpoint | Input and result |
| --- | --- | --- |
| POST | `/api/analyze` | JSON with `tex` and `jd`. Returns score, keywords, bullet moves and tailored source. |
| POST | `/api/compile` | JSON with `tex`. Returns page count, one-page status and PDF data on success, or a diagnostic. |
| GET | `/api/applications` | Lists saved applications, newest first. |
| POST | `/api/applications` | Creates an entry from `company`, `role` and optional `status` (default `Draft`). |
| PUT | `/api/applications/{entry_id}` | Replaces the entry's company, role and status. |
| DELETE | `/api/applications/{entry_id}` | Deletes the entry and returns HTTP 204. |

## Verification

GitHub Actions runs the backend suite on pushes and pull requests to `main`, including live PDF compilation. For local test commands and stage-by-stage verification, see the [contributor guide](AGENTS.md) and [evidence pack](docs/CODEX_EVIDENCE_PACK.md).
