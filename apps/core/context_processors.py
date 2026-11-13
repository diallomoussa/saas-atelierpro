"""Context processors : expose des variables aux templates."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from django.http import HttpRequest


def tenant(request: "HttpRequest") -> dict:
    """Expose `current_tenant` aux templates."""
    return {"current_tenant": getattr(request, "tenant", None)}