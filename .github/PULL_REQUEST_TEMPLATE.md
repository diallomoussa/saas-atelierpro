## Description

<!-- Décrire le changement, son contexte, sa motivation -->

## Type de changement

- [ ] Bug fix
- [ ] Nouvelle fonctionnalité
- [ ] Refactor
- [ ] Documentation
- [ ] CI/CD / tooling

## Checklist obligatoire

- [ ] `pytest -q` → **464 passed, 0 échec**
- [ ] `python manage.py check` → 0 issue
- [ ] Aucun CDN ajouté (`static/vendor/` uniquement)
- [ ] Aucun `style="{% if %}"` dans les templates
- [ ] Aucune utilisation interdite de `related_manager` (voir `docs/architecture.md` §3.2)
- [ ] `.env` non commité
- [ ] Documentation mise à jour si nécessaire

## Issue liée

Closes #