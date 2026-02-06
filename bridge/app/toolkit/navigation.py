"""Navigation tools – goto, reload, back, forward, wait for URL."""

from __future__ import annotations

from playwright.async_api import Page, Response


async def goto(
    page: Page,
    url: str,
    *,
    wait_until: str = "domcontentloaded",
    timeout: float = 30_000,
) -> Response | None:
    """Navigate to *url* and wait for the specified load state."""
    return await page.goto(url, wait_until=wait_until, timeout=timeout)


async def reload(
    page: Page, *, wait_until: str = "domcontentloaded", timeout: float = 30_000
) -> Response | None:
    return await page.reload(wait_until=wait_until, timeout=timeout)


async def go_back(page: Page, **kwargs) -> Response | None:
    return await page.go_back(**kwargs)


async def go_forward(page: Page, **kwargs) -> Response | None:
    return await page.go_forward(**kwargs)


async def current_url(page: Page) -> str:
    return page.url
