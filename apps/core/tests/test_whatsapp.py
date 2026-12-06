"""Tests des helpers WhatsApp."""

from __future__ import annotations

import pytest

from apps.core.whatsapp import (
    build_share_link,
    build_whatsapp_link,
    get_default_country_code,
    normalize_phone,
)
from apps.tenants.models import Tenant


# ----------------------------------------------------------------------
# normalize_phone
# ----------------------------------------------------------------------
def test_normalize_empty():
    assert normalize_phone("") == ""
    assert normalize_phone(None) == ""


def test_normalize_with_country_code():
    assert normalize_phone("+223 70 12 34 56") == "22370123456"
    assert normalize_phone("223 70 12 34 56") == "22370123456"


def test_normalize_with_double_zero():
    assert normalize_phone("00223 70 12 34 56") == "22370123456"


def test_normalize_local_number_adds_cc():
    assert normalize_phone("70 12 34 56") == "22370123456"
    assert normalize_phone("70-12-34-56") == "22370123456"


def test_normalize_senegalese_number():
    assert normalize_phone("77 123 45 67", default_cc="221") == "221771234567"


def test_normalize_ivorian_number():
    assert normalize_phone("07 12 34 56 78", default_cc="225") == "2250712345678"


def test_normalize_already_international():
    # 11+ chiffres : présumé déjà international
    assert normalize_phone("221771234567") == "221771234567"


# ----------------------------------------------------------------------
# build_whatsapp_link
# ----------------------------------------------------------------------
def test_build_link_no_message():
    url = build_whatsapp_link("70 12 34 56")
    assert url == "https://wa.me/22370123456"


def test_build_link_with_message():
    url = build_whatsapp_link("70 12 34 56", "Bonjour Fatou")
    assert url.startswith("https://wa.me/22370123456?text=")
    assert "Bonjour" in url


def test_build_link_encodes_accents():
    url = build_whatsapp_link("70123456", "Félicitations é à è")
    # urllib quote encode les accents
    assert "%C3%A9" in url or "%E9" in url.lower()


def test_build_link_empty_phone():
    assert build_whatsapp_link("") == ""
    assert build_whatsapp_link(None) == ""


# ----------------------------------------------------------------------
# build_share_link
# ----------------------------------------------------------------------
def test_build_share_link():
    url = build_share_link("Découvrez notre boutique")
    assert url.startswith("https://wa.me/?text=")
    assert "boutique" in url


def test_build_share_link_empty():
    assert build_share_link("") == ""


# ----------------------------------------------------------------------
# get_default_country_code
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_country_code_mali():
    tenant = Tenant.objects.create(name="Atelier Mali")
    assert get_default_country_code(tenant) == "223"


@pytest.mark.django_db
def test_country_code_senegal():
    tenant = Tenant.objects.create(name="Atelier Sénégal")
    tenant.tenant_settings.timezone = "Africa/Dakar"
    tenant.tenant_settings.save()
    assert get_default_country_code(tenant) == "221"


@pytest.mark.django_db
def test_country_code_ivory_coast():
    tenant = Tenant.objects.create(name="Atelier CIV")
    tenant.tenant_settings.timezone = "Africa/Abidjan"
    tenant.tenant_settings.save()
    assert get_default_country_code(tenant) == "225"


@pytest.mark.django_db
def test_country_code_none_returns_default():
    assert get_default_country_code(None) == "223"