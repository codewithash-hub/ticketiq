# TicketIQ Enterprise
### AI-Powered Smart Ticketing System

---

## What You Need First

Install these before anything else:

| Tool | Where to get it | How to check |
|---|---|---|
| **Python 3.12** | https://www.python.org/downloads/ | `python --version` |
| **Node.js 18+** | https://nodejs.org | `node -v` |

> **Windows users:** When installing Python, tick **"Add Python to PATH"** before clicking Install.

---

## Project Structure (what's inside the zip)

```
ticketiq/
├── backend/        ← Python API (FastAPI)
├── frontend/       ← Web app (Next.js)
├── scripts/        ← Database setup script
└── README.md       ← You are here
```

---

## Setup — Do This Once

Open a terminal (Command Prompt or PowerShell) and `cd` into the project folder.

---

### Step 1 — Backend (Python API)

```bash
cd backend
```

**Create a virtual environment:**
```bash
python -m venv venv
```

**Activate it:**
```bash
# Windows:
venv\Scripts\activate

# Mac / Linux:
source venv/bin/activate
```

You should see `(venv)` appear at the start of your terminal line.

**Install dependencies:**
```bash
pip install -r requirements.txt
```

**Create your config file:**
```bash
# Windows:
copy .env.example .env

# Mac / Linux:
cp .env.example .env
```

**Optional — add a GROQ AI key** (the app works without it, but AI routing is more accurate with one):

Open `backend/.env` in any text editor and set:
```
GROQ_API_KEY=gsk_your_key_here
```

Get a free key at https://console.groq.com → API Keys → Create Key

---

### Step 2 — Seed the database

Go back to the project root and run:

```bash
# Windows — from the ticketiq folder:
cd ..
python scripts/seed_data.py
```

You should see `✅ SEED COMPLETE` at the end. This creates all users, departments, and sample tickets.

---

### Step 3 — Frontend (Web App)

Open a **new terminal window**, go to the project folder, then:

```bash
cd frontend
npm install
```

---

## Running the App

You need **two terminal windows** open at the same time.

**Terminal 1 — Backend:**
```bash
cd backend
venv\Scripts\activate
uvicorn app.main:app --reload --port 8000
```

Wait until you see: `✅ TicketIQ Enterprise API started`

**Terminal 2 — Frontend:**
```bash
cd frontend
npm run dev
```

Wait until you see: `✓ Ready on http://localhost:3000`

**Then open your browser:** http://localhost:3000

---

## Login Credentials

Click any demo account button on the login page, or type manually:

| Role | Email | Password | What they see |
|---|---|---|---|
| **Admin** | admin@ticketiq.com | Admin@1234 | Full system — all tickets, all users, analytics |
| **AI Intern** | ai.intern@ticketiq.com | Agent@1234 | HR tickets only |
| **IT Support** | it.agent@ticketiq.com | Agent@1234 | IT + Finance tickets |
| **Jr Operations** | ops.agent@ticketiq.com | Agent@1234 | Operations tickets |
| **Employee (HR)** | employee@ticketiq.com | Employee@1234 | Submit & track own tickets |
| **Employee (IT)** | it.employee@ticketiq.com | Employee@1234 | Submit & track own tickets |
| **Employee (Finance)** | finance.employee@ticketiq.com | Employee@1234 | Submit & track own tickets |
| **Employee (Ops)** | ops.employee@ticketiq.com | Employee@1234 | Submit & track own tickets |

---

## How It Works

When an employee submits a ticket, the AI reads the title and description and automatically routes it to the right department and agent — no manual sorting needed.

- HR tickets → AI Intern
- IT tickets → IT Support Technician
- Finance tickets → IT Support Technician
- Operations tickets → Junior Operations

Without a GROQ key, it falls back to keyword matching (still works, just less smart).

---

## Troubleshooting

**`venv\Scripts\activate` not working on Windows PowerShell**
→ Run this first: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`
→ Then try activate again

**`pip install` fails with "Microsoft Visual C++ required"**
→ You're on Python 3.13 or 3.14 — install Python **3.12** instead from python.org

**Backend starts but login says "Invalid credentials"**
→ You skipped or the seed failed — re-run `python scripts/seed_data.py` from the project root
→ Make sure you see `✅ SEED COMPLETE` before trying to log in

**`uvicorn: command not found`**
→ Your venv isn't activated — run `venv\Scripts\activate` first

**`npm run dev` fails**
→ Run `npm install` inside the `frontend/` folder first

**Port 8000 already in use**
→ Something else is running on 8000 — kill it or change `--port 8000` to `--port 8001`
→ If you change it, also update `frontend/.env.local`: set `NEXT_PUBLIC_API_URL=http://localhost:8001/api/v1`

**Port 3000 already in use**
→ Next.js will automatically try 3001, 3002, etc. — check your terminal for the actual URL

---

## API Explorer

With the backend running, open: http://localhost:8000/api/v1/docs

All endpoints are listed there. You can test them directly in the browser.
