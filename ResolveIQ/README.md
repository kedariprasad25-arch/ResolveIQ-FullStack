# ResolveIQ | Smart IT Helpdesk

A full-stack portfolio application for support ticket workflows, SLA monitoring and operational analytics. Includes eight fictional sample tickets. No API keys or third-party Python packages needed.

## Run locally

Install Python 3.10 or newer. Open this folder in a terminal and run:

```sh
python app.py
```

Open http://127.0.0.1:8000 in your browser. On Windows, use `py app.py` if `python` is unavailable. Stop with Ctrl+C. SQLite data is saved automatically under `data/` (ignored by Git).

## Demo workflow

1. Review total tickets, active tickets, overdue SLA and compliance.
2. Click **New ticket**, enter a title such as `VPN login failed`, choose a priority and save.
3. Open the new ticket from the list, assign a support engineer and change the status.
4. Mark it Resolved, review the activity history and updated metrics.
5. Filter or search tickets and export the displayed records to CSV.

## Architecture

```mermaid
flowchart LR
  U[Browser dashboard] -->|JSON REST API| P[Python HTTP server]
  P --> V[Validation and classification]
  P --> S[SLA and KPI calculations]
  V --> D[(SQLite tickets and activity)]
  S --> D
```

Frontend: responsive HTML/CSS, vanilla JavaScript, Fetch API. Backend: Python standard library HTTP server, parameterized SQLite queries and validated JSON input. Smart classification uses deterministic keyword rules, not a trained ML model or LLM. Deadlines use elapsed hours, not business hours: Critical 4h, High 12h, Medium 24h, Low 72h. SLA compliance measures resolved tickets only. Reopening clears the resolution timestamp and retains the original deadline.

## REST API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Health check |
| GET | `/api/tickets` | List tickets |
| POST | `/api/tickets` | Create ticket |
| PATCH | `/api/tickets/{id}` | Change status or assignee |
| GET | `/api/tickets/{id}/activity` | Read activity log |
| GET | `/api/stats` | Calculate dashboard metrics |

Example request body for POST: `{"title":"Printer offline","requester":"Operations","priority":"High"}`.

## Tests

```sh
python -m unittest discover -s tests -v
```

GitHub Actions runs the unit tests on pushes and pull requests.

## Docker (optional)

```sh
docker build -t resolveiq .
docker run --rm -p 127.0.0.1:8000:8000 -v resolveiq-data:/data resolveiq
```

## Scope and limitations

This is a local portfolio prototype, not a production helpdesk. It has no authentication, RBAC, email notifications or multi-tenant isolation. Do not expose it to the public internet or store real customer information without implementing these controls. Sample data is fictional. Docker and hosted CI configurations are provided but were not executed during generation. The application does not use a machine learning model.

## Portfolio talking points

Explain the request lifecycle, relational schema, deadline calculation, input validation, classification trade-offs, and how to extend the prototype with authentication, PostgreSQL and deployment infrastructure. Only claim work on your resume that you can explain and have personally reviewed or adapted.
