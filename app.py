"""HTTP API for the job feed."""
from pathlib import Path

from fastapi import FastAPI, Query

from jobfeed.feed import load, search

app = FastAPI(title="Job Feed API", version="1.0.0")
DATA_PATH = Path(__file__).resolve().parent / "data" / "jobs.json.gz.b64"


@app.get("/jobs")
def get_jobs(
    city: str | None = Query(default=None, description="Filter by city"),
    q: str | None = Query(default=None, description="Search within job titles"),
    fresher_only: bool = Query(default=True, description="Only include fresher-friendly roles"),
):
    jobs = load(DATA_PATH)
    return search(jobs, city=city, role_contains=q, fresher_only=fresher_only)
