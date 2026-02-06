"""Generic scraper – one-off page extraction via Playwright."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.toolkit import (
    manager,
    goto,
    extract_html,
    get_page_metadata,
    wait_for_timeout,
)

router = APIRouter()


class GenericRequest(BaseModel):
    url: str
    wait_seconds: int = 3


class GenericResponse(BaseModel):
    url: str
    title: str
    html: str


@router.post("/generic", response_model=GenericResponse)
async def scrape_generic(req: GenericRequest):
    """Navigate to any URL and return the page title and full HTML."""
    try:
        async with manager.scoped_page() as page:
            await goto(page, req.url, wait_until="domcontentloaded")

            if req.wait_seconds > 0:
                await wait_for_timeout(page, req.wait_seconds * 1000)

            meta = await get_page_metadata(page)
            html = await extract_html(page, "html", outer=True)

            return GenericResponse(url=req.url, title=meta["title"], html=html)

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
