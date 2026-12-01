# EC2 Deployment Guide (Docker + Nginx)

This guide deploys the MoMo Spending Assistant on a single AWS EC2 instance using Docker Compose.

## Architecture

1. **Two-stage `Dockerfile`**:
   - `builder`: installs production Python dependencies into `/app/.venv` using `uv`.
   - `runtime`: clean `python:3.12-slim` image containing `/app/.venv`, `app/`, `data/`, `scripts/`, and prebuilt `frontend/dist/`.
2. **Single-worker FastAPI + SQLite (`app`)**:
   - Seeds reference data safely on startup (`python -m scripts.seed`) and runs `uvicorn app.main:app --workers 1`.
   - Stores SQLite at `DB_PATH=/var/lib/momo/app.db` on the `momo_db` Docker volume so `/app/data/seed/` is preserved and user session transactions survive container restarts.
3. **Nginx reverse proxy (`nginx`)**:
   - Listens on port `80`, forwards traffic to `app:8000`, and applies IP rate limiting (`20 req/s`, `burst=40`) to protect against accidental traffic spikes.

---

## 1. Cost Protection First (Do This Before Launching)

- **AWS Budgets alarm**: In AWS Console -> **Billing and Cost Management -> Budgets -> Create budget -> Zero spend budget** (or Monthly cost budget of **$1.00**) with your email alert.
- **Keep `LLM_DAILY_CALL_CAP` low** in `.env` (default `200`, or `100` for demo testing). If you only want deterministic recorded responses with **$0 AI cost**, leave `RUN_MODE=replay`.
- **Instance size**: Use `t2.micro` or `t3.micro` (1 GB RAM). `frontend/dist/` is already committed in Git, so EC2 never runs `npm run build`.

---

## 2. Security Group Rules

In EC2 Console -> **Security Groups -> Inbound rules**:

| Type | Port | Source | Purpose |
| --- | --- | --- | --- |
| SSH | `22` | **My IP** | SSH access only from your machine |
| HTTP | `80` | `0.0.0.0/0` | Public demo access via Nginx |

Do **not** open port `8000` publicly; only Nginx talks to `app:8000` over Docker's internal network.

---

## 3. Fixed URL (Keep Your Public IP After Stop/Start)

Without an Elastic IP, stopping and starting EC2 assigns a new public IP every time.

1. In EC2 Console -> **Network & Security -> Elastic IPs -> Allocate Elastic IP address**.
2. Select the allocated IP -> **Actions -> Associate Elastic IP address** -> pick your EC2 instance.
   - Cost note: AWS gives an Elastic IP **free while attached to a running instance**, and charges ~$0.005/hour (~$3.60/month) if left unattached or attached to a stopped instance. Always **Release** it after the demo ends.
3. Optional readable domain name (free):
   - **Zero setup**: replace dots with dashes and append `.sslip.io` -> `http://13-214-55-10.sslip.io` (works automatically, no DNS setup).
   - **Custom free subdomain**: create a free subdomain on [DuckDNS](https://www.duckdns.org/) (e.g. `momo-demo.duckdns.org`) and point it to your Elastic IP.
   - **Your own domain**: add an `A` record (`demo.yourdomain.com -> <ELASTIC_IP>`).

---

## 4. Install Docker on EC2

SSH into your EC2 instance, then run the commands for your OS:

### Option A: Ubuntu 22.04 / 24.04

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl git
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc

echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
sudo usermod -aG docker "$USER"
```

Log out and SSH back in once so `docker` runs without `sudo`.

### Option B: Amazon Linux 2023

```bash
sudo dnf update -y
sudo dnf install -y docker git
sudo systemctl enable --now docker
sudo usermod -aG docker "$USER"

sudo mkdir -p /usr/local/lib/docker/cli-plugins
sudo curl -SL "https://github.com/docker/compose/releases/latest/download/docker-compose-linux-$(uname -m)" \
  -o /usr/local/lib/docker/cli-plugins/docker-compose
sudo chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
```

Log out and SSH back in once, then verify with `docker compose version`.

---

## 5. Deploy the App

```bash
git clone <YOUR_REPO_URL> Momo
cd Momo
git checkout <YOUR_BRANCH>   # e.g. main or feat/transaction-page
```

Create `.env` for configuration (never commit `.env` to Git):

```bash
cp .env.example .env
nano .env
```

- For **zero-cost recorded demo** (no API keys needed): set `RUN_MODE=replay`.
- For **live AI demo**: set `RUN_MODE=live`, set `LLM_PROVIDER_ORDER=gemini` (or `bedrock,gemini`), and fill `GEMINI_API_KEY` + `GEMINI_MODEL` (or `BEDROCK_MODEL_ID` + `BEDROCK_REGION`). Note that `app/config.py` reads `BEDROCK_REGION` (default `ap-southeast-1`).

Build and start the stack:

```bash
docker compose up -d --build
```

Check container status and logs:

```bash
docker compose ps
docker compose logs -f app
```

Open `http://<YOUR_ELASTIC_IP>` (or `http://<IP-WITH-DASHES>.sslip.io`) in your browser.

---

## 6. Common Operations

- **Redeploy after pushing new code**:
  ```bash
  git pull && docker compose up -d --build
  ```
- **Verify Nginx health locally on EC2**:
  ```bash
  curl -i http://localhost/nginx-health
  ```
- **Reset the SQLite database completely** (destroys saved sessions):
  ```bash
  docker compose down -v
  docker compose up -d
  ```
- **Teardown after Dec 3 (avoid ongoing AWS charges)**:
  1. `docker compose down`
  2. In AWS EC2 Console: **Terminate** the EC2 instance (not just Stop, if you no longer need it).
  3. In AWS EC2 Console -> **Elastic IPs**: **Disassociate** and **Release** your Elastic IP address.
