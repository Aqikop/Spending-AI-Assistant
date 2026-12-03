# MoMo Auto Spending Categorization

Assigns a spending category to every MoMo payment, so users can track their budget without tagging by hand. Built for the MoMo TechDay 2026 Tech Contest. Team: D8S (TD26-V99AER). Read-only: it never moves money.

Most payments carry a merchant ID or an MCC code, and a lookup labels them. The hard case is a personal QR or P2P transfer with neither. Only that case goes to the AI. The AI proposes a category, then code decides whether to trust it.

> **All data is simulated.** Every user, receiver, account number, merchant, voucher and transaction in this repository is invented for the demo. No real MoMo data is used.

## What it does

1. **Label each payment.** Order: merchant ID, then MCC, then the user's saved choices, then the AI step. The first step that can answer stops the chain.
2. **AI step (hard cases only).** The AI sees the payment plus clues computed by code (time, amount, name and message hints). It may call one tool, `get_receiver_fingerprint`, at most once per transaction, to read anonymous aggregated crowd data about the receiver: how many distinct senders paid it and which categories they chose. So one transaction costs at most 2 AI calls.
3. **Policy guard.** The AI proposes, code decides. The guard reads the crowd numbers from the database, never from the AI's answer, and lowers the confidence when the evidence is thin or contested. A Low result forces `category = null`, and the transaction waits for the user.
4. **Learn from taps.** A tap always goes into that user's memory, so the same receiver is labeled instantly next time. A tap enters the shared crowd data only if the receiver would still look healthy with it included, so one wrong tap cannot spread.
5. **Spending advice.** From the category totals (this month against last month), the AI suggests which cuttable categories to trim and picks vouchers. Code validates the answer before it is shown: no fixed costs (Housing & Rent, Bills & Utilities, Health & Education), only voucher ids on the list, at most 3 vouchers, and every percentage or thousand-grouped amount in the text must appear in the summary.

States shown in the UI: `AUTO_LABELED`, `SUGGESTED` (an auto-label with `is_suggested`), `UNCLASSIFIED`, `USER_LABELED`.

Categories: Food & Drink, Groceries & Market, Transport, Shopping, Entertainment & Outdoor, Bills & Utilities, Housing & Rent, Health & Education, Personal transfer, Other.

### The four demo scenarios

| Scenario | Crowd data (simulated) | Expected result |
|---|---|---|
| Clear evidence | 38 senders, 71% Food & Drink | `AUTO_LABELED`, Food & Drink |
| Weak evidence | 6 senders, scattered | `UNCLASSIFIED`, the user is asked |
| Conflicting labels | 30 senders, split 38/34/28 | `UNCLASSIFIED`, nothing spreads |
| Cold start | receiver never seen | `UNCLASSIFIED` |

### Guard thresholds shipped (`app/config.py`)

| Setting | Value | Effect |
|---|---|---|
| `SCORE_HIGH` / `SCORE_MEDIUM` | 0.80 / 0.50 | AI score to High / Medium / Low |
| `MIN_SENDERS_ASK` | 10 | fewer distinct senders: capped at Low |
| `CONFLICT_MARGIN` | 0.15 | top two categories closer than this: capped at Low |
| `MIN_SENDERS_HIGH` / `MIN_AGREEMENT_HIGH` | 15 / 0.60 | below either: capped at Medium |
| `PROMOTION_MIN_SENDERS` / `PROMOTION_MIN_AGREEMENT` | 6 / 0.60 | a tap enters the crowd data (lowered for the demo) |
| `UNCLASSIFIED_AGING_DAYS` | 7 | an unclassified item becomes an `Other` suggestion |
| `ADVICE_MIN_LABELED` / `ADVICE_MAX_UNCLASSIFIED_SHARE` | 20 / 0.30 | minimum data for advice |
| `ADVICE_MAX_VOUCHERS` | 3 | vouchers per advice |

Terms are defined in [CONTEXT.md](CONTEXT.md).

## Run it

