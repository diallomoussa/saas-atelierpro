"""Generation de QR codes en data URI (v1.5.0).

Utilise la librairie `qrcode` (deja dans requirements/base.txt).
Le data URI peut etre insere directement dans un <img src="..."> HTML,
notamment dans un PDF WeasyPrint (pas de fichier a heberger, pas d URL
externe a charger).
"""
from __future__ import annotations

import base64
from io import BytesIO

import qrcode


def qr_data_uri(data: str, box_size: int = 6, border: int = 2) -> str:
    """Retourne un data URI PNG pour le texte donne.

    - `data` vide -> chaine vide (permet un {% if qr_uri %} cote template).
    - Correction d erreur M (~15%), suffisant pour un usage reçu papier.
    - Couleur indigo AtelierPro (#0b1428), fond blanc (contraste optimal).
    """
    if not data:
        return ""

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    qr.add_data(data)
    qr.make(fit=True)

    img = qr.make_image(fill_color="#0b1428", back_color="white")
    buf = BytesIO()
    img.save(buf, format="PNG")
    encoded = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"
