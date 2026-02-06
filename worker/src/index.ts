import { OpenAPIHono, createRoute, z } from "@hono/zod-openapi";
import { swaggerUI } from "@hono/swagger-ui";

// ---------------------------------------------------------------------------
// App
// ---------------------------------------------------------------------------

const app = new OpenAPIHono<{ Bindings: Env }>();

// ---------------------------------------------------------------------------
// Schemas – shared
// ---------------------------------------------------------------------------

const ErrorResponseSchema = z
  .object({ error: z.string() })
  .openapi("ErrorResponse");

const HealthResponseSchema = z
  .object({ status: z.string() })
  .openapi("HealthResponse");

// ---------------------------------------------------------------------------
// Schemas – legacy convenience endpoints
// ---------------------------------------------------------------------------

const MediumRequestSchema = z
  .object({
    url: z.string().url().openapi({ example: "https://medium.com/@user/article-slug-abc123" }),
  })
  .openapi("MediumRequest");

const MediumResponseSchema = z
  .object({
    url: z.string(),
    title: z.string(),
    content: z.string(),
  })
  .openapi("MediumResponse");

const GenericRequestSchema = z
  .object({
    url: z.string().url().openapi({ example: "https://example.com" }),
    wait_seconds: z.number().int().min(0).max(30).default(3).openapi({ example: 3 }),
  })
  .openapi("GenericRequest");

const GenericResponseSchema = z
  .object({
    url: z.string(),
    title: z.string(),
    html: z.string(),
  })
  .openapi("GenericResponse");

// ---------------------------------------------------------------------------
// Schemas – flexible job engine
// ---------------------------------------------------------------------------

const JobStepSchema = z
  .object({
    type: z
      .enum([
        "navigate",
        "wait",
        "click",
        "double_click",
        "type",
        "fill",
        "select",
        "check",
        "uncheck",
        "hover",
        "focus",
        "press_key",
        "scroll",
        "evaluate",
        "extract_text",
        "extract_html",
        "extract_attribute",
        "extract_all_text",
        "extract_all_attributes",
        "extract_table",
        "screenshot",
        "metadata",
      ])
      .openapi({ description: "Step type – maps to a Playwright toolkit function" }),

    url: z.string().optional().openapi({ description: "URL for navigate / wait-for-url" }),
    selector: z.string().optional().openapi({ description: "CSS selector" }),
    text: z.string().optional().openapi({ description: "Text to type" }),
    value: z.string().optional().openapi({ description: "Value for fill / select / scroll mode" }),
    label: z.string().optional().openapi({ description: "Visible label for select" }),
    attribute: z.string().optional().openapi({ description: "Attribute name for extraction" }),
    expression: z.string().optional().openapi({ description: "JavaScript expression to evaluate" }),
    key: z.string().optional().openapi({ description: "Keyboard key to press" }),
    timeout: z.number().optional().openapi({ description: "Timeout in ms" }),
    wait_until: z.string().optional().openapi({ description: "Load state (load | domcontentloaded | networkidle)" }),
    state: z.string().optional().openapi({ description: "Selector state (visible | hidden | attached | detached) or load state" }),
    delay: z.number().optional().openapi({ description: "Key delay in ms for typing" }),
    clear: z.boolean().default(true).openapi({ description: "Clear field before typing" }),
    full_page: z.boolean().default(false).openapi({ description: "Full-page screenshot" }),
    outer: z.boolean().default(true).openapi({ description: "Outer vs inner HTML" }),
    x: z.number().int().default(0).openapi({ description: "Scroll X" }),
    y: z.number().int().default(0).openapi({ description: "Scroll Y" }),
    button: z.string().default("left").openapi({ description: "Mouse button" }),
    click_count: z.number().int().default(1).openapi({ description: "Click count" }),
    format: z.string().default("png").openapi({ description: "Screenshot format (png | jpeg)" }),
    quality: z.number().int().optional().openapi({ description: "JPEG quality" }),
    ms: z.number().optional().openapi({ description: "Hard wait in ms" }),
    arg: z.any().optional().openapi({ description: "Argument passed to JS expression" }),
  })
  .openapi("JobStep");

const JobRequestSchema = z
  .object({
    steps: z.array(JobStepSchema).min(1).openapi({
      description: "Ordered list of automation steps to execute",
      example: [
        { type: "navigate", url: "https://example.com" },
        { type: "wait", state: "networkidle" },
        { type: "evaluate", expression: "document.title" },
        { type: "extract_text", selector: "h1" },
        { type: "screenshot", full_page: true },
      ],
    }),
    viewport: z
      .object({ width: z.number().int(), height: z.number().int() })
      .optional()
      .openapi({ description: "Custom viewport size", example: { width: 1280, height: 720 } }),
    user_agent: z.string().optional().openapi({ description: "Custom User-Agent string" }),
    extra_http_headers: z
      .record(z.string())
      .optional()
      .openapi({ description: "Extra HTTP headers to send with every request" }),
  })
  .openapi("JobRequest");