Requires Python 3.12 or newer. The frontend is already built in `frontend/dist`, so Node is not needed to run.

### Replay mode: no API key

```bash
uv sync
uv run python -m scripts.seed
RUN_MODE=replay uv run uvicorn app.main:app --port 8000
```

On Windows PowerShell, set the variable first: `$env:RUN_MODE="replay"`.

Open http://localhost:8000. API docs are at http://localhost:8000/docs.

Without uv: `pip install -r requirements.txt`, then run the last two commands with `python -m` in place of `uv run`.

Replay mode returns recorded AI answers for the four scenarios and for the advice block. **A custom transaction that no lookup can label returns "AI required" (HTTP 503) in replay mode.** There is no rules fallback by design: when the AI is not available, nothing is saved and the user is told so.

### Live mode: real AI calls

```bash
cp .env.example .env     # then set RUN_MODE=live, GEMINI_API_KEY, GEMINI_MODEL, LLM_PROVIDER_ORDER=gemini
uv run uvicorn app.main:app --port 8000
```

Live mode refuses to start without a model id for every provider in `LLM_PROVIDER_ORDER`. The default order is `gemini,bedrock` and Bedrock is not implemented, so set `LLM_PROVIDER_ORDER=gemini`. With Docker, put the same variables in a `.env` file next to `docker-compose.yml`. A daily call cap (`LLM_DAILY_CALL_CAP`, default 200) limits spend, and the cap and the response cache live in memory.

Provider note: the provider chain in the design is Gemini, then Bedrock. **Only Gemini is implemented.** `app/llm/providers/bedrock.py` is a placeholder, and `boto3` is declared but not used.

To re-record the replay answers: set a key, then `uv run python -m scripts.prewarm`.

### Docker (single small VM)

```bash
docker compose up -d --build
```

Defaults to `RUN_MODE=replay`. It runs one worker on purpose: sessions live in a SQLite file (WAL), and several instances would each have their own file. See [docs/ec2_deploy.md](docs/ec2_deploy.md).

### Checks

```bash
uv run pytest
uv run ruff check .
uv run mypy .
```

## Data and privacy

- Each browser gets a cookie session with its own copy of the demo month. Sessions never see each other's data, and `POST /reset` restores the demo month.
- "Today" in the demo is fixed at **2026-11-25** (`data/seed/meta.json`), so "this month" and "last month" do not drift.
- Crowd data is anonymous and aggregated per receiver over the last 30 days: counts, shares, typical amounts, peak hours. It never contains another user's raw message. Only receivers without a merchant ID or MCC use it.
- **The AI decisions inside the pre-loaded demo history are hand-written and pre-seeded. They are simulated, not logged engine runs.** Decisions made when you press a scenario button or submit a transaction are real engine output (live) or recorded engine output (replay).
- The API key stays on the server. No secrets are committed.

## Open-source software used

Backend (Python): FastAPI, Uvicorn, Pydantic and pydantic-settings, google-genai (Gemini client), SQLite (Python standard library). Dev and test: pytest, ruff, mypy, httpx. Packaging: uv.

Frontend: React, React DOM, lucide-react (icons), Tailwind CSS, Vite, TypeScript.

Deployment: Docker, nginx.

The project is released under the MIT License (see [LICENSE](LICENSE)).

## AI tools used

- **AI in the product:** Google Gemini, through the `google-genai` client. Model id: `gemini-3.5-flash-lite` (the `GEMINI_MODEL` value used for the recordings).
- **AI coding assistants used while building:** Claude (web version) and Gemini (Antigravity agent), used to help write and review code, tests and documentation.

## Repository map

```
app/            FastAPI backend: api, services, pipeline (chain, guard), engines (live, replay),
                llm (gateway, cache, budget, providers), advice, repositories, domain
frontend/       React UI (built output committed in frontend/dist)
data/seed/      simulated demo data (see its README)
data/recorded/  recorded AI answers for replay mode
scripts/        seed.py, prewarm.py, validate_seed.py, smoke_live.py
tests/          unit and scenario tests
docs/           design documents
```
