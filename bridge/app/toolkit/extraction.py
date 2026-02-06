"""Content extraction tools – pull text, HTML, attributes, and screenshots."""

from __future__ import annotations

import base64
from typing import Any

from playwright.async_api import Page


async def extract_text(page: Page, selector: str = "body") -> str:
    """Return the inner text of the first element matching *selector*."""
    el = await page.query_selector(selector)
    if el is None:
        return ""
    return (await el.inner_text()).strip()


async def extract_html(page: Page, selector: str = "html", *, outer: bool = True) -> str:
    """Return the HTML of the matched element (outer or inner)."""
    el = await page.query_selector(selector)
    if el is None:
        return ""
    if outer:
        return await el.evaluate("el => el.outerHTML")
    return await el.inner_html()


async def extract_attribute(page: Page, selector: str, attribute: str) -> str | None:
    """Return a single attribute value from the first match."""
    el = await page.query_selector(selector)
    if el is None:
        return None
    return await el.get_attribute(attribute)


async def extract_all_text(page: Page, selector: str) -> list[str]:
    """Return inner-text of *every* element matching *selector*."""
    elements = await page.query_selector_all(selector)
    results: list[str] = []
    for el in elements:
        results.append((await el.inner_text()).strip())
    return results


async def extract_all_attributes(
    page: Page, selector: str, attribute: str
) -> list[str | None]:
    """Return an attribute from every element matching *selector*."""
    elements = await page.query_selector_all(selector)
    results: list[str | None] = []
    for el in elements:
        results.append(await el.get_attribute(attribute))
    return results


async def extract_table(page: Page, selector: str = "table") -> list[list[str]]:
    """Extract a table as a list of rows, each row a list of cell texts."""
    return await page.evaluate(
        """(sel) => {
            const table = document.querySelector(sel);
            if (!table) return [];
            return Array.from(table.rows).map(row =>
                Array.from(row.cells).map(cell => cell.innerText.trim())
            );
        }""",
        selector,
    )


async def screenshot(
    page: Page,
    *,
    full_page: bool = False,
    selector: str | None = None,
    quality: int | None = None,
    format: str = "png",
) -> str:
    """Take a screenshot and return it as a base64-encoded string."""
    kwargs: dict[str, Any] = {"type": format}
    if quality is not None and format == "jpeg":
        kwargs["quality"] = quality

    if selector:
        el = await page.query_selector(selector)
        if el is None:
            raise ValueError(f"No element found for selector: {selector}")
        raw = await el.screenshot(**kwargs)
    else:
        kwargs["full_page"] = full_page
        raw = await page.screenshot(**kwargs)

    return base64.b64encode(raw).decode()


async def get_page_metadata(page: Page) -> dict[str, Any]:
    """Return common page metadata (title, url, meta tags)."""
    return await page.evaluate(
        """() => {
            const metas = {};
            document.querySelectorAll('meta[name], meta[property]').forEach(m => {
                const key = m.getAttribute('name') || m.getAttribute('property');
                metas[key] = m.getAttribute('content');
            });
            return { title: document.title, url: location.href, meta: metas };
        }"""
    )
