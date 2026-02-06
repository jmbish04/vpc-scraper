"""JavaScript evaluation tools – run arbitrary JS in the page context."""

from __future__ import annotations

from typing import Any

from playwright.async_api import Page


async def evaluate(page: Page, expression: str, arg: Any = None) -> Any:
    """Evaluate a JavaScript expression and return the result.

    *expression* can be a raw expression or an arrow/function body.
    If *arg* is provided it is passed as the first argument to a function
    expression.
    """
    if arg is not None:
        return await page.evaluate(expression, arg)
    return await page.evaluate(expression)


async def evaluate_handle(page: Page, expression: str, arg: Any = None):
    """Like evaluate() but returns a JSHandle for further interaction."""
    if arg is not None:
        return await page.evaluate_handle(expression, arg)
    return await page.evaluate_handle(expression)


async def add_script_tag(
    page: Page, *, url: str | None = None, content: str | None = None
) -> None:
    """Inject a <script> tag into the page (by URL or inline content)."""
    kwargs: dict[str, str] = {}
    if url:
        kwargs["url"] = url
    if content:
        kwargs["content"] = content
    await page.add_script_tag(**kwargs)


async def add_style_tag(
    page: Page, *, url: str | None = None, content: str | None = None
) -> None:
    """Inject a <style> or <link> tag into the page."""
    kwargs: dict[str, str] = {}
    if url:
        kwargs["url"] = url
    if content:
        kwargs["content"] = content
    await page.add_style_tag(**kwargs)


async def evaluate_on_selector(
    page: Page, selector: str, expression: str
) -> Any:
    """Run *expression* with the first element matching *selector* as `el`."""
    return await page.eval_on_selector(selector, expression)


async def evaluate_on_selector_all(
    page: Page, selector: str, expression: str
) -> Any:
    """Run *expression* with all elements matching *selector* as `els`."""
    return await page.eval_on_selector_all(selector, expression)
