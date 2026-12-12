import os
from typing import Literal
from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, ConfigDict, Field
from backend import tracker
from backend.ats_scorer import analyze
from backend.latex_compiler import compile_resume


class Resume(BaseModel):
    tex: str = Field(min_length=1, max_length=200000)


class Analysis(Resume):
    jd: str = Field(min_length=1, max_length=80000)


class Application(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    company: str = Field(min_length=1, max_length=160)
    role: str = Field(min_length=1, max_length=160)
    status: Literal["Draft", "Applied", "Interview", "Offer", "Closed"] = "Draft"


def create_app(db_path=tracker.DEFAULT_DB):
    api = FastAPI(title="ATS LaTeX Tailor")
    hosts = ["localhost", "127.0.0.1", "testserver"]
    if hostname := os.getenv("RENDER_EXTERNAL_HOSTNAME"):
        hosts.append(hostname)
    origins = ["http://localhost:5173", "http://127.0.0.1:5173"]
    if frontend := os.getenv("FRONTEND_URL"):
        origins.append(frontend.strip().rstrip("/"))
    api.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)
    api.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_origin_regex=r"https://[a-z0-9-]+\.vercel\.app" if os.getenv("RENDER") else None,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Content-Type"],
    )

    @api.post("/api/analyze")
    def analyze_resume(body: Analysis):
        try:
            return analyze(body.tex, body.jd)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @api.post("/api/compile")
    def compile_pdf(body: Resume):
        return compile_resume(body.tex)

    @api.get("/api/applications")
    def applications():
        return tracker.list_entries(db_path)

    @api.post("/api/applications", status_code=201)
    def add(body: Application):
        return tracker.save(db_path, body)

    @api.put("/api/applications/{entry_id}")
    def update(entry_id: int, body: Application):
        result = tracker.save(db_path, body, entry_id)
        if result is None:
            raise HTTPException(404, "Application not found.")
        return result

    @api.delete("/api/applications/{entry_id}", status_code=204)
    def remove(entry_id: int):
        if not tracker.delete(db_path, entry_id):
            raise HTTPException(404, "Application not found.")
        return Response(status_code=204)

    return api


app = create_app()
