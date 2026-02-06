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
              │  (FastAPI +    │
              │   Playwright)  │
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
├── bridge/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                # FastAPI application
│   │   ├── toolkit/               # Modular Playwright toolkit
│   │   │   ├── __init__.py        # Re-exports all tools
│   │   │   ├── browser.py         # BrowserManager (CDP connection)
│   │   │   ├── navigation.py      # goto, reload, back, forward
│   │   │   ├── extraction.py      # text, HTML, attributes, tables, screenshots
│   │   │   ├── interaction.py     # click, type, fill, select, scroll, hover
│   │   │   ├── javascript.py      # evaluate, inject scripts
│   │   │   └── waiting.py         # wait for selector/load/URL/function
│   │   └── scrapers/
│   │       ├── __init__.py
│   │       ├── medium.py          # Medium article scraper
│   │       ├── generic.py         # Generic page scraper
│   │       └── job.py             # Multi-step job runner
│   ├── static/
│   │   └── index.html             # Wizard UI (Tailwind)
│   ├── Dockerfile                 # Python + Playwright deps + cloudflared
│   ├── requirements.txt
│   └── start.sh
└── worker/
    ├── src/
    │   └── index.ts               # Hono + Zod OpenAPI app
    ├── package.json
    ├── tsconfig.json
    ├── worker-configuration.d.ts
    └── wrangler.jsonc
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
# - Port 8080 -> FastAPI + Wizard UI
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

| Method | Path             | Description                                     |
|--------|------------------|-------------------------------------------------|
| GET    | `/health`        | Health check                                    |
| POST   | `/fetch/medium`  | Scrape a Medium article (convenience endpoint)  |
| POST   | `/fetch/generic` | Scrape any page, return HTML (convenience)      |
| POST   | `/scrape/job`    | Execute a multi-step browser automation job     |
| GET    | `/openapi.json`  | OpenAPI 3.1.0 specification                     |
| GET    | `/docs`          | Swagger UI                                      |

### Generate Worker Types

```bash
npx wrangler types
```

## Playwright Toolkit

The `bridge/app/toolkit/` module is a granular, modular Playwright library imported by every scraper. Each sub-module focuses on a single concern:

| Module           | Tools                                                                  |
|------------------|------------------------------------------------------------------------|
| `browser.py`     | `BrowserManager`, `manager` singleton, `scoped_page()` context manager |
| `navigation.py`  | `goto`, `reload`, `go_back`, `go_forward`, `current_url`              |
| `extraction.py`  | `extract_text`, `extract_html`, `extract_attribute`, `extract_all_text`, `extract_all_attributes`, `extract_table`, `screenshot`, `get_page_metadata` |
| `interaction.py` | `click`, `double_click`, `type_text`, `fill`, `select_option`, `check`, `uncheck`, `hover`, `focus`, `press_key`, `scroll_to`, `scroll_by`, `scroll_into_view`, `upload_file` |
| `javascript.py`  | `evaluate`, `evaluate_handle`, `add_script_tag`, `add_style_tag`, `evaluate_on_selector`, `evaluate_on_selector_all` |
| `waiting.py`     | `wait_for_selector`, `wait_for_load_state`, `wait_for_url`, `wait_for_timeout`, `wait_for_function`, `wait_for_response`, `wait_for_navigation` |

Import the entire toolkit with:

```python
from app.toolkit import manager, goto, extract_text, click, evaluate, wait_for_selector
```

Or import individual sub-modules:

```python
from app.toolkit import navigation, extraction
```

## Job Engine (`POST /scrape/job`)

The job endpoint accepts a JSON payload with an ordered list of steps. Each step maps to a toolkit function. This lets you compose complex scraping pipelines in a single API call.

### Step Types

| Type                   | Key Fields                                    | Returns                    |
|------------------------|-----------------------------------------------|----------------------------|
| `navigate`             | `url`, `wait_until`, `timeout`                | `{url}`                    |
| `wait`                 | `selector`/`state`/`url`/`expression`/`ms`    | `{waited_for}`             |
| `click`                | `selector`, `button`, `click_count`           | —                          |
| `double_click`         | `selector`                                    | —                          |
| `type`                 | `selector`, `text`, `delay`, `clear`          | —                          |
| `fill`                 | `selector`, `value`                           | —                          |
| `select`               | `selector`, `value`/`label`                   | `{selected}`               |
| `check` / `uncheck`    | `selector`                                    | —                          |
| `hover` / `focus`      | `selector`                                    | —                          |
| `press_key`            | `key`                                         | —                          |
| `scroll`               | `selector` / `value="by"`, `x`, `y`          | —                          |
| `evaluate`             | `expression`, `arg`                           | `{value}`                  |
| `extract_text`         | `selector`                                    | `{text}`                   |
| `extract_html`         | `selector`, `outer`                           | `{html}`                   |
| `extract_attribute`    | `selector`, `attribute`                       | `{value}`                  |
| `extract_all_text`     | `selector`                                    | `{values: [...]}`          |
| `extract_all_attributes` | `selector`, `attribute`                     | `{values: [...]}`          |
| `extract_table`        | `selector`                                    | `{rows: [[...], ...]}`     |
| `screenshot`           | `full_page`, `selector`, `format`, `quality`  | `{base64}`                 |
| `metadata`             | —                                             | `{title, url, meta}`       |

### Example: Scrape a page, run JS, extract content

```json
{
  "viewport": { "width": 1440, "height": 900 },
  "steps": [
    { "type": "navigate", "url": "https://example.com", "wait_until": "networkidle" },
    { "type": "evaluate", "expression": "document.querySelectorAll('a').length" },
    { "type": "extract_text", "selector": "h1" },
    { "type": "extract_all_attributes", "selector": "a", "attribute": "href" },
    { "type": "screenshot", "full_page": true }
  ]
}
```

### Example: Log in and scrape authenticated content

```json
{
  "steps": [
    { "type": "navigate", "url": "https://app.example.com/login" },
    { "type": "fill", "selector": "#email", "value": "user@example.com" },
    { "type": "fill", "selector": "#password", "value": "secret" },
    { "type": "click", "selector": "button[type=submit]" },
    { "type": "wait", "url": "**/dashboard**" },
    { "type": "navigate", "url": "https://app.example.com/data" },
    { "type": "wait", "selector": "table.results" },
    { "type": "extract_table", "selector": "table.results" }
  ]
}
```

### Example: Run custom JavaScript and capture the result

```json
{
  "steps": [
    { "type": "navigate", "url": "https://example.com" },
    {
      "type": "evaluate",
      "expression": "Array.from(document.querySelectorAll('meta[name]')).map(m => ({name: m.name, content: m.content}))"
    }
  ]
}
```

### Response Format

```json
{
  "ok": true,
  "steps": [
    { "step": 0, "type": "navigate", "result": { "url": "https://example.com/" }, "error": null, "duration_ms": 1523.4 },
    { "step": 1, "type": "evaluate", "result": { "value": 42 }, "error": null, "duration_ms": 12.1 },
    { "step": 2, "type": "extract_text", "result": { "text": "Example Domain" }, "error": null, "duration_ms": 8.3 }
  ],
  "total_duration_ms": 1544.2
}
```

If any step fails, the pipeline halts and the failing step's `error` field is populated.
