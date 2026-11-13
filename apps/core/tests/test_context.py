"""Tests du stockage contextuel du tenant."""

import pytest

from apps.core.context import (
    get_current_tenant,
    reset_current_tenant,
    set_current_tenant,
)


def test_default_tenant_is_none():
    assert get_current_tenant() is None


def test_set_and_reset():
    token = set_current_tenant("fake-tenant")
    assert get_current_tenant() == "fake-tenant"
    reset_current_tenant(token)
    assert get_current_tenant() is None


def test_nested_set_and_reset():
    token_outer = set_current_tenant("outer")
    token_inner = set_current_tenant("inner")
    assert get_current_tenant() == "inner"
    reset_current_tenant(token_inner)
    assert get_current_tenant() == "outer"
    reset_current_tenant(token_outer)
    assert get_current_tenant() is None