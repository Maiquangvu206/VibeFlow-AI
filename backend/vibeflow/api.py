from typing import Literal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict

app = FastAPI(openapi_url=None, redirect_slashes=False)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173",
        "tauri://localhost",
        "http://tauri.localhost",
    ],
    allow_methods=["GET"],
)


class Health(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["ok"]


@app.get("/api/v1/health")
def health() -> Health:
    return Health(status="ok")
