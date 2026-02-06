"""Medium scraper – routine, authenticated article extraction via CDP."""

from __future__ import annotations

import pychrome
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter()

CDP_URL = "http://host.docker.internal:9222"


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
        browser = pychrome.Browser(url=CDP_URL)
        tab = browser.new_tab()
        tab.start()

        tab.Network.enable()
        tab.Page.enable()

        # Navigate and wait for load
        tab.Page.navigate(url=req.url)
        tab.wait(5)

        # Extract content via DOM evaluation
        result = tab.Runtime.evaluate(
            expression="""
            (() => {
                const title = document.querySelector('h1')?.innerText || '';
                const article = document.querySelector('article');
                const content = article ? article.innerText : document.body.innerText;
                return JSON.stringify({ title, content });
            })()
            """
        )

        tab.stop()
        browser.close_tab(tab)

        data = __import__("json").loads(result["result"]["value"])
        return MediumResponse(url=req.url, title=data["title"], content=data["content"])

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
