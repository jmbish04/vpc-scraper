"""Medium scraper – routine, authenticated article extraction via Playwright."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.toolkit import (
    manager,
    goto,
    extract_text,
    wait_for_selector,
)

router = APIRouter()


class MediumRequest(BaseModel):
    url: str


class MediumResponse(BaseModel):
    url: str
    title: str
    content: str


@router.post("/medium", response_model=MediumResponse)
async def scrape_medium(req: MediumRequest):
    """Navigate to a Medium article in the authenticated Chrome session and
    extract its title and body content."""
    try:
        async with manager.scoped_page() as page:
            await goto(page, req.url, wait_until="networkidle")

            await wait_for_selector(page, "article", timeout=15_000)

            title = await extract_text(page, "h1")
            content = await extract_text(page, "article")

            return MediumResponse(url=req.url, title=title, content=content)

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