const StepResultSchema = z
  .object({
    step: z.number().int(),
    type: z.string(),
    result: z.any().nullable(),
    error: z.string().nullable(),
    duration_ms: z.number(),
  })
  .openapi("StepResult");

const JobResponseSchema = z
  .object({
    ok: z.boolean(),
    steps: z.array(StepResultSchema),
    total_duration_ms: z.number(),
  })
  .openapi("JobResponse");

// ---------------------------------------------------------------------------
// Routes – health
// ---------------------------------------------------------------------------

const healthRoute = createRoute({
  method: "get",
  path: "/health",
  operationId: "healthCheck",
  responses: {
    200: {
      description: "Service is healthy",
      content: { "application/json": { schema: HealthResponseSchema } },
    },
  },
});

app.openapi(healthRoute, (c) => {
  return c.json({ status: "ok" }, 200);
});

// ---------------------------------------------------------------------------
// Routes – legacy convenience
// ---------------------------------------------------------------------------

const fetchMediumRoute = createRoute({
  method: "post",
  path: "/fetch/medium",
  operationId: "fetchMediumArticle",
  description: "Convenience endpoint – scrapes a Medium article via the bridge",
  request: {
    body: {
      content: { "application/json": { schema: MediumRequestSchema } },
      required: true,
    },
  },
  responses: {
    200: {
      description: "Scraped Medium article",
      content: { "application/json": { schema: MediumResponseSchema } },
    },
    502: {
      description: "Bridge error",
      content: { "application/json": { schema: ErrorResponseSchema } },
    },
  },
});

app.openapi(fetchMediumRoute, async (c) => {
  const body = c.req.valid("json");

  const res = await c.env.LOCAL_MAC.fetch("http://bridge/scrape/medium", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  if (!res.ok) {
    return c.json({ error: `Bridge returned ${res.status}` }, 502);
  }

  const data = await res.json();
  return c.json(data as z.infer<typeof MediumResponseSchema>, 200);
});

const fetchGenericRoute = createRoute({
  method: "post",
  path: "/fetch/generic",
  operationId: "fetchGenericPage",
  description: "Convenience endpoint – scrapes any URL and returns full HTML",
  request: {
    body: {
      content: { "application/json": { schema: GenericRequestSchema } },
      required: true,
    },
  },
  responses: {
    200: {
      description: "Scraped page",
      content: { "application/json": { schema: GenericResponseSchema } },
    },
    502: {
      description: "Bridge error",
      content: { "application/json": { schema: ErrorResponseSchema } },
    },
  },
});

app.openapi(fetchGenericRoute, async (c) => {
  const body = c.req.valid("json");

  const res = await c.env.LOCAL_MAC.fetch("http://bridge/scrape/generic", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  if (!res.ok) {
    return c.json({ error: `Bridge returned ${res.status}` }, 502);
  }

  const data = await res.json();
  return c.json(data as z.infer<typeof GenericResponseSchema>, 200);
});

// ---------------------------------------------------------------------------
// Routes – flexible job engine
// ---------------------------------------------------------------------------

const scrapeJobRoute = createRoute({
  method: "post",
  path: "/scrape/job",
  operationId: "runScrapeJob",
  description:
    "Execute a multi-step browser automation job on the local bridge. " +
    "Compose navigation, interaction, JS evaluation, and extraction steps " +
    "into a single request to build complex scraping pipelines.",
  request: {
    body: {
      content: { "application/json": { schema: JobRequestSchema } },
      required: true,
    },
  },
  responses: {
    200: {
      description: "Job results – per-step results and timings",
      content: { "application/json": { schema: JobResponseSchema } },
    },
    502: {
      description: "Bridge unreachable or returned an error",
      content: { "application/json": { schema: ErrorResponseSchema } },
    },
  },
});

app.openapi(scrapeJobRoute, async (c) => {
  const body = c.req.valid("json");

  const res = await c.env.LOCAL_MAC.fetch("http://bridge/scrape/job", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  if (!res.ok) {
    const text = await res.text();
    return c.json({ error: `Bridge returned ${res.status}: ${text}` }, 502);
  }

  const data = await res.json();
  return c.json(data as z.infer<typeof JobResponseSchema>, 200);
});

// ---------------------------------------------------------------------------
// OpenAPI doc + Swagger UI
// ---------------------------------------------------------------------------

app.doc31("/openapi.json", {
  openapi: "3.1.0",
  info: {
    title: "Colby Worker API",
    version: "2.0.0",
    description:
      "Cloudflare Worker that proxies scraping requests to the local Colby Bridge " +
      "running on a Mac Mini via VPC Service Binding. Supports both convenience " +
      "endpoints (/fetch/medium, /fetch/generic) and a flexible job engine " +
      "(/scrape/job) for composing complex multi-step automation pipelines.",
  },
});

app.get("/docs", swaggerUI({ url: "/openapi.json" }));

// ---------------------------------------------------------------------------
// Export
// ---------------------------------------------------------------------------

export default app;
