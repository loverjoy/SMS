# Deploy to Cloudflare

This app runs on **Cloudflare Containers** (Docker + Worker router). Flask is served by Gunicorn inside a container; a Worker forwards all HTTP traffic to it.

## Prerequisites

1. **Cloudflare account** with Workers Paid plan (Containers are in beta; see [Cloudflare Containers docs](https://developers.cloudflare.com/containers/)).
2. **Docker** running locally (`docker info` should succeed).
3. **Node.js 18+** and npm.
4. **PostgreSQL** database reachable from Cloudflare (e.g. [Neon](https://neon.tech), [Supabase](https://supabase.com), or Cloudflare Hyperdrive).

SQLite is **not** supported in production containers (ephemeral filesystem).

## One-time setup

```bash
# From the repo root
npm install

# Log in to Cloudflare
npx wrangler login
```

Create a PostgreSQL database and note the connection URL. Use `postgresql://` (the app normalizes `postgres://` automatically).

For local Worker dev, copy secrets:

```bash
cp .dev.vars.example .dev.vars
# Edit .dev.vars with your SECRET_KEY and DATABASE_URL
```

## Configure secrets

Set required secrets on the Worker (they are passed into the container at startup):

```bash
npx wrangler secret put SECRET_KEY
npx wrangler secret put DATABASE_URL
```

Optional:

```bash
npx wrangler secret put REDIS_URL
```

Non-secret defaults live in `wrangler.toml` under `[vars]` (`AUTO_MIGRATE`, `SEED_DEMO_DATA`, etc.). Override school branding with additional `[vars]` or secrets if needed.

## Deploy

Ensure Docker is running, then:

```bash
npm run deploy
```

Wrangler will:

1. Build the Docker image from `Dockerfile`
2. Push it to your Cloudflare container registry
3. Deploy the Worker and Durable Object container binding

The first deploy can take several minutes. After that, open:

`https://ghana-sms.<your-subdomain>.workers.dev`

(or the custom domain you attach in the Cloudflare dashboard).

### Check status

```bash
npx wrangler containers list
npx wrangler containers images list
```

## How it works

| Component | Role |
|-----------|------|
| `src/index.ts` | Worker routes every request to one container instance |
| `Dockerfile` | Python 3.12 + Gunicorn on port **8080** |
| `wsgi.py` | WSGI entry; uses `CloudflareConfig` when `BEHIND_PROXY=1` |
| `gunicorn.conf.py` | Production Gunicorn settings |
| `wrangler.toml` | Container image, DO binding, env vars |

On startup the container runs `flask db upgrade` when `AUTO_MIGRATE=true`, then serves the app. Demo seed data is off by default in production (`SEED_DEMO_DATA=false`).

## Local development with Wrangler

```bash
cp .dev.vars.example .dev.vars
# fill in SECRET_KEY and DATABASE_URL
npm run dev
```

This builds the container locally and proxies through the Worker (slower first boot).

## Custom domain

In the Cloudflare dashboard: **Workers & Pages → ghana-sms → Settings → Domains & Routes**, add your domain.

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `Cannot connect to the Docker daemon` | Start Docker Desktop / Colima |
| `SECRET_KEY environment variable must be set` | Run `wrangler secret put SECRET_KEY` |
| `DATABASE_URL is required` | Run `wrangler secret put DATABASE_URL` with a PostgreSQL URL |
| Container errors on first request | Wait 2–5 minutes after first deploy; check `wrangler containers list` |
| Static files 404 | Ensure `static/` is copied in the Docker image (default Dockerfile includes it) |
| Login redirect loops | `BEHIND_PROXY=1` and `ProxyFix` are enabled automatically for Cloudflare |

## Updating the app

Change Python or template code, then redeploy:

```bash
npm run deploy
```

Wrangler rebuilds the image when the Dockerfile or app files change.
