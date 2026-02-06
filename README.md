# Colby Ecosystem

Authenticated local scraping through a Cloudflare Tunnel. A Dockerized Python bridge runs on your Mac Mini alongside Chrome, and a Cloudflare Worker exposes a clean OpenAPI 3.1.0 interface to the outside world.

```
                   Internet
                      │
              ┌───────▼────────┐
              │  Cloudflare    │
              │  Worker (Hono) │
              │  /worker       │
              └───────┬────────┘
                      │ VPC Service Binding
              ┌───────▼────────┐
              │  Cloudflare    │
              │  Tunnel        │
              └───────┬────────┘
                      │
              ┌───────▼────────┐
              │  Docker Bridge │
              │  (FastAPI)     │
              │  /bridge       │
              └───────┬────────┘
                      │ CDP (port 9222)
              ┌───────▼────────┐
              │  Chrome        │
              │  (Mac Mini)    │
              └────────────────┘
```

## Project Structure

```
colby-ecosystem/
├── bridge/                    # Local Mac Mini logic
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py            # FastAPI application
│   │   └── scrapers/
│   │       ├── __init__.py
│   │       ├── medium.py      # Medium article scraper
│   │       └── generic.py     # Generic page scraper
│   ├── static/
│   │   └── index.html         # Wizard UI (Tailwind)
│   ├── Dockerfile             # Python + cloudflared
│   ├── requirements.txt
│   └── start.sh               # Runs API + tunnel
└── worker/                    # Cloudflare Worker logic
    ├── src/
    │   └── index.ts           # Hono + Zod OpenAPI app
    ├── package.json
    ├── tsconfig.json
    ├── worker-configuration.d.ts
    └── wrangler.jsonc          # VPC Service binding config
```

## Prerequisites

### Launch Chrome with Remote Debugging (Mac Mini)

Open Terminal on your Mac Mini and run:

```bash
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome \
  --remote-debugging-port=9222 \
  --user-data-dir="$HOME/chrome-debug-profile"
```

This starts Chrome with CDP enabled on port 9222 using a dedicated profile directory so it doesn't interfere with your normal browser sessions.

### Prevent Mac Mini from Sleeping

```bash
caffeinate -dimsu &
```

## Bridge Setup

```bash
cd bridge

# Build the Docker image
docker build -t colby-bridge .

# Run the container
# - Port 8080 → FastAPI + Wizard UI
# - host.docker.internal resolves to the Mac host (Chrome CDP)
docker run -d \
  --name colby-bridge \
  -p 8080:8080 \
  --add-host=host.docker.internal:host-gateway \
  colby-bridge
```

Open `http://localhost:8080` to access the Wizard UI. Enter your Cloudflare API token and account ID to create a tunnel and VPC service. The wizard will output the `service_id` and a ready-to-paste `wrangler.jsonc` snippet.

To run with a tunnel token (after the wizard creates one):

```bash
docker run -d \
  --name colby-bridge \
  -p 8080:8080 \
  -e TUNNEL_TOKEN=<your-tunnel-token> \
  --add-host=host.docker.internal:host-gateway \
  colby-bridge
```

## Worker Setup

```bash
cd worker

npm install

# Update wrangler.jsonc with the service ID from the Wizard
# Then deploy:
npx wrangler deploy

# Or run locally:
npx wrangler dev
```

### API Endpoints

| Method | Path             | Description                          |
|--------|------------------|--------------------------------------|
| GET    | `/health`        | Health check                         |
| POST   | `/fetch/medium`  | Scrape a Medium article via bridge   |
| POST   | `/fetch/generic` | Scrape any page via bridge           |
| GET    | `/openapi.json`  | OpenAPI 3.1.0 specification          |
| GET    | `/docs`          | Swagger UI                           |

### Generate Worker Types

```bash
npx wrangler types
```

This regenerates `worker-configuration.d.ts` from your `wrangler.jsonc` bindings.
