# Job Application Tracker Agent

## Setup

```bash
pip install anthropic
```

Set your API key:
```bash
export ANTHROPIC_API_KEY=""
```

## Project structure

```
job_tracker/
├── agent.py          # main agent loop — run this
├── storage.py        # read/write jobs to JSON
├── prompts.py        # OpenClaw prompt templates
└── data/
    └── jobs.json     # your applications (auto-created)
```

## Usage

```bash
python agent.py
```

Then just talk to it:
- "I applied to Stripe as a SWE intern today"
- "What applications haven't heard back in over a week?"
- "Show me all my pending apps"
- "Mark my Google application as rejected"

## Week 1 goals
- [x] Log a new application in plain English
- [x] Query your applications
- [x] Update application status
- [ ] Week 2: add follow-up reminders via Gmail MCP
- [ ] Week 3: draft follow-up emails with OpenClaw