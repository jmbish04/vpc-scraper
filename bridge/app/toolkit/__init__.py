"""Colby Playwright Toolkit – granular, reusable browser automation tools.

Import the entire toolkit with::

    from app.toolkit import (
        manager,              # BrowserManager singleton
        goto, reload, go_back, go_forward, current_url,
        extract_text, extract_html, extract_attribute, ...
        click, type_text, fill, select_option, ...
        evaluate, evaluate_handle, ...
        wait_for_selector, wait_for_load_state, ...
    )

Or import individual sub-modules::

    from app.toolkit import navigation, extraction
"""

# ── Browser lifecycle ──────────────────────────────────────────────────────
from app.toolkit.browser import BrowserManager, manager  # noqa: F401

# ── Navigation ─────────────────────────────────────────────────────────────
from app.toolkit.navigation import (  # noqa: F401
    goto,
    reload,
    go_back,
    go_forward,
    current_url,
)

# ── Extraction ─────────────────────────────────────────────────────────────
from app.toolkit.extraction import (  # noqa: F401
    extract_text,
    extract_html,
    extract_attribute,
    extract_all_text,
    extract_all_attributes,
    extract_table,
    screenshot,
    get_page_metadata,
)

# ── Interaction ────────────────────────────────────────────────────────────
from app.toolkit.interaction import (  # noqa: F401
    click,
    double_click,
    type_text,
    fill,
    select_option,
    check,
    uncheck,
    hover,
    focus,
    press_key,
    scroll_to,
    scroll_by,
    scroll_into_view,
    upload_file,
)

# ── JavaScript ─────────────────────────────────────────────────────────────
from app.toolkit.javascript import (  # noqa: F401
    evaluate,
    evaluate_handle,
    add_script_tag,
    add_style_tag,
    evaluate_on_selector,
    evaluate_on_selector_all,
)

# ── Waiting ────────────────────────────────────────────────────────────────
from app.toolkit.waiting import (  # noqa: F401
    wait_for_selector,
    wait_for_load_state,
    wait_for_url,
    wait_for_timeout,
    wait_for_function,
    wait_for_response,
    wait_for_navigation,
)
