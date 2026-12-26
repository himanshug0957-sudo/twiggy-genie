# Twiggy Genie — AI Food Ordering over MCP

Twiggy Genie is an end-to-end AI food ordering platform built. It exposes a multi-city commerce backend (120 restaurants, 3,000 dishes) over a **Streamable HTTP Model Context Protocol (MCP)** server and powers **Genie**, a web chat agent that uses the exact same MCP tools with code-enforced guardrails.

---

- Genie Web App: https://twiggy-genie-frontend-five.vercel.app/
- Commerce API & MCP Endpoint: https://twiggy-genie-api-dugh.onrender.com/mcp
- API Docs: https://twiggy-genie-api-dugh.onrender.com/docs

---

## Quick Start (Local Setup)

### 1. Clone & Configure Environment
```bash
git clone <your-repo-url>
cd twiggy-genie
cp .env.example backend/.env
```
Fill in `GROQ_API_KEY` and/or `GEMINI_API_KEY` in `backend/.env`. See `.env.example` for all supported variables.

### 2. Run Backend & MCP Server
```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
# source venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
- Commerce API runs at `http://localhost:8000`
- Streamable HTTP MCP server is mounted at `http://localhost:8000/mcp`

### 3. Run Frontend
Open `frontend/index.html` directly in a browser or serve it via any static server (e.g., `npx serve frontend`).

---

## Authentication & Test Token

### Automated Eval / MCP Bearer Token
Generate a fresh isolated user and bearer token for MCP or API testing:
```bash
curl -X POST http://localhost:8000/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{
    "diet": "veg",
    "allergens": ["peanuts"],
    "city": "Bengaluru",
    "budget": 500
  }'
```
Response:
```json
{ "token": "<bearer_token>" }
```
Use `Authorization: Bearer <bearer_token>` when connecting from Claude Desktop, Cursor, MCP Inspector, or automated eval scripts to `/mcp`.

### Web App Test Login
You can sign up with any email/password directly in the Genie web app, or create a profile via `POST /api/auth/signup`.

---

## Feature Status

### Mandatory (M1–M6)
- [x] M1 Auth & Profile: Signup/login with JWT, per-user isolation, diet (`veg`, `nonveg`, `jain`, `eggetarian`), allergens, city, and default budget.
- [x] M2 Commerce API: 120 restaurants & 3,000 dishes seeded from the dataset; filters (cuisine, veg, price, rating, ETA = prep time + distance travel); closed-restaurant checks; simulated order lifecycle (`PLACED -> ACCEPTED -> PREPARING -> OUT_FOR_DELIVERY -> DELIVERED`).
- [x] M3 MCP Server: Streamable HTTP at `/mcp` with per-user Bearer auth and typed schemas for `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, and `cancel_order`.
- [x] M4 Genie Web Agent: Multi-turn ordering, clarifying questions for ambiguous requests, live cart panel, and mandatory preview + confirmation before placing orders.
- [x] M5 Code-Enforced Guardrails: Allergen blocking, diet enforcement (including Jain/veg), ₹2,000 high-value re-confirmation, prompt-injection stripping on restaurant/dish text, and server-side `confirmation_id` validation.
- [x] M6 Evals: Reproducible end-to-end eval script (`backend/evals/run_evals.py`) covering 40 intents.

### Good-to-Have (G1–G3) & Bonus
- [x] G1: Visible tool-call trace in the chat UI.
- [x] G2: Preference memory / "Repeat my usual" from past orders.
- [x] G3: Live order tracking updates in chat.
- [x] Bonus: Hinglish & Hindi support, voice input/output, time/weather-aware suggestions, and group order sharing.

---

## M6 Evaluation Results

Run command:
```bash
cd backend
python evals/run_evals.py
```

| Metric | Result |
| :--- | :--- |
| Total Intents Run | 40 |
| Task Success | 37 / 40 (92.5%) |
| Constraint Violations | 0 |
| Avg Tool Calls / Turn | 1.80 |
| Avg Latency | 7.45s (with Gemini fallback + retry backoff) |
| Est. Cost | ₹0.00 ($0.00 — Groq/Gemini free tier) |

Key Iteration: Initial evals hit transient `429`/`503` provider errors (80.0% pass rate). Adding an exponential backoff retry wrapper and provider fallback in `agent.py` raised task success to **92.5% (37/40)** with **0 constraint violations**.

---

## AI Usage Log
- AI Tools Used: Gemini (architecture planning, FastAPI/MCP debugging, eval retry wrapper design, documentation drafting).
- Human Ownership: All code was integrated, tested locally, verified against the 40-intent eval suite, and deployed end-to-end by me.
