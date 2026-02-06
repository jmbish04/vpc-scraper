"""Wait utilities – wait for selectors, navigation, network idle, timeouts."""

from __future__ import annotations

from playwright.async_api import Page, ElementHandle


async def wait_for_selector(
    page: Page,
    selector: str,
    *,
    state: str = "visible",
    timeout: float = 30_000,
) -> ElementHandle | None:
    """Wait until *selector* reaches the given *state*
    ('attached', 'detached', 'visible', 'hidden')."""
    return await page.wait_for_selector(selector, state=state, timeout=timeout)


async def wait_for_load_state(
    page: Page, state: str = "domcontentloaded", timeout: float = 30_000
) -> None:
    """Wait for a page lifecycle event
    ('load', 'domcontentloaded', 'networkidle')."""
    await page.wait_for_load_state(state, timeout=timeout)


async def wait_for_url(
    page: Page, url: str, *, timeout: float = 30_000
) -> None:
    """Wait until the page URL matches the glob/regex *url*."""
    await page.wait_for_url(url, timeout=timeout)


async def wait_for_timeout(page: Page, ms: float) -> None:
    """Hard wait – use sparingly; prefer event-based waits."""
    await page.wait_for_timeout(ms)


async def wait_for_function(
    page: Page, expression: str, *, timeout: float = 30_000, arg=None
) -> None:
    """Wait until *expression* returns a truthy value."""
    await page.wait_for_function(expression, arg=arg, timeout=timeout)


async def wait_for_response(
    page: Page, url_pattern: str, *, timeout: float = 30_000
):
    """Wait for a network response whose URL contains *url_pattern*."""
    return await page.wait_for_response(
        lambda resp: url_pattern in resp.url, timeout=timeout
    )


async def wait_for_navigation(
    page: Page, *, wait_until: str = "domcontentloaded", timeout: float = 30_000
):
    """Wait for an in-page navigation to complete."""
    async with page.expect_navigation(
        wait_until=wait_until, timeout=timeout
    ) as nav:
        pass
    return await nav.value
