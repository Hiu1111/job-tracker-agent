from flask import Flask, request, jsonify, render_template
import json
import gspread
import anthropic
from datetime import date, datetime, timedelta
from google.oauth2.service_account import Credentials

app = Flask(__name__)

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

def get_all_jobs(ws):
    return ws.get_all_records()

def add_job(ws, company, role, notes=""):
    rows = get_all_jobs(ws)
    new_id = max([r["id"] for r in rows], default=0) + 1
    today = date.today().strftime("%Y-%m-%d")
    row = [new_id, company, role, "applied", today, today, notes]
    ws.append_row(row)
    return dict(zip(HEADERS, row))

def update_job(ws, job_id, **fields):
    rows = ws.get_all_records()
    for i, row in enumerate(rows, start=2):
        if row["id"] == job_id:
            updated = {**row, **fields, "last_updated": date.today().strftime("%Y-%m-%d")}
            ws.update(f"A{i}:G{i}", [[updated[h] for h in HEADERS]])
            return updated
    return None

def get_stale_jobs(ws, days=7):
    cutoff = (datetime.today() - timedelta(days=days)).strftime("%Y-%m-%d")
    return [r for r in get_all_jobs(ws) if r["status"] == "applied" and r["applied_date"] <= cutoff]

def jobs_summary(ws):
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
5. DRAFT_FOLLOWUP: {"action": "DRAFT_FOLLOWUP", "company": "...", "role": "...", "applied_date": "..."}
6. DRAFT_THANKYOU: {"action": "DRAFT_THANKYOU", "company": "...", "role": "...", "interviewer": "..."}
7. CHAT: {"action": "CHAT", "message": "..."}

Infer company and role from natural language. Always return valid JSON only."""

EMAIL_PROMPT = """You are an expert at writing internship application emails.
Write friendly but professional emails for college students applying to tech internships.
Keep emails concise — 3 short paragraphs max. No fluff. Sound human, not robotic.
Return JSON only: {"subject": "...", "body": "..."}"""

def draft_followup(company, role, applied_date):
    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1000,
        system=EMAIL_PROMPT,
        messages=[{"role": "user", "content":
            f"Write a follow-up email for a {role} internship application at {company}. "
            f"I applied on {applied_date} and haven't heard back. "
            f"Keep it friendly but professional. Express continued interest concisely."}],
    )
    raw = message.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
    return json.loads(raw)

def draft_thankyou(company, role, interviewer=""):
    interviewer_line = f"The interviewer's name is {interviewer}." if interviewer else "I don't have the interviewer's name."
    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1000,
        system=EMAIL_PROMPT,
        messages=[{"role": "user", "content":
            f"Write a thank you email after an interview for a {role} internship at {company}. "
            f"{interviewer_line} "
            f"Express gratitude, reaffirm interest, and mention excitement about the role. Keep it short."}],
    )
    raw = message.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
    return json.loads(raw)

def call_claude(user_input, ws):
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

def handle(response, ws):
    action = response.get("action")

    if action == "ADD_JOB":
        job = add_job(ws, company=response["company"], role=response["role"], notes=response.get("notes", ""))
        return {"type": "text", "message": f"Logged: {job['company']} — {job['role']} (id: {job['id']}) ✓ saved to Google Sheets"}

    elif action == "LIST_JOBS":
        rows = get_all_jobs(ws)
        if not rows:
            return {"type": "text", "message": "No applications yet!"}
        lines = [f"[{r['id']}] {r['company']} — {r['role']} | {r['status']} | applied {r['applied_date']}" for r in rows]
        return {"type": "text", "message": "Your applications:\n" + "\n".join(lines)}

    elif action == "UPDATE_JOB":
        fields = {k: v for k, v in response.items() if k not in ("action", "id")}
        job = update_job(ws, response["id"], **fields)
        return {"type": "text", "message": f"Updated [{job['id']}] {job['company']} → {job['status']} ✓" if job else f"Couldn't find id {response['id']}"}

    elif action == "CHECK_STALE":
        days = response.get("days", 7)
        stale = get_stale_jobs(ws, days)
        if not stale:
            return {"type": "text", "message": f"No apps without a response in the last {days} days. You're on top of it!"}
        lines = [f"[{r['id']}] {r['company']} — {r['role']} (applied {r['applied_date']})" for r in stale]
        return {"type": "text", "message": f"Apps that need a follow-up:\n" + "\n".join(lines)}

    elif action == "DRAFT_FOLLOWUP":
        email = draft_followup(response["company"], response.get("role", "intern"), response.get("applied_date", "recently"))
        return {"type": "email", "subject": email["subject"], "body": email["body"], "company": response["company"]}

    elif action == "DRAFT_THANKYOU":
        email = draft_thankyou(response["company"], response.get("role", "intern"), response.get("interviewer", ""))
        return {"type": "email", "subject": email["subject"], "body": email["body"], "company": response["company"]}

    elif action == "CHAT":
        return {"type": "text", "message": response.get("message", "")}

    return {"type": "text", "message": f"Unknown action: {action}"}

# --- Flask routes ---
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/jobs")
def api_jobs():
    try:
        ws = get_sheet()
        jobs = get_all_jobs(ws)
        stale = get_stale_jobs(ws)
        return jsonify({"jobs": jobs, "stale": stale})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/chat", methods=["POST"])
def api_chat():
    try:
        data = request.json
        user_input = data.get("message", "")
        ws = get_sheet()
        response = call_claude(user_input, ws)
        result = handle(response, ws)
        jobs = get_all_jobs(ws)
        stale = get_stale_jobs(ws)
        return jsonify({"result": result, "jobs": jobs, "stale": stale})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True, port=8080)