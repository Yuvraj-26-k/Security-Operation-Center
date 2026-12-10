# SentinelSOC

**A local SOC dashboard for Windows Sysmon events and analyst triage.**

SentinelSOC is a learning prototype for following security telemetry from the Windows
event log to an alert queue. It pairs a React and TypeScript UI with a FastAPI and SQLite
backend.

## Explore the dashboard

| Area | What to look at |
| --- | --- |
| Dashboard | Event counts, recent activity, and alert severity over time. |
| Alerts | Review the process evidence, severity, and associated technique. |
| Logs | Inspect the Windows Sysmon events collected by the backend. |
| Mr Bot | Open a read-only triage brief with verification steps and evidence gaps. |

The detection example flags a Sysmon process-creation event associated with Nmap and
maps it to [MITRE ATT&CK T1046](https://attack.mitre.org/techniques/T1046/). The process
event is an investigation lead. The SOC analyst can corroborate it with network evidence.

## Run locally

Use Windows with Sysmon configured for process-creation events, plus Python and Node.js.
From a PowerShell terminal:

```powershell
git clone https://github.com/Yuvraj-26-k/Security-Operation-Center.git
cd Security-Operation-Center\backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m app.provision_admin analyst-admin analyst-admin@example.com "SOC Administrator"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1
```

The provisioning command prompts for a password. In a second terminal, from the
repository root:

```powershell
npm ci
npm run dev
```

Open the Vite URL printed in the terminal and sign in with the account you provisioned.
The UI stores the session in memory. Reloading the page requires a new sign-in.

## Local configuration

| Setting | Purpose |
| --- | --- |
| `SOC_DATABASE_PATH` | SQLite path. Defaults to `sentinelsoc.db` in the backend working directory. Start with a fresh database for a new install. |
| `SOC_JWT_SECRET` | High-entropy signing secret of at least 32 bytes. Without it, a single process generates a temporary key. Use the same configured secret across workers. |
| `SOC_ALLOWED_ORIGINS` | Comma-separated browser origins. The defaults cover localhost and 127.0.0.1 on port 5173. |
| `VITE_SOC_API_URL` | Frontend API address, set when building for a different API URL. |
| `SOC_MR_BOT_OLLAMA_MODEL` | Optional installed Ollama model for local AI triage. The offline playbook is available when the model is unavailable. |

The API and live sockets require authentication. Administrators can create analyst
accounts through the authenticated `POST /auth/register` API, and alert deletion is
restricted to administrators. Use HTTPS and WSS when serving traffic beyond loopback.
If reusing a database, review existing accounts and roles.

## Investigate with Mr Bot

Open **Alerts** and choose **Triage with Mr Bot**. It shows the recorded evidence,
verification steps, and missing evidence. The local model receives alert identifiers,
severity, status, risk, and a validated MITRE technique. Raw event contents, alert notes,
hostnames, IPs, and usernames stay out of the prompt. The brief is read-only.

## Verify the build

From the root, run `npm run build` and optionally `npm audit`. From `backend`, install
the test dependencies (`python -m pip install httpx2 pip-audit`), then run
`python -m unittest -v test_security` and `python -m pip_audit -r requirements.txt`.

Maintained by [Yuvraj Singh](https://github.com/Yuvraj-26-k) as a local security
operations lab.
