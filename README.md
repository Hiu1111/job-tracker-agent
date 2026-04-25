# Job Tracker Agent
 
An AI-powered job application tracker built with Python, Flask, and Claude. Track internship applications, get follow-up reminders, and draft professional emails — all through a conversational web interface.
 
![Job Tracker Screenshot](screenshot.png)
 
## Features
 
- **Natural language input** — log applications by just saying "I applied to Stripe as a SWE intern today"
- **Google Sheets sync** — every application is saved to a live spreadsheet in real time
- **AI email drafting** — generate follow-up and thank you emails with one command
- **Smart follow-up alerts** — automatically flags applications with no response after 7 days
- **Status tracking** — click any status badge to update it instantly (applied → interviewing → offered)
- **Stats dashboard** — see total applications, interviews, and offers at a glance
## Tech stack
 
- **Python** — core agent logic and data pipeline
- **Flask** — lightweight web server
- **Anthropic Claude API** — natural language understanding and email generation
- **Google Sheets API** — persistent application storage via gspread
- **Vanilla JS + CSS** — clean frontend with no frameworks
## Project structure
 
```
job_tracker/
├── app.py              # Flask backend + Claude agent logic
├── templates/
│   └── index.html      # Frontend UI
├── static/
│   ├── style.css       # Styles
│   └── app.js          # Frontend logic
└── data/               # Local fallback storage
```
 
## Setup
 
### 1. Clone the repo
 
```bash
git clone https://github.com/Hiu1111/job-tracker-agent.git
cd job-tracker-agent
```
 
### 2. Install dependencies
 
```bash
pip install flask anthropic gspread google-auth
```
 
### 3. Set your Anthropic API key
 
```bash
export ANTHROPIC_API_KEY="your-key-here"
```
 
### 4. Set up Google Sheets
 
1. Create a project at [console.cloud.google.com](https://console.cloud.google.com)
2. Enable the Google Sheets API and Google Drive API
3. Create a service account and download the JSON key as `credentials.json`
4. Create a Google Sheet and share it with the service account email
5. Update `SHEET_URL` in `app.py` with your sheet URL
### 5. Run the app
 
```bash
python app.py
```
 
Open **http://localhost:8080** in your browser.
 
## Usage
 
```
I applied to Stripe as a SWE intern today
Show me all my applications
What apps need a follow-up?
Draft a follow-up for Stripe
Draft a thank you for Airbnb
Mark Stripe as interviewing
```
 
## What I learned
 
- Building an AI agent loop with structured JSON outputs
- Integrating external APIs (Anthropic, Google Sheets) in a Python backend
- Designing a conversational UI with real-time updates
- Managing API authentication securely with service accounts
