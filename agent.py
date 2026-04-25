import json
import anthropic
from storage import add_job, get_all_jobs, update_job, get_stale_jobs, jobs_summary
from prompts import SYSTEM_PROMPT, build_user_message
 
client = anthropic.Anthropic()
 
 
def call_claude(user_input: str) -> dict:
    context = jobs_summary()
    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1000,
        system=SYSTEM_PROMPT,
        messages=[
            {"role": "user", "content": build_user_message(user_input, context)}
        ],
    )
    raw = message.content[0].text.strip()
    # strip markdown code fences if present
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
    return json.loads(raw)
 
 
def handle(response: dict) -> str:
    action = response.get("action")
 
    if action == "ADD_JOB":
        job = add_job(
            company=response["company"],
            role=response["role"],
            notes=response.get("notes", ""),
        )
        return f"Logged: {job['company']} — {job['role']} (id: {job['id']})"
 
    elif action == "LIST_JOBS":
        jobs = get_all_jobs()
        if not jobs:
            return "No applications yet. Tell me where you've applied!"
        lines = []
        for j in jobs:
            lines.append(
                f"  [{j['id']}] {j['company']} — {j['role']}\n"
                f"       status: {j['status']} | applied: {j['applied_date']}"
                + (f"\n       notes: {j['notes']}" if j["notes"] else "")
            )
        return "Your applications:\n" + "\n".join(lines)
 
    elif action == "UPDATE_JOB":
        fields = {k: v for k, v in response.items() if k not in ("action", "id")}
        job = update_job(response["id"], **fields)
        if job:
            return f"Updated [{job['id']}] {job['company']} → {job['status']}"
        return f"Couldn't find application with id {response['id']}"
 
    elif action == "CHECK_STALE":
        days = response.get("days", 7)
        stale = get_stale_jobs(days)
        if not stale:
            return f"No applications without a response in the last {days} days."
        lines = [f"  [{j['id']}] {j['company']} — {j['role']} (applied {j['applied_date']})" for j in stale]
        return f"Apps with no update in {days}+ days:\n" + "\n".join(lines)
 
    elif action == "CHAT":
        return response.get("message", "")
 
    return f"Unknown action: {action}"
 
 
def main():
    print("Job Tracker Agent — type 'quit' to exit\n")
    while True:
        try:
            user_input = input("You: ").strip()
            if not user_input:
                continue
            if user_input.lower() in ("quit", "exit", "q"):
                break
            response = call_claude(user_input)
            print(f"\nAgent: {handle(response)}\n")
        except KeyboardInterrupt:
            break
        except json.JSONDecodeError as e:
            print(f"\n[parse error] {e}\n")
        except Exception as e:
            print(f"\n[error] {e}\n")
 
 
if __name__ == "__main__":
    main()