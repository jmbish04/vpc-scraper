from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.scrapers import medium_router, generic_router, job_router
from app.toolkit import manager


@asynccontextmanager
async def lifespan(app: FastAPI):
    await manager.start()
    yield
    await manager.stop()


app = FastAPI(title="Colby Bridge", version="2.0.0", lifespan=lifespan)

# Scraper routes
app.include_router(medium_router, prefix="/scrape", tags=["scrapers"])
app.include_router(generic_router, prefix="/scrape", tags=["scrapers"])
app.include_router(job_router, prefix="/scrape", tags=["jobs"])


@app.get("/health")
async def health():
    return {"status": "ok"}


# Serve the Wizard UI at root
app.mount("/", StaticFiles(directory="static", html=True), name="static")
