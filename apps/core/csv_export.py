"""Helper générique pour exporter des données en CSV."""

from __future__ import annotations

import csv
from datetime import date
from decimal import Decimal

from django.http import HttpResponse
from django.utils import timezone


def csv_response(
    *,
    filename_base: str,
    headers: list[str],
    rows: list[list],
) -> HttpResponse:
    """Retourne une réponse HTTP CSV prête à télécharger.

    - Séparateur ";" (compatible Excel FR)
    - Encodage UTF-8 avec BOM (Excel reconnaît les accents)
    - Valeurs vides converties en chaîne vide
    - Dates formatées en JJ/MM/AAAA
    - Montants en notation décimale simple (sans séparateur de milliers)
    """
    today = timezone.localdate().isoformat()
    response = HttpResponse(content_type="text/csv; charset=utf-8-sig")
    response["Content-Disposition"] = (
        f'attachment; filename="{filename_base}-{today}.csv"'
    )

    # BOM UTF-8 pour Excel
    response.write("\ufeff")

    writer = csv.writer(response, delimiter=";", quoting=csv.QUOTE_MINIMAL)
    writer.writerow(headers)

    for row in rows:
        writer.writerow([_format_value(v) for v in row])

    return response


def _format_value(value) -> str:
    """Formate une valeur pour le CSV."""
    if value is None:
        return ""
    if isinstance(value, date):
        return value.strftime("%d/%m/%Y")
    if isinstance(value, Decimal):
        return str(value)
    return str(value)