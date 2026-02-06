from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.scrapers import medium_router, generic_router

app = FastAPI(title="Colby Bridge", version="1.0.0")

# Scraper routes
app.include_router(medium_router, prefix="/scrape", tags=["scrapers"])
app.include_router(generic_router, prefix="/scrape", tags=["scrapers"])


@app.get("/health")
async def health():
    return {"status": "ok"}


# Serve the Wizard UI at root
app.mount("/", StaticFiles(directory="static", html=True), name="static")
