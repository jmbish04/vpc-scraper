"""Generic scraper – one-off page extraction via CDP."""

from __future__ import annotations

import pychrome
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter()

CDP_URL = "http://host.docker.internal:9222"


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
        browser = pychrome.Browser(url=CDP_URL)
        tab = browser.new_tab()
        tab.start()

        tab.Network.enable()
        tab.Page.enable()

        tab.Page.navigate(url=req.url)
        tab.wait(req.wait_seconds)

        result = tab.Runtime.evaluate(
            expression="""
            (() => {
                return JSON.stringify({
                    title: document.title,
                    html: document.documentElement.outerHTML
                });
            })()
            """
        )

        tab.stop()
        browser.close_tab(tab)

        data = __import__("json").loads(result["result"]["value"])
        return GenericResponse(url=req.url, title=data["title"], html=data["html"])

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
