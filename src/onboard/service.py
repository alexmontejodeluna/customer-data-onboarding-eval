"""HTTP API of the importer. Every call needs the token."""

from __future__ import annotations

import hmac
import os
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from .importer import Importer, with_model, with_words
from .values import Broken

MOST = 20_000_000  # characters of a file


class Export(BaseModel):
    name: str = Field(max_length=200)
    text: str = Field(max_length=MOST)


class Load(Export):
    customer: str = Field(pattern=r"^[\w-]{1,40}$")
    answers: dict[str, str] | None = None
    written: dict[str, str] | None = None


def create(importer: Importer, token: str) -> FastAPI:
    if len(token) < 16:
        raise ValueError("the token needs 16 characters or more")
    app = FastAPI(title="Customer data importer")

    def allowed(authorization: str = Header("")) -> None:
        if not hmac.compare_digest(authorization.encode(), f"Bearer {token}".encode()):
            raise HTTPException(401, "token missing or wrong")

    @app.get("/health")
    def health() -> dict:
        return {"ok": True}

    @app.post("/proposals", dependencies=[Depends(allowed)])
    def propose(export: Export) -> dict:
        try:
            return importer.propose(export.name, export.text)
        except Broken as problem:
            raise HTTPException(422, str(problem)) from None

    @app.post("/files", dependencies=[Depends(allowed)])
    def load(export: Load) -> dict:
        try:
            return importer.load(export.customer, export.name, export.text, export.answers, export.written)
        except ValueError as problem:
            raise HTTPException(422 if isinstance(problem, Broken) else 409, str(problem)) from None

    return app


def from_environment() -> FastAPI:
    """ONBOARD_TOKEN is needed. ONBOARD_MODEL, the address of a llama-server, is optional: without it the dictionary proposes and asks more."""
    says = with_model(os.environ["ONBOARD_MODEL"], "local") if os.environ.get("ONBOARD_MODEL") else with_words
    return create(Importer(Path(os.environ.get("ONBOARD_DATABASE", "onboard.db")), says), os.environ["ONBOARD_TOKEN"])
