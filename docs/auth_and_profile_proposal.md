# Frontend–Backend Contract Notes: Account Auth & Catalog Endpoints

> Status: Nov 29, 2026. Companion to `app/domain/models.py`, `app/repositories/schema.sql`, and `docs/tech_stack_and_conventions.md`.

---

## 1. Account Management & Login Database Proposal (#5)

Currently, the backend stores one demo user (`demo_user.json`, `monthly_income: 8000000`) and isolates browser sessions via the `session_id` cookie (`sessions` and `profiles` tables in `app/repositories/schema.sql`), with `ProfileOut` returning `{ display_name, monthly_income }`.

The frontend includes a MoMo **Sign In** screen (`frontend/src/components/LoginScreen.tsx`) and displays `wallet_balance`, `phone_number`, and `user_id` on Home and Me tabs (`frontend/src/api/auth.ts`, `profile.ts`).

### Compatible Without Blocking Dec 3
* Today, `frontend/src/api/auth.ts` and `profile.ts` bootstrap from `GET /profile` (with demo fallbacks for `wallet_balance` and `phone_number`) so **nothing breaks** even if the backend remains cookie-based single-demo-user (`USER_001`) through the contest deadline.

### Suggested Schema & API Additions (If Adding Full Multi-User Auth)

1. **SQLite schema (`app/repositories/schema.sql`):**
   * Add `phone_number TEXT NOT NULL`, `password_hash TEXT NOT NULL`, and `wallet_balance INTEGER NOT NULL DEFAULT 0` to `demo_user` (and/or a new `accounts` table keyed by `user_id` with unique `phone_number`), plus `wallet_balance` on `profiles`.
   * Link `sessions` to `user_id TEXT REFERENCES accounts(user_id)`.

2. **Pydantic models (`app/domain/models.py`):**
   * `LoginIn`: `phone_number: str`, `password: str`
   * Extend `ProfileOut` (optional backward-compatible fields): `user_id: str | None = None`, `phone_number: str | None = None`, `wallet_balance: int | None = None`

3. **Routes (`app/api/routes.py`):**
   * `POST /auth/login` -> verifies `phone_number` + `password_hash`, creates/attaches `session_id` cookie, seeds session demo data for that user, and returns profile/session.
   * `POST /auth/logout` -> clears the `session_id` cookie / session row.

---

## 2. Completed Merchants & MCC Listing API (#7)

The shared SQLite database already seeds the `merchants` (19 rows) and `mcc_codes` (15 rows) tables (`data/seed/merchants.json` and `data/seed/mcc.json`). To support dropdown selectors on the frontend without hardcoding backend changes later, the catalog read API has been added on branch `feat/frontend-contract-sync`:

* **`app/domain/models.py`:** `MerchantOut(merchant_id, name, category)` and `MccOut(mcc, description, category)`.
* **`app/repositories/merchants.py`:** `MerchantRepo.list_merchants()` and `MerchantRepo.list_mcc()`.
* **`app/api/deps.py` & `app/api/routes.py`:** `get_merchant_repo()` dependency plus `GET /merchants` and `GET /mcc`.
* **`tests/unit/test_repositories.py`:** Added `test_merchant_and_mcc_listing` verifying the 19 merchants and 15 MCC entries.
* **Integrated with `main` (`app/api/routes.py`):** `@router.get("/merchants")` and `@router.get("/mcc")` sit alongside the 16 skeleton routes cleanly (`18` routes total).
