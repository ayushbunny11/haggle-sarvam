"""API routes. Also serves the built React page when it exists."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="Haggle")


@app.get("/api/health")
def health():
    return {"status": "ok"}


# Keep this last: it catches every path the API does not.
DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if DIST.is_dir():
    app.mount("/", StaticFiles(directory=DIST, html=True), name="frontend")
