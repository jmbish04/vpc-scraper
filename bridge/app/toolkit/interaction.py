"""Page interaction tools – click, type, select, scroll, hover, keyboard."""

from __future__ import annotations

from playwright.async_api import Page


async def click(
    page: Page,
    selector: str,
    *,
    button: str = "left",
    click_count: int = 1,
    timeout: float = 30_000,
) -> None:
    """Click the first element matching *selector*."""
    await page.click(
        selector, button=button, click_count=click_count, timeout=timeout
    )


async def double_click(page: Page, selector: str, **kwargs) -> None:
    await page.dblclick(selector, **kwargs)


async def type_text(
    page: Page,
    selector: str,
    text: str,
    *,
    delay: float = 0,
    clear: bool = True,
) -> None:
    """Type *text* into the element matching *selector*.
    If *clear* is True, the field is cleared first."""
    if clear:
        await page.fill(selector, "")
    await page.type(selector, text, delay=delay)


async def fill(page: Page, selector: str, value: str) -> None:
    """Set the value of an input/textarea instantly (no key events)."""
    await page.fill(selector, value)


async def select_option(
    page: Page, selector: str, *, value: str | None = None, label: str | None = None
) -> list[str]:
    """Select an <option> in a <select> by value or visible label."""
    kwargs = {}
    if value is not None:
        kwargs["value"] = value
    if label is not None:
        kwargs["label"] = label
    return await page.select_option(selector, **kwargs)


async def check(page: Page, selector: str) -> None:
    await page.check(selector)


async def uncheck(page: Page, selector: str) -> None:
    await page.uncheck(selector)


async def hover(page: Page, selector: str) -> None:
    await page.hover(selector)


async def focus(page: Page, selector: str) -> None:
    await page.focus(selector)


async def press_key(page: Page, key: str) -> None:
    """Press a keyboard key (e.g. 'Enter', 'Tab', 'ArrowDown')."""
    await page.keyboard.press(key)


async def scroll_to(page: Page, x: int = 0, y: int = 0) -> None:
    """Scroll the page to absolute coordinates."""
    await page.evaluate(f"window.scrollTo({x}, {y})")


async def scroll_by(page: Page, x: int = 0, y: int = 0) -> None:
    """Scroll the page by a relative offset."""
    await page.evaluate(f"window.scrollBy({x}, {y})")


async def scroll_into_view(page: Page, selector: str) -> None:
    """Scroll an element into the visible viewport."""
    el = await page.query_selector(selector)
    if el:
        await el.scroll_into_view_if_needed()


async def upload_file(page: Page, selector: str, paths: list[str]) -> None:
    """Set files on a file-input element."""
    await page.set_input_files(selector, paths)
