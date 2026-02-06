"""Browser lifecycle manager – maintains a shared Playwright browser instance
that connects to a local Chrome via CDP."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from playwright.async_api import Browser, BrowserContext, Page, async_playwright, Playwright

CDP_ENDPOINT = "http://host.docker.internal:9222"


class BrowserManager:
    """Singleton-style manager for a persistent Playwright CDP connection."""

    def __init__(self, cdp_endpoint: str = CDP_ENDPOINT):
        self._cdp_endpoint = cdp_endpoint
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None
        self._lock = asyncio.Lock()

    async def start(self) -> None:
        """Connect to the running Chrome instance over CDP."""
        async with self._lock:
            if self._browser is not None:
                return
            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.connect_over_cdp(
                self._cdp_endpoint
            )

    async def stop(self) -> None:
        """Disconnect cleanly."""
        async with self._lock:
            if self._browser:
                await self._browser.close()
                self._browser = None
            if self._playwright:
                await self._playwright.stop()
                self._playwright = None

    @property
    def browser(self) -> Browser:
        if self._browser is None:
            raise RuntimeError("BrowserManager not started – call await manager.start()")
        return self._browser

    async def new_context(self, **kwargs) -> BrowserContext:
        """Create a fresh browser context (isolated cookies / storage)."""
        return await self.browser.new_context(**kwargs)

    async def new_page(self, context: BrowserContext | None = None) -> Page:
        """Open a new page, optionally inside an existing context."""
        if context is None:
            context = await self.new_context()
        return await context.new_page()

    @asynccontextmanager
    async def scoped_page(self, **ctx_kwargs) -> AsyncGenerator[Page, None]:
        """Context manager that yields a Page and tears down the context
        when done – prevents tab / memory leaks."""
        context = await self.new_context(**ctx_kwargs)
        page = await context.new_page()
        try:
            yield page
        finally:
            await page.close()
            await context.close()


# Module-level singleton
manager = BrowserManager()
