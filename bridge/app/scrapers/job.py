"""Flexible job runner – execute multi-step browser automation jobs.

A job is a JSON payload containing an ordered list of *steps*. Each step
maps to a function in the Playwright toolkit, allowing callers to compose
arbitrarily complex scraping pipelines in a single request.

Supported step types
--------------------
navigate     – goto a URL
wait         – wait for selector / load-state / timeout / function / url
click        – click an element
double_click – double-click an element
type         – type text into an input (key-by-key)
fill         – set an input value instantly
select       – select a dropdown option
check        – check a checkbox
uncheck      – uncheck a checkbox
hover        – hover over an element
focus        – focus an element
press_key    – press a keyboard key
scroll       – scroll to/by/into-view
evaluate     – run arbitrary JavaScript, result is captured
extract_text – extract inner text of a selector
extract_html – extract HTML of a selector
extract_all_text      – extract text from all matches
extract_attribute     – extract an attribute from a selector
extract_all_attributes – extract an attribute from all matches
extract_table         – extract a table as rows of cells
screenshot   – take a screenshot (base64)
metadata     – get page metadata (title, url, meta tags)
"""

from __future__ import annotations

import time
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.toolkit import (
    manager,
    goto,
    click as tk_click,
    double_click as tk_double_click,
    type_text,
    fill as tk_fill,
    select_option,
    check as tk_check,
    uncheck as tk_uncheck,
    hover as tk_hover,
    focus as tk_focus,
    press_key,
    scroll_to,
    scroll_by,
    scroll_into_view,
    evaluate,
    extract_text,
    extract_html,
    extract_attribute,
    extract_all_text,
    extract_all_attributes,
    extract_table,
    screenshot,
    get_page_metadata,
    wait_for_selector,
    wait_for_load_state,
    wait_for_timeout,
    wait_for_function,
    wait_for_url,
)

router = APIRouter()

# ── Request / response models ──────────────────────────────────────────────


class JobStep(BaseModel):
    """A single step in a scraping job."""

    type: str
    """Step type – must match one of the supported step types."""

    # Common optional fields used by various step types.
    # Only the fields relevant to each type need to be provided.
    url: str | None = None
    selector: str | None = None
    text: str | None = None
    value: str | None = None
    label: str | None = None
    attribute: str | None = None
    expression: str | None = None
    key: str | None = None
    timeout: float | None = None
    wait_until: str | None = None
    state: str | None = None
    delay: float | None = None
    clear: bool = True
    full_page: bool = False
    outer: bool = True
    x: int = 0
    y: int = 0
    button: str = "left"
    click_count: int = 1
    format: str = "png"
    quality: int | None = None
    ms: float | None = None
    arg: Any = None


class JobRequest(BaseModel):
    steps: list[JobStep] = Field(..., min_length=1)
    viewport: dict[str, int] | None = None
    user_agent: str | None = None
    extra_http_headers: dict[str, str] | None = None


class StepResult(BaseModel):
    step: int
    type: str
    result: Any = None
    error: str | None = None
    duration_ms: float


class JobResponse(BaseModel):
    ok: bool
    steps: list[StepResult]
    total_duration_ms: float


# ── Step dispatcher ────────────────────────────────────────────────────────


