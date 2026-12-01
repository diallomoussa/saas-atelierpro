"""Widgets de formulaire custom."""

from __future__ import annotations

from django.forms.widgets import FileInput


class PhotoInput(FileInput):
    """Widget d'upload de photo — rendu minimal.

    Rendu via `templates/widgets/photo_input.html` : uniquement
    `<input type="file">` avec les attributs standard Django, sans
    les contrôles natifs Django (Actuellement / Effacer / Choisir un fichier).

    Les attributs par défaut (`class="photo-native-input"` et
    `accept="image/*"`) sont toujours appliqués pour que :
      - le CSS puisse cacher l'input (`.photo-native-input { display: none; }`)
      - le sélecteur de fichiers filtre les images
    """

    template_name = "widgets/photo_input.html"

    def __init__(self, attrs=None):
        default_attrs = {
            "class": "photo-native-input",
            "accept": "image/*",
        }
        if attrs:
            default_attrs.update(attrs)
        super().__init__(default_attrs)