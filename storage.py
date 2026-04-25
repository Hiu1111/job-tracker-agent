import json
import os
from datetime import datetime

DATA_FILE = os.path.join(os.path.dirname(__file__), "data", "jobs.json")


def _load() -> list[dict]:
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    if not os.path.exists(DATA_FILE):
        return []
    with open(DATA_FILE) as f:
        return json.load(f)


def _save(jobs: list[dict]) -> None:
    with open(DATA_FILE, "w") as f:
        json.dump(jobs, f, indent=2)


def add_job(company: str, role: str, status: str = "applied", notes: str = "") -> dict:
    jobs = _load()
    job = {
        "id": len(jobs) + 1,
        "company": company,
        "role": role,
        "status": status,  # applied | interviewing | offered | rejected | withdrawn
        "applied_date": datetime.today().strftime("%Y-%m-%d"),
        "last_updated": datetime.today().strftime("%Y-%m-%d"),
        "notes": notes,
    }
    jobs.append(job)
    _save(jobs)
    return job


def get_all_jobs() -> list[dict]:
    return _load()


def update_job(job_id: int, **fields) -> dict | None:
    jobs = _load()
    for job in jobs:
        if job["id"] == job_id:
            job.update(fields)
            job["last_updated"] = datetime.today().strftime("%Y-%m-%d")
            _save(jobs)
            return job
    return None


def get_stale_jobs(days: int = 7) -> list[dict]:
    from datetime import timedelta
    jobs = _load()
    cutoff = (datetime.today() - timedelta(days=days)).strftime("%Y-%m-%d")
    return [
        j for j in jobs
        if j["status"] == "applied" and j["last_updated"] <= cutoff
    ]


def jobs_summary() -> str:
    jobs = _load()
    if not jobs:
        return "No applications logged yet."
    lines = []
    for j in jobs:
        lines.append(
            f"[{j['id']}] {j['company']} — {j['role']} | {j['status']} | applied {j['applied_date']}"
        )
    return "\n".join(lines)