async def _run_step(page, step: JobStep) -> Any:  # noqa: C901
    """Dispatch a single step to the appropriate toolkit function."""
    t = step.type

    # Navigation
    if t == "navigate":
        if not step.url:
            raise ValueError("navigate requires 'url'")
        await goto(
            page,
            step.url,
            wait_until=step.wait_until or "domcontentloaded",
            timeout=step.timeout or 30_000,
        )
        return {"url": page.url}

    # Waiting
    if t == "wait":
        if step.selector:
            await wait_for_selector(
                page,
                step.selector,
                state=step.state or "visible",
                timeout=step.timeout or 30_000,
            )
            return {"waited_for": step.selector}
        if step.state in ("load", "domcontentloaded", "networkidle"):
            await wait_for_load_state(page, step.state, timeout=step.timeout or 30_000)
            return {"waited_for": step.state}
        if step.url:
            await wait_for_url(page, step.url, timeout=step.timeout or 30_000)
            return {"waited_for": step.url}
        if step.expression:
            await wait_for_function(
                page, step.expression, timeout=step.timeout or 30_000, arg=step.arg
            )
            return {"waited_for": "function"}
        if step.ms:
            await wait_for_timeout(page, step.ms)
            return {"waited_for_ms": step.ms}
        raise ValueError("wait requires 'selector', 'state', 'url', 'expression', or 'ms'")

    # Clicks
    if t == "click":
        if not step.selector:
            raise ValueError("click requires 'selector'")
        await tk_click(
            page,
            step.selector,
            button=step.button,
            click_count=step.click_count,
            timeout=step.timeout or 30_000,
        )
        return None

    if t == "double_click":
        if not step.selector:
            raise ValueError("double_click requires 'selector'")
        await tk_double_click(page, step.selector)
        return None

    # Text input
    if t == "type":
        if not step.selector or step.text is None:
            raise ValueError("type requires 'selector' and 'text'")
        await type_text(
            page, step.selector, step.text, delay=step.delay or 0, clear=step.clear
        )
        return None

    if t == "fill":
        if not step.selector or step.value is None:
            raise ValueError("fill requires 'selector' and 'value'")
        await tk_fill(page, step.selector, step.value)
        return None

    # Form controls
    if t == "select":
        if not step.selector:
            raise ValueError("select requires 'selector'")
        selected = await select_option(
            page, step.selector, value=step.value, label=step.label
        )
        return {"selected": selected}

    if t == "check":
        if not step.selector:
            raise ValueError("check requires 'selector'")
        await tk_check(page, step.selector)
        return None

    if t == "uncheck":
        if not step.selector:
            raise ValueError("uncheck requires 'selector'")
        await tk_uncheck(page, step.selector)
        return None

    # Mouse / focus
    if t == "hover":
        if not step.selector:
            raise ValueError("hover requires 'selector'")
        await tk_hover(page, step.selector)
        return None

    if t == "focus":
        if not step.selector:
            raise ValueError("focus requires 'selector'")
        await tk_focus(page, step.selector)
        return None

    if t == "press_key":
        if not step.key:
            raise ValueError("press_key requires 'key'")
        await press_key(page, step.key)
        return None

    # Scrolling
    if t == "scroll":
        if step.selector:
            await scroll_into_view(page, step.selector)
        elif step.value == "by":
            await scroll_by(page, step.x, step.y)
        else:
            await scroll_to(page, step.x, step.y)
        return None

    # JavaScript
    if t == "evaluate":
        if not step.expression:
            raise ValueError("evaluate requires 'expression'")
        result = await evaluate(page, step.expression, step.arg)
        return {"value": result}

    # Extraction
    if t == "extract_text":
        text = await extract_text(page, step.selector or "body")
        return {"text": text}

    if t == "extract_html":
        html = await extract_html(page, step.selector or "html", outer=step.outer)
        return {"html": html}

    if t == "extract_attribute":
        if not step.selector or not step.attribute:
            raise ValueError("extract_attribute requires 'selector' and 'attribute'")
        val = await extract_attribute(page, step.selector, step.attribute)
        return {"value": val}

    if t == "extract_all_text":
        if not step.selector:
            raise ValueError("extract_all_text requires 'selector'")
        texts = await extract_all_text(page, step.selector)
        return {"values": texts}

    if t == "extract_all_attributes":
        if not step.selector or not step.attribute:
            raise ValueError("extract_all_attributes requires 'selector' and 'attribute'")
        vals = await extract_all_attributes(page, step.selector, step.attribute)
        return {"values": vals}

    if t == "extract_table":
        rows = await extract_table(page, step.selector or "table")
        return {"rows": rows}

    # Screenshot
    if t == "screenshot":
        b64 = await screenshot(
            page,
            full_page=step.full_page,
            selector=step.selector,
            quality=step.quality,
            format=step.format,
        )
        return {"base64": b64}

    # Metadata
    if t == "metadata":
        meta = await get_page_metadata(page)
        return meta

    raise ValueError(f"Unknown step type: {t}")


# ── Route ──────────────────────────────────────────────────────────────────


@router.post("/job", response_model=JobResponse)
async def run_job(req: JobRequest):
    """Execute a multi-step browser job and return results for every step."""
    t0 = time.perf_counter()

    ctx_kwargs: dict[str, Any] = {}
    if req.viewport:
        ctx_kwargs["viewport"] = req.viewport
    if req.user_agent:
        ctx_kwargs["user_agent"] = req.user_agent
    if req.extra_http_headers:
        ctx_kwargs["extra_http_headers"] = req.extra_http_headers

    results: list[StepResult] = []

    try:
        async with manager.scoped_page(**ctx_kwargs) as page:
            for idx, step in enumerate(req.steps):
                step_t0 = time.perf_counter()
                try:
                    result = await _run_step(page, step)
                    results.append(
                        StepResult(
                            step=idx,
                            type=step.type,
                            result=result,
                            duration_ms=round((time.perf_counter() - step_t0) * 1000, 2),
                        )
                    )
                except Exception as exc:
                    results.append(
                        StepResult(
                            step=idx,
                            type=step.type,
                            error=str(exc),
                            duration_ms=round((time.perf_counter() - step_t0) * 1000, 2),
                        )
                    )
                    # Stop pipeline on error
                    break

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    all_ok = all(r.error is None for r in results)
    return JobResponse(
        ok=all_ok,
        steps=results,
        total_duration_ms=round((time.perf_counter() - t0) * 1000, 2),
    )
