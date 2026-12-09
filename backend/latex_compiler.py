"""Local compilation of the user's own trusted resume templates."""
import base64
import os
from shutil import which
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from pypdf import PdfReader
from pypdf.errors import PdfReadError


def verify_pdf(path):
    count = len(PdfReader(path).pages)
    return {"pages": count, "one_page": count == 1,
            "diagnostic": "Verified one page." if count == 1 else f"Expected one page, found {count}."}


def compile_resume(tex):
    failure = {"one_page": False, "pages": None}
    engine = which("pdflatex")
    if not engine:
        return {**failure, "diagnostic": "pdflatex is missing from PATH. Install TeX Live or MiKTeX and restart the backend."}
    with TemporaryDirectory() as directory:
        path = Path(directory)
        (path / "resume.tex").write_text(tex, encoding="utf-8")
        env = {**os.environ, "openin_any": "p", "openout_any": "p", "shell_escape": "f"}
        try:
            job = subprocess.run([engine, "-no-shell-escape", "-halt-on-error",
                                  "-interaction=nonstopmode", "resume.tex"], cwd=path, env=env,
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, timeout=25, check=False)
            pdf = path / "resume.pdf"
            if job.returncode or not pdf.is_file():
                log = path / "resume.log"
                details = ""
                if log.exists():
                    with log.open(errors="replace") as stream:
                        details = next((line.strip() for line in stream if line.startswith("!")), "")
                return {**failure, "diagnostic": details[:500] or "LaTeX failed. Check template syntax and installed packages."}
            result = verify_pdf(pdf)
            result["pdf_base64"] = base64.b64encode(pdf.read_bytes()).decode("ascii")
            return result
        except subprocess.TimeoutExpired:
            return {**failure, "diagnostic": "Compilation exceeded 25 seconds."}
        except (OSError, ValueError, PdfReadError) as exc:
            return {**failure, "diagnostic": f"Could not process the PDF: {exc}"}
