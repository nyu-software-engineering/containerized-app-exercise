"""Shared food fixtures and form helpers."""

import re

FOOD = {
    "name": "Plain Yogurt",
    "date": "2026-12-03",
    "label": "best",
    "place": "fridge",
}


def hidden(page, name):
    """Read a hidden form field from the rendered response."""
    return re.search(f'name="{name}" value="([^"]+)"', page.get_data(as_text=True))[1]
