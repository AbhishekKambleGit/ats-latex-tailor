import base64
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter

from backend import latex_compiler as compiler
from backend.ats_scorer import analyze
from backend.main import create_app
from backend.parser import jd_text, parse_resume

TEX = r"""\documentclass{article}
\begin{document}
Example Applicant
\section{Education}
BSc
\section{Work Experience}
\begin{itemize}
\item Maintained documentation
\item Built Python pipelines
\end{itemize}
\section{Projects}
\begin{itemize}
\item Internal dashboard
\end{itemize}
\section{Technical Skills}
SQL % private comment
\end{document}
"""


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(tmp_path / "tracker.db")) as session:
        yield session


def test_sections_and_source_positions():
    parsed = parse_resume(TEX)
    assert list(parsed["sections"]) == ["Header", "Education", "Experience", "Projects", "Skills"]
    assert parsed["sections"]["Header"] == ["Example Applicant"]
    assert parsed["sections"]["Skills"] == ["SQL"]
    for bullet in parsed["bullets"]:
        assert bullet["text"] in TEX.splitlines()[bullet["line"] - 1]


def test_job_plain_text():
    assert jd_text("<p>Python &amp; SQL</p><script>hidden</script>").strip() == "Python & SQL"


def test_weighted_keywords_and_truthful_moves():
    result = analyze(TEX, "Python Python SQL Kubernetes")
    assert result == analyze(TEX, "Python Python SQL Kubernetes")
    assert result["matched_keywords"] == ["python", "sql"]
    assert result["missing_keywords"] == ["kubernetes"]
    assert result["score"] == 72
    assert result["action_verb_coverage"] == 67
    tailored = result["tailored_tex"]
    assert sorted(TEX.splitlines()) == sorted(tailored.splitlines())
    assert tailored.index("Built Python") < tailored.index("Maintained")
    assert tailored[tailored.index(r"\section{Projects}"):] == TEX[TEX.index(r"\section{Projects}"):]
    assert len(result["moves"]) == 2
    assert result["suggestions"][0]["text"] == "Internal dashboard"


def test_multiline_list_preserved():
    source = TEX.replace("Maintained documentation", "Maintained documentation\nand reviewed edits")
    assert analyze(source, "Python")["tailored_tex"] == source


def test_score_boundaries():
    assert analyze(TEX, "unrelated")["score"] == 0
    assert analyze(TEX.replace("Internal dashboard", "Built dashboard"), "Python")["score"] == 100


@pytest.mark.parametrize("payload", [{"tex": TEX, "jd": "   "}, {"tex": "% comment", "jd": "Python"}, {}])
def test_invalid_input(client, payload):
    assert client.post("/api/analyze", json=payload).status_code == 422


def test_analyze_api_and_cors(client):
    response = client.post("/api/analyze", json={"tex": TEX, "jd": "Python"},
                           headers={"Origin": "http://localhost:5173"})
    assert response.status_code == 200
    assert response.json()["matched_keywords"] == ["python"]
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_tracker_crud_and_persistence(client, tmp_path):
    path = "/api/applications"
    assert client.get(path).json() == []
    row = {"role": "Engineer", "company": "Example"}
    assert client.post(path, json={**row, "company": "  "}).status_code == 422
    saved = client.post(path, json=row)
    assert saved.status_code == 201
    url = f"{path}/{saved.json()['id']}"
    assert saved.json()["status"] == "Draft"
    assert client.put(url, json={**row, "status": "Interview"}).json()["status"] == "Interview"
    with TestClient(create_app(tmp_path / "tracker.db")) as second:
        assert second.get(path).json()[0]["status"] == "Interview"
    assert client.delete(url).status_code == 204
    assert client.get(path).json() == []
    assert client.delete(url).status_code == client.put(url, json=row).status_code == 404


@pytest.mark.parametrize("count", [1, 2])
def test_mock_engine_real_pdf(client, monkeypatch, count):
    monkeypatch.setattr(compiler, "which", lambda _: "pdflatex")
    def engine(command, **options):
        assert "-no-shell-escape" in command
        assert (Path(options["cwd"]) / "resume.tex").read_text() == "test"
        writer = PdfWriter()
        for _ in range(count):
            writer.add_blank_page(300, 400)
        writer.write(Path(options["cwd"]) / "resume.pdf")
        return subprocess.CompletedProcess(command, 0)
    monkeypatch.setattr(compiler.subprocess, "run", engine)
    response = client.post("/api/compile", json={"tex": "test"}).json()
    assert response["one_page"] is (count == 1)
    assert response["pages"] == count
    assert base64.b64decode(response["pdf_base64"]).startswith(b"%PDF")


def test_missing_engine(client, monkeypatch):
    monkeypatch.setattr(compiler, "which", lambda _: None)
    result = client.post("/api/compile", json={"tex": TEX}).json()
    assert result["pages"] is None and "missing from PATH" in result["diagnostic"]


@pytest.mark.skipif(not shutil.which("pdflatex"), reason="pdflatex unavailable on PATH")
@pytest.mark.parametrize("body,count", [("Hello", 1), (r"Hello\newpage World", 2)])
def test_live_engine(client, body, count):
    source = r"\documentclass{article}\begin{document}" + body + r"\end{document}"
    result = client.post("/api/compile", json={"tex": source}).json()
    assert result["pages"] == count, result["diagnostic"]
    assert result["one_page"] is (count == 1)


def test_render_hosts_and_origins(tmp_path, monkeypatch):
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", "example.onrender.com")
    monkeypatch.setenv("FRONTEND_URL", "https://resume.example.org/")
    with TestClient(create_app(tmp_path / "test.db"), base_url="https://example.onrender.com") as api:
        assert api.get("/docs").status_code == 200
        for origin in ["https://resume.example.org", "https://preview-123.vercel.app"]:
            response = api.options("/api/analyze", headers={
                "Origin": origin, "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            })
            assert response.headers["access-control-allow-origin"] == origin
        assert "access-control-allow-origin" not in api.get(
            "/docs", headers={"Origin": "https://evil.vercel.app.example.org"}).headers
