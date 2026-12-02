# 🛡️ SentinelSOC – Security Operation Center Dashboard

A modern Security Operation Center (SOC) dashboard built using **React**, **FastAPI**, **SQLite**, and **Sysmon**. The project monitors Windows Sysmon events, detects suspicious activities such as **Nmap port scans**, stores them in a database, and visualizes them through a live dashboard.

---

## 📸 Preview

> Add screenshots here after uploading.

```
Dashboard
Alerts
Logs
Threat Activity
MITRE ATT&CK Mapping
Live Event Feed
```

---

# ✨ Features

- ✅ Real-time Windows Sysmon event monitoring
- ✅ Automatic Nmap Port Scan detection
- ✅ Live Security Dashboard
- ✅ Alert Management
- ✅ Security Logs
- ✅ Incident Overview
- ✅ Threat Activity Graph
- ✅ MITRE ATT&CK Mapping
- ✅ SQLite Event Storage
- ✅ REST API using FastAPI
- ✅ Modern React + Tailwind CSS Interface
- ✅ Live Dashboard Updates

---

# 🛠 Tech Stack

## Frontend

- React
- TypeScript
- Tailwind CSS
- Recharts
- Lucide Icons
- Axios

## Backend

- FastAPI
- SQLAlchemy
- SQLite
- Uvicorn

## Detection

- Microsoft Sysmon
- Windows Event Log API
- Python

---

# 📂 Project Structure

```
Security-Operation-Center
│
├── backend
│   ├── app
│   ├── database
│   ├── models
│   ├── routes
│   ├── sysmon
│   └── main.py
│
├── src
│   ├── components
│   ├── pages
│   ├── hooks
│   ├── services1.0
│   └── api
│
└── README.md
```

---

# ⚙️ Installation

## Clone Repository

```bash
git clone https://github.com/YOUR_USERNAME/Security-Operation-Center.git

cd Security-Operation-Center
```

---

## Backend

```bash
cd backend

python -m venv .venv

.venv\Scripts\activate

pip install -r requirements.txt

uvicorn app.main:app --reload
```

---

## Frontend

```bash
npm install

npm run dev
```

---

# 🚀 How It Works

1. Windows Sysmon records process creation events.
2. Python reads Sysmon Event Logs.
3. Events are parsed.
4. Nmap executions are detected.
5. Alerts are stored in SQLite.
6. FastAPI exposes REST APIs.
7. React fetches live data.
8. Dashboard updates automatically.

---

# 🔍 Detection Rules

Currently implemented:

| Tool | Detection |
|------|-----------|
| Nmap | Port Scan Detection |

Example Detection

```
"C:\Program Files (x86)\Nmap\nmap.exe"
```

Mapped to

```
MITRE ATT&CK

Tactic:
Discovery

Technique:
T1046
Network Service Discovery
```

---

# 📊 Dashboard

The dashboard displays

- Total Events
- Critical Alerts
- High Alerts
- Medium Alerts
- Events per Minute
- Security Score
- Protected Endpoints
- Active Threats
- Threat Activity
- Recent Events

---

# 🗄 Database

SQLite stores

- Timestamp
- Event Type
- Severity
- Process Name
- Username
- MITRE Mapping
- Risk Score
- Description

---

# 📌 Future Improvements

- Additional Detection Rules
- PowerShell Detection
- Mimikatz Detection
- Hydra Detection
- SQLMap Detection
- GeoIP Integration
- Email Notifications
- User Authentication
- Threat Intelligence Feed
- Malware Analysis
- Docker Deployment

---

# ⚠ Disclaimer

This project was developed for educational and learning purposes. It demonstrates SOC concepts using Windows Sysmon and does not replace a production SIEM or enterprise Security Operations Center.

---

# 👨‍💻 Author

**Yuvraj Singh**

Cybersecurity Student

Interested in

- Penetration Testing
- SOC Analysis
- Threat Detection
- Digital Forensics
- Python Automation

---

# ⭐ If you like this project

Give the repository a ⭐ on GitHub.

## Local sign-in and security settings

Start with a fresh database for a new installation. From the `backend` directory, create an administrator locally and start the API:

```powershell
python -m app.provision_admin analyst-admin analyst-admin@example.com "SOC Administrator"
python -m uvicorn app.main:app --host 127.0.0.1
```

The provisioning command prompts for the password. Sign in with that account from the Vite UI. Administrators can create analyst accounts through the authenticated `POST /auth/register` API. Only administrators can delete alerts. The API and live sockets require credentials before exposing telemetry. Browser sessions live in memory, so a page reload requires another sign-in.

- `SOC_DATABASE_PATH` selects the SQLite file. Its default is `sentinelsoc.db` in the backend working directory. Keep local data and environment settings out of Git.
- `SOC_JWT_SECRET` can hold a unique, high-entropy signing secret of at least 32 bytes. With no value, a single process generates a temporary key and signs everyone out when it restarts. Set the same secret for every worker if you run multiple workers.
- `SOC_ALLOWED_ORIGINS` accepts a comma-separated list of exact browser origins. Defaults are localhost and 127.0.0.1 on port 5173. Set `VITE_SOC_API_URL` at build time for a different API address. Use HTTPS and WSS when serving traffic beyond loopback.
- If you reuse a database from an older version, review active accounts and administrator roles before exposing the API. Treat any credentials previously committed to Git as exposed and rotate them.

## Mr Bot alert triage

Open **Alerts** and choose **Triage with Mr Bot** on an alert. It returns a read-only brief with recorded evidence, verification steps, and missing evidence. It does not modify alerts or run commands.

For local AI mode, run Ollama on loopback, set `SOC_MR_BOT_OLLAMA_MODEL` to the name of an installed local model, and restart the backend. The model receives numeric identifiers, severity, status, risk, and a validated MITRE technique. Alert notes, raw event contents, hostnames, IP addresses, and usernames stay out of the prompt. If local AI is unavailable, the panel labels and returns its offline playbook. Review either result before taking action.

## Verify the security controls

From the repository root, run `npm audit` and `npm run build`. From `backend`, install test dependencies with `python -m pip install httpx2 pip-audit`. Run `python -m unittest -v test_security` and `python -m pip_audit -r requirements.txt`.

The targeted review used [OWASP Top 10:2025](https://top10.owasp.org/2025/) and covered access control (A01), configuration (A02), dependency advisories (A03), signing keys (A04), and authentication (A07). Deployment configuration and infrastructure need their own review.
