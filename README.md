# SentinelTrap AI — TN Police Hackathon 2027

**100% Local / Sovereign Agentic AI-Powered Interactive Honeypot Platform** designed for the **Tamil Nadu Police Cyber Crime Wing**.

- **Hackathon Track:** Agentic AI-Powered Interactive Honeypots for Cybercrime Suspect Identification and Profiling
- **Execution Mode:** 100% Offline / Local (zero external cloud API leaks; uses local Ollama with graceful rule-based fallback)
- **Languages Supported:** English, Tamil (`தமிழ்`), Tanglish, Hindi (`हिन्दी`), Hinglish
- **Forensic Alignment:** SHA-256 evidence hashing & tamper-evident chained audit logs aligned with **BSA 2023 Section 63**
- **Legal Mapping:** **BNS 318(4)**, **BNS 319(2)**, **BNS 308(2)**, **IT Act 66D**, **IT Act 66C** (with legacy IPC 420 / 419 / 384 cross-reference notes)

> **Ethical & Safety Notice:** This MVP strictly uses **synthetic / simulated datasets** for testing and hackathon demonstrations. Do not connect this tool to real live targets or unauthorized external accounts.

---

## Architecture Overview

```text
sentineltrap-ai/
├── .env.example              # Local config template (Ollama URL, model, DB path)
├── requirements.txt          # Python dependencies
├── run_all.bat               # Windows 1-click launcher (FastAPI + Streamlit)
├── data/
│   ├── sample_scams.json     # Synthetic Tamil, Tanglish, Hinglish, Hindi & English scripts
│   └── legal_rules.json      # BNS 2023, IT Act & legacy IPC mapping rules
├── backend/
│   ├── config.py             # Environment configuration loader
│   ├── db.py                 # SQLite 4-table schema & CRUD (cases, messages, extracted_iocs, audit_logs)
│   ├── forensics.py          # SHA-256 hashing, chained audit logs & BSA 2023 dossier exporter
│   ├── nlp_extractor.py      # Regex + optional Ollama IoC extractor (UPI, Phone, Bank/IFSC, URL, Crypto)
│   ├── legal_mapper.py       # Automated BNS / IT Act / IPC statutory mapping engine
│   ├── triage_engine.py      # Explainable Composite Risk Score (1–100) calculator
│   ├── graph_engine.py       # NetworkX cross-case entity correlation & syndicate clustering
│   ├── agent_workflow.py     # LangGraph stateful honeypot persona agent + offline fallback
│   └── main.py               # FastAPI REST API entrypoint
├── telegram_bot/
│   └── bot.py                # Optional sandboxed Telegram bot adapter
└── dashboard/
    └── app.py                # 4-Tab Streamlit Officer Command Center Dashboard
```

---

## Quick Setup (Windows PowerShell)

### 1. Create Virtual Environment & Install Dependencies
```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
Copy-Item .env.example .env
```
*(Or using `uv`: `uv venv .venv` and `uv pip install -r requirements.txt`.)*

### 2. Optional: Start Local Ollama LLM
```powershell
ollama serve
ollama pull llama3
```
*(You can also use `ollama pull mistral` and update `OLLAMA_MODEL=mistral` in `.env`.)*

> **Demo Resilience:** If Ollama is stopped or not installed, `agent_workflow.py` automatically falls back to smart multilingual rule-based persona responses so live demonstrations never crash.

### 3. Launch SentinelTrap AI
Double-click **`run_all.bat`**, or run both services manually:
```powershell
# Terminal 1 — FastAPI Backend
.\.venv\Scripts\python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload

# Terminal 2 — Streamlit Officer Dashboard
.\.venv\Scripts\python -m streamlit run dashboard/app.py --server.port 8501
```

Open:
- **Officer Command Center:** http://127.0.0.1:8501
- **FastAPI Swagger Docs:** http://127.0.0.1:8000/docs

