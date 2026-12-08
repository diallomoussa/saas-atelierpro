"""Tests de la validation téléphone."""

from __future__ import annotations

import pytest
from django.core.exceptions import ValidationError

from apps.core.phone import (
    normalize_phone_digits,
    validate_phone_number,
)


# ----------------------------------------------------------------------
# normalize_phone_digits
# ----------------------------------------------------------------------
def test_normalize_empty():
    assert normalize_phone_digits("") == ""
    assert normalize_phone_digits(None) == ""


def test_normalize_strips_formatting():
    assert normalize_phone_digits("+223 70 12 34 56") == "22370123456"
    assert normalize_phone_digits("70-12-34-56") == "70123456"
    assert normalize_phone_digits("00223 70 12 34 56") == "22370123456"


def test_normalize_removes_all_non_digits():
    assert normalize_phone_digits("abc 70 12 def 34") == "701234"


# ----------------------------------------------------------------------
# validate_phone_number — générique (pas de pays)
# ----------------------------------------------------------------------
def test_valid_generic_8_digits():
    assert validate_phone_number("70123456") == "70123456"


def test_valid_generic_11_digits():
    assert validate_phone_number("+22370123456") == "22370123456"


def test_rejects_too_short():
    with pytest.raises(ValidationError, match="trop court"):
        validate_phone_number("123")


def test_rejects_too_long():
    with pytest.raises(ValidationError, match="trop long"):
        validate_phone_number("1" * 20)


def test_empty_returns_empty():
    assert validate_phone_number("") == ""
    assert validate_phone_number(None) == ""


# ----------------------------------------------------------------------
# validate_phone_number — strict Mali (223)
# ----------------------------------------------------------------------
def test_mali_valid_mobile():
    assert validate_phone_number("+223 70 12 34 56", "223") == "22370123456"


def test_mali_valid_8_digits():
    assert validate_phone_number("70123456", "223") == "70123456"


def test_mali_rejects_bad_prefix():
    with pytest.raises(ValidationError, match="doit commencer par"):
        validate_phone_number("+223 12 34 56 78", "223")


def test_mali_rejects_wrong_length():
    with pytest.raises(ValidationError, match="8 chiffres"):
        validate_phone_number("+223 70 12 34", "223")


# ----------------------------------------------------------------------
# validate_phone_number — strict Sénégal (221)
# ----------------------------------------------------------------------
def test_senegal_valid_mobile():
    assert validate_phone_number("+221 77 123 45 67", "221") == "221771234567"


def test_senegal_valid_local():
    assert validate_phone_number("771234567", "221") == "771234567"


def test_senegal_rejects_non_mobile():
    with pytest.raises(ValidationError, match="doit commencer par 7"):
        validate_phone_number("+221 33 123 45 67", "221")


# ----------------------------------------------------------------------
# validate_phone_number — strict Côte d'Ivoire (225)
# ----------------------------------------------------------------------
def test_civ_valid_mobile_10_digits():
    assert validate_phone_number("+225 07 12 34 56 78", "225") == "2250712345678"


def test_civ_rejects_old_8_digits():
    with pytest.raises(ValidationError, match="10 chiffres"):
        validate_phone_number("+225 12 34 56 78", "225")


# ----------------------------------------------------------------------
# Cas réalistes
# ----------------------------------------------------------------------
def test_whatsapp_link_compatibility():
    """Un numéro validé doit produire un lien wa.me fonctionnel."""
    from apps.core.whatsapp import build_whatsapp_link

    phone = validate_phone_number("+223 70 12 34 56")
    url = build_whatsapp_link(phone, "Bonjour")
    assert "wa.me/22370123456" in url