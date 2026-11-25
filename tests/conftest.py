"""Suite-wide test markers.

``browser``: set automatically on every test that drives Playwright, directly or through any of
its fixtures, so a run can select or exclude real-browser tests per test rather than per file
(several modules mix both). ``python -m pytest -m "not browser"`` needs no browser libraries.
"""

import inspect

import pytest

_BROWSER_WORDS = ("playwright", "sync_playwright", ".chromium", ".firefox", "new_page(")


def _mentions_browser(func, cache):
    if func in cache:
        return cache[func]
    cache[func] = False  # cycle guard
    try:
        source = inspect.getsource(func)
    except (OSError, TypeError):
        source = ""
    cache[func] = any(word in source for word in _BROWSER_WORDS)
    return cache[func]


def _uses_browser(item, cache):
    if _mentions_browser(getattr(item, "function", None), cache):
        return True
    definitions = getattr(item, "_fixtureinfo", None)
    if definitions is None:
        return False
    return any(_mentions_browser(definition.func, cache)
               for name in item.fixturenames
               for definition in definitions.name2fixturedefs.get(name, ()))


def pytest_configure(config):
    config.addinivalue_line("markers", "browser: drives a real browser through Playwright (set automatically)")


def pytest_collection_modifyitems(config, items):
    cache = {}
    for item in items:
        if _uses_browser(item, cache):
            item.add_marker(pytest.mark.browser)
