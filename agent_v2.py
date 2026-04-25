import json
import gspread
import anthropic
from datetime import date, datetime, timedelta
from google.oauth2.service_account import Credentials

# --- Google Sheets setup ---
SHEET_URL = "https://docs.google.com/spreadsheets/d/1n0OSfjYxsDvA12uFL2hHgOL7-MWEFXDtOw_4m5H35XI/edit"
SCOPES = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
HEADERS = ["id", "company", "role", "status", "applied_date", "last_updated", "notes"]

def get_sheet():
    creds = Credentials.from_service_account_file("credentials.json", scopes=SCOPES)
    gc = gspread.authorize(creds)
    sh = gc.open_by_url(SHEET_URL)
    ws = sh.sheet1
    if ws.cell(1, 1).value != "id":
        ws.clear()
        ws.append_row(HEADERS)
    return ws

def get_all_jobs(ws) -> list:
    return ws.get_all_records()

def add_job(ws, company: str, role: str, notes: str = "") -> dict:
    rows = get_all_jobs(ws)
    new_id = max([r["id"] for r in rows], default=0) + 1
    today = date.today().strftime("%Y-%m-%d")
    row = [new_id, company, role, "applied", today, today, notes]
    ws.append_row(row)
    return dict(zip(HEADERS, row))

def update_job(ws, job_id: int, **fields):
    rows = ws.get_all_records()
    for i, row in enumerate(rows, start=2):
        if row["id"] == job_id:
            updated = {**row, **fields, "last_updated": date.today().strftime("%Y-%m-%d")}
            ws.update(f"A{i}:G{i}", [[updated[h] for h in HEADERS]])
            return updated
    return None

def get_stale_jobs(ws, days: int = 7) -> list:
    cutoff = (datetime.today() - timedelta(days=days)).strftime("%Y-%m-%d")
    return [r for r in get_all_jobs(ws) if r["status"] == "applied" and r["applied_date"] <= cutoff]

def jobs_summary(ws) -> str:
    rows = get_all_jobs(ws)
    if not rows:
        return "No applications logged yet."
    return "\n".join(
        f"[{r['id']}] {r['company']} — {r['role']} | {r['status']} | applied {r['applied_date']}"
        for r in rows
    )

# --- Claude setup ---
client = anthropic.Anthropic()

SYSTEM_PROMPT = """You are a job application tracking assistant. Respond with JSON only, no extra text.

Actions:
1. ADD_JOB: {"action": "ADD_JOB", "company": "...", "role": "...", "notes": "..."}
2. LIST_JOBS: {"action": "LIST_JOBS"}
3. UPDATE_JOB: {"action": "UPDATE_JOB", "id": 1, "status": "interviewing|offered|rejected|withdrawn"}
4. CHECK_STALE: {"action": "CHECK_STALE", "days": 7}
5. CHAT: {"action": "CHAT", "message": "..."}

Infer company and role from natural language. Always return valid JSON only."""

def call_claude(user_input: str, ws) -> dict:
    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": f"Current applications:\n{jobs_summary(ws)}\n\nUser says: {user_input}"}],
    )
    raw = message.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
    return json.loads(raw)

def handle(response: dict, ws) -> str:
    action = response.get("action")
    if action == "ADD_JOB":
        job = add_job(ws, company=response["company"], role=response["role"], notes=response.get("notes", ""))
        return f"Logged: {job['company']} — {job['role']} (id: {job['id']}) ✓ saved to Google Sheets"
    elif action == "LIST_JOBS":
        rows = get_all_jobs(ws)
        if not rows:
            return "No applications yet!"
        lines = [f"  [{r['id']}] {r['company']} — {r['role']}\n       status: {r['status']} | applied: {r['applied_date']}" for r in rows]
        return "Your applications:\n" + "\n".join(lines)
    elif action == "UPDATE_JOB":
        fields = {k: v for k, v in response.items() if k not in ("action", "id")}
        job = update_job(ws, response["id"], **fields)
        return f"Updated [{job['id']}] {job['company']} → {job['status']} ✓" if job else f"Couldn't find id {response['id']}"
    elif action == "CHECK_STALE":
        days = response.get("days", 7)
        stale = get_stale_jobs(ws, days)
        if not stale:
            return f"No apps without a response in the last {days} days."
        return f"Apps with no update in {days}+ days:\n" + "\n".join(f"  [{r['id']}] {r['company']} — {r['role']} (applied {r['applied_date']})" for r in stale)
    elif action == "CHAT":
        return response.get("message", "")
    return f"Unknown action: {action}"

def main():
    print("Job Tracker Agent (Week 2 — Google Sheets)\n")
    print("Connecting to Google Sheets...")
    ws = get_sheet()
    print("Connected! Type 'quit' to exit\n")
    while True:
        try:
            user_input = input("You: ").strip()
            if not user_input:
                continue
            if user_input.lower() in ("quit", "exit", "q"):
                break
            response = call_claude(user_input, ws)
            print(f"\nAgent: {handle(response, ws)}\n")
        except KeyboardInterrupt:
            break
        except json.JSONDecodeError as e:
            print(f"\n[parse error] {e}\n")
        except Exception as e:
            print(f"\n[error] {e}\n")

if __name__ == "__main__":
    main()