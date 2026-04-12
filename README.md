# The Seer — Telegram Crypto Call Tracker

Track and grade every crypto call in your Telegram groups. See hit rates, multipliers, live prices, and ATH data in a clean trading-terminal dashboard.

---

## Features

| Feature | Detail |
|---|---|
| **Telegram OAuth** | Log in with your phone number via Telegram MTProto (read-only) |
| **Auto-scraping** | Scans all your group/channel messages for contract addresses and tickers |
| **Hit rate analytics** | Per-chat, per-timeframe (1d / 3d / 7d / 30d) breakdown |
| **Multiplier buckets** | <2x (avg max shown), 2x, 5x, 10x, 25x, 50x, 100x |
| **Live prices** | WebSocket feed — prices refresh every 30 s via DexScreener |
| **ATH tracking** | Tracks the highest multiplier each call ever reached |
| **Multi-chain** | EVM (ETH / BSC / Base / Arbitrum / …) + Solana |

---

## Architecture

```
The Seer
├── backend/          FastAPI + Telethon + Celery
│   ├── app/
│   │   ├── core/       config, database, security (JWT + Fernet encryption)
│   │   ├── models/     SQLAlchemy models (User, TelegramSession, TelegramChat, CryptoCall, PriceSnapshot)
│   │   ├── schemas/    Pydantic request/response schemas
│   │   ├── api/        REST routes + WebSocket
│   │   ├── services/   Telegram client, DexScreener oracle, message parser, analytics engine
│   │   └── tasks/      Celery workers (scrape + price update)
│   └── requirements.txt
├── frontend/         Next.js 14 + TypeScript + Tailwind
│   └── src/
│       ├── app/      App Router pages (auth + dashboard)
│       ├── components/
│       ├── lib/      API client, auth store, utilities
│       └── types/
└── docker-compose.yml
```

---

## Quick Start

### 1. Prerequisites

- Docker + Docker Compose
- Telegram API credentials from **https://my.telegram.org/apps**

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` and set:
- `TELEGRAM_API_ID` — from my.telegram.org
- `TELEGRAM_API_HASH` — from my.telegram.org
- `SECRET_KEY` — `openssl rand -hex 32`
- `ENCRYPTION_KEY` — `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`

### 3. Run

```bash
docker compose up --build
```

| Service | URL |
|---|---|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |

### 4. First use

1. Register an account at http://localhost:3000/register
2. Go to **Telegram** tab → enter your phone number
3. Enter the code from your Telegram app (+ 2FA password if enabled)
4. Go to **Chats** → enable **Monitor** on any groups you want tracked
5. Return to **Dashboard** to see analytics as data accumulates

---

## Development (without Docker)

### Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Start PostgreSQL + Redis (or adjust DATABASE_URL / REDIS_URL in .env to local instances)
uvicorn app.main:app --reload

# Celery worker (separate terminal)
celery -A app.tasks.celery_app worker --loglevel=info -Q default,prices,scrape

# Celery beat scheduler (separate terminal)
celery -A app.tasks.celery_app beat --loglevel=info
```

### Frontend

```bash
cd frontend
npm install
npm run dev   # http://localhost:3000
```

---

## How It Works

### Token Detection

The message parser scans for:
- **EVM contract addresses** — `0x` + 40 hex chars (e.g. `0xdead...beef`)
- **Solana addresses** — base58, 32–44 chars
- **Dollar-sign tickers** — `$PEPE`, `$WIF`, etc.
- **Explicit labels** — `CA: <address>`, `contract: <address>`

Detected addresses are validated against **DexScreener** to confirm they are real tokens with liquidity.

### Price Tracking

- Prices are fetched from **DexScreener** (free, no key needed)
- The call's market cap at the time it was detected is stored as the baseline
- Multiplier = `current_mcap / call_mcap`
- ATH multiplier is updated every price cycle
- Live WebSocket pushes updates to connected browsers every 30 s

### Hit Rate Calculation

For a given chat and timeframe (e.g. 7 days), all calls made in the last N days are bucketed by their ATH multiplier:

| Bucket | Condition |
|---|---|
| <2x | ATH multiplier < 2 (shows average peak) |
| 2x | ATH ≥ 2x |
| 5x | ATH ≥ 5x |
| 10x | ATH ≥ 10x |
| 25x | ATH ≥ 25x |
| 50x | ATH ≥ 50x |
| 100x | ATH ≥ 100x |

---

## API Reference

Swagger UI available at **http://localhost:8000/docs** when running.

Key endpoints:

```
POST /api/auth/register
POST /api/auth/login
GET  /api/auth/me

POST /api/telegram/send-code
POST /api/telegram/verify-code
GET  /api/telegram/session
GET  /api/telegram/chats
PATCH /api/telegram/chats/{id}/monitoring

GET  /api/chats/{chatId}/calls
GET  /api/analytics/chats/{chatId}?timeframe=7d
GET  /api/analytics/overview?timeframe=7d

WS   /ws/prices?token=<jwt>
```

---

## Notes

- **Telegram sessions** are stored AES-encrypted (Fernet) in the database. The raw session string is never exposed via API.
- We read messages only — The Seer never sends, deletes, or modifies anything in your Telegram.
- Scraping runs **hourly** via Celery Beat; price updates run every **5 minutes**.
- For high-volume groups you may want to increase Celery worker concurrency.
