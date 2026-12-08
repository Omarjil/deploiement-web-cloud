# CmdLens AI

A small single-page web app that explains or generates Linux, Docker,
AWS CLI and Nginx/systemd commands — and flags risky ones. A developer
tool, not a chatbot.

**It never executes any command.** It only asks an LLM (Groq) to explain
or generate one, shows it with a risk badge, a safer preview, and a
token-by-token breakdown.

## How it works

```
Browser (static/index.html — Tailwind CDN + vanilla JS, no build step)
        │  fetch /api/analyze, /api/health
        ▼
FastAPI (main.py, uvicorn, 1 worker)
  ├─ GET  /            → the page
  ├─ GET  /api/health  → hostname, OS, CPU %, memory %, uptime, last latency
  └─ POST /api/analyze → Groq chat completions (JSON schema, strict)
        │  safety net: dangerous patterns are forced to "High Risk"
        ▼
Groq — openai/gpt-oss-120b (GROQ_MODEL env, reasoning_effort "low")
```

- Input is limited to 2000 characters; each IP is limited to
  10 requests/minute (in memory).
- The server-side safety net pattern-checks the returned command
  (`rm -rf`, `mkfs`, `dd of=`, fork bomb, `curl|sh`, `chmod -R 777`,
  `terraform destroy`, `aws terminate/delete`, `docker system prune`)
  and forces "High Risk" even if the model says otherwise.
- No database, no CORS. Sign-in is AWS Cognito (free tier) — see
  below. All AI and user text is rendered with `textContent`, never
  `innerHTML`.
- Copy works over plain HTTP (textarea + `execCommand("copy")` fallback).

## Run locally

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env   # put your own GROQ_API_KEY in .env (never commit it)
.venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000
# open http://127.0.0.1:8000/
```

Without a key the app still starts and serves the page and
`/api/health`; `/api/analyze` returns a clear JSON error
(`GROQ_API_KEY is not configured on the server`, HTTP 503) instead
of crashing.

`requirements.txt` is hash-locked (every package pinned with
SHA256 hashes, including transitive dependencies) and the Docker
build installs it with `--only-binary :all: --require-hashes`.
To regenerate it after changing `requirements.in`:
`pip-compile --generate-hashes requirements.in` (needs pip-tools).

## Bring your own key (BYOK)

Visitors can paste their own Groq API key in the sidebar instead of
relying on a server-side key — that is how the demo works with no key
configured on the server.

- Type the key into the **Groq API key (BYOK)** box and click **Save**.
  The key is stored only in that browser's `localStorage` and is sent
  with each analysis as the `X-Groq-API-Key` header. The sidebar shows
  "Using your key" while one is saved.
- **Clear** removes the key from `localStorage` and empties the box.
- The server never stores the key and never logs it. If no visitor key
  is sent, the server falls back to its own `GROQ_API_KEY` from `.env`
  ("Using server key"); if neither exists, `/api/analyze` returns the
  clear 503 error above.
- Get a free key at console.groq.com. Note the demo runs over plain
  HTTP, so the key travels unencrypted on the network — use a key you
  can revoke or regenerate afterwards.

## Authentication (AWS Cognito, free tier)

Every analysis requires a signed-in account. Auth is an AWS Cognito
User Pool — the free tier covers 50,000 monthly active users, and no
other AWS service is involved.

- **Sign up:** enter your email and a password. Cognito emails you a
  confirmation code; enter it to confirm the account.
- **Sign in:** email + password. The app returns Cognito tokens to the
  browser (stored in `localStorage`); every `/api/analyze` request
  sends `Authorization: Bearer <id_token>`.
- The server verifies each token against the pool's public keys (JWKS),
  checking the signature, issuer, expiry, `token_use` (id or access)
  and audience/client id. Tokens are never logged.
- **No token / bad token** → clear JSON 401. **Sign-in not configured**
  (env vars missing) → the app still starts, but `/api/analyze`
  returns a clear 503. `GET /api/health` stays public.
- Server settings (in `.env`): `COGNITO_REGION`,
  `COGNITO_USER_POOL_ID`, `COGNITO_APP_CLIENT_ID`. The app client has
  **no secret**, so no AWS credential is ever stored in the app.
- BYOK is unchanged: the Groq key is separate from the sign-in, and
  still lives only in the visitor's browser.

## Deploy on Ubuntu 24.04, t3.micro (EC2)

```bash
# 1. On the instance:
sudo apt update && sudo apt install -y docker.io docker-compose-v2
sudo usermod -aG docker ubuntu   # log out and back in for the group to apply

# 2. Copy the code onto the instance (from your machine):
scp -r . ubuntu@<EC2_PUBLIC_IP>:~/cmdlens-ai

# 3. On the instance, create the env file with your own key:
cd ~/cmdlens-ai
cp .env.example .env
nano .env    # set GROQ_API_KEY=... (your own key, never shared)

# 4. Build and start:
sudo docker compose up -d --build
curl http://127.0.0.1/api/health
# open http://<EC2_PUBLIC_IP>/ in a browser
```

Security group: port **80 from anywhere** (`0.0.0.0/0`), port **22
only from your IP**. No Nginx, no HTTPS.

`/api/health` shows the EC2 host's hostname and OS (not the
container's) because docker-compose mounts `/etc/os-release` and
`/etc/hostname` read-only into the container.

## Troubleshooting

- `GROQ_API_KEY is not configured` — you forgot step 3, or the `.env`
  file is not in the same folder as `docker-compose.yml`. Restart with
  `sudo docker compose up -d` after fixing it.
- Groq 429 — the free tier rate limit. The error tells you how long
  to wait; wait, then try again.
- Page loads but analyses fail — check the container logs:
  `sudo docker compose logs -f`
- Port 80 already in use — stop whatever is listening there, or change
  the `"80:8000"` mapping in `docker-compose.yml`.
- Container unhealthy — `sudo docker compose ps` and `logs` will show
  whether the healthcheck (`/api/health`) is failing.

## Terminate the instance (when the demo is over)

```bash
sudo docker compose down
```
Then in the AWS Console: EC2 → Instances → select the instance →
Instance state → Terminate. That stops all billing for it.

## Test status (honest)

Tested on 2026-12-07 (see the demo notes): health endpoint and page
load, missing-key error, input validation, rate limiting, the safety
net (unit-tested, `rm -rf /` and the other patterns force High Risk),
and the Docker build all pass. The Groq model + JSON schema were
verified through the Groq API (model `openai/gpt-oss-120b` exists and
returns schema-valid JSON for the dangerous `rm -rf` example).
**Not tested end-to-end with a real key:** the FastAPI → Groq wiring
and the 4 in-app suggestions through the app itself — that needs a
real `GROQ_API_KEY` in `.env` on the machine running the app.