### 4. First Demo Run (1-Click Seed)
Inside the Streamlit sidebar, click **Seed Demo** to populate 5 synthetic multilingual scam cases across Telegram and WhatsApp. Overlapping synthetic UPI handles (`demo.taskpay@okaxis`) and phone numbers (`+919000011122`, `+919000055566`) immediately light up the **Syndicate Graph & Cross-Case Links** tab!

---

## Key REST API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Backend health & local Ollama status |
| `POST` | `/api/demo/seed?reset=false` | Load synthetic demo cases from `data/sample_scams.json` |
| `POST` | `/api/chat/simulate` | Send scammer message → honeypot reply, IoCs, risk score, legal sections |
| `GET` | `/api/cases` | List all cases sorted by `risk_score DESC` + dashboard KPIs |
| `GET` | `/api/cases/{case_id}` | Full transcript, SHA-256 hashes, IoCs, integrity checks, audit trail |
| `POST` | `/api/cases/{case_id}/hitl-verify` | Officer approves/updates legal sections & marks case verified |
| `POST` | `/api/cases/{case_id}/kill` | Trigger/release per-case Kill-Switch |
| `GET` | `/api/graph` | NetworkX correlation graph nodes, edges & syndicate clusters |
| `GET` | `/api/cases/{case_id}/export?format=html\|markdown\|json` | Download Court-Ready Evidentiary Dossier with SHA-256 seal |

---

## Run with Docker Compose (Linked Frontend + Backend)
Both containers are pre-wired over the private `sentineltrap-net` bridge network:
- **Streamlit Dashboard** connects internally to `http://backend:8000` (`BACKEND_URL`) while exposing browser links via `http://127.0.0.1:8000` (`PUBLIC_BACKEND_URL`).
- **FastAPI Backend** persists SQLite evidence in `./data/sentineltrap.db` via bind mount and exposes healthchecks before the dashboard starts.

```powershell
# Default stack (connects to host Ollama if running, else smart offline fallback)
docker compose up --build

# Optional: also start Ollama inside Docker
docker compose --profile ollama up --build
```

Open:
- **Officer Command Center:** http://127.0.0.1:8501
- **FastAPI Swagger Docs:** http://127.0.0.1:8000/docs

---

## Deploy on Render (1-Click Blueprint — Docker)
A ready-to-deploy **`render.yaml`** + **`start.sh`** runs both linked FastAPI (`127.0.0.1:8000` internal) and Streamlit (`0.0.0.0:$PORT` public) inside a single Render Web Service (works on Render's **Free** tier!).

1. Push this project to a GitHub repository:
   ```powershell
   git init
   git add .
   git commit -m "SentinelTrap AI - TN Police Hackathon 2027"
   git branch -M main
   git remote add origin https://github.com/<your-username>/<your-repo>.git
   git push -u origin main
   ```
2. Open https://dashboard.render.com → **New** → **Blueprint** → select your GitHub repo.
3. Render reads `render.yaml` automatically. Set your secret environment variables (`CHIEF_PASSWORD`, `POLICE_PASSWORD`, `CHIEF_REGISTRATION_CODE`; optional `TELEGRAM_BOT_TOKEN`).
4. Click **Apply** — Render builds `Dockerfile` and launches your live HTTPS portal!

> **Note:** On Render's free tier, local disk files (`data/sentineltrap.db`, `exports/`) are ephemeral across redeploys (`AUTO_SEED_DEMO_DATA=true` reloads the 5 synthetic demo cases automatically on startup). Use only **synthetic demo data** on public deployments.

---

## Optional Sandboxed Telegram Adapter
1. Create a test bot via `@BotFather` and paste its token into `TELEGRAM_BOT_TOKEN` in `.env`.
2. Ensure FastAPI is running on `http://127.0.0.1:8000`.
3. Run:
   ```powershell
   .\.venv\Scripts\python telegram_bot/bot.py
   ```
Commands inside Telegram: `/start`, `/newcase`, `/status`, `/kill`.

---

## Developed By
- **Developers:** **MAYANDI KARTHIK RAJAN S**, **KRISHNARAJA S**
- **HOD of ECE:** **R RAJA MANI**
