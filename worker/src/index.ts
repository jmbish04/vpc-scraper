import { OpenAPIHono, createRoute, z } from "@hono/zod-openapi";
import { swaggerUI } from "@hono/swagger-ui";

// ---------------------------------------------------------------------------
// App
// ---------------------------------------------------------------------------

const app = new OpenAPIHono<{ Bindings: Env }>();

// ---------------------------------------------------------------------------
// Schemas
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

const HealthResponseSchema = z
  .object({
    status: z.string(),
  })
  .openapi("HealthResponse");

const ErrorResponseSchema = z
  .object({
    error: z.string(),
  })
  .openapi("ErrorResponse");

// ---------------------------------------------------------------------------
// Routes
// ---------------------------------------------------------------------------

// Health check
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

// Fetch Medium article via the local bridge
const fetchMediumRoute = createRoute({
  method: "post",
  path: "/fetch/medium",
  operationId: "fetchMediumArticle",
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

// Fetch generic page via the local bridge
const fetchGenericRoute = createRoute({
  method: "post",
  path: "/fetch/generic",
  operationId: "fetchGenericPage",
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
// OpenAPI doc + Swagger UI
// ---------------------------------------------------------------------------

app.doc31("/openapi.json", {
  openapi: "3.1.0",
  info: {
    title: "Colby Worker API",
    version: "1.0.0",
    description:
      "Cloudflare Worker that proxies scraping requests to the local Colby Bridge running on a Mac Mini via VPC Service Binding.",
  },
});

app.get("/docs", swaggerUI({ url: "/openapi.json" }));

// ---------------------------------------------------------------------------
// Export
// ---------------------------------------------------------------------------

export default app;
