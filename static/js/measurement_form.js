/**
 * Recharge dynamiquement les champs de mesure quand l'utilisateur
 * change de type de vêtement dans le formulaire de saisie.
 *
 * Stratégie : on reload la page avec ?garment_type=<id> pour que
 * Django reconstruise le formulaire avec les bons champs. C'est la
 * solution la plus simple et la plus fiable (pas de duplication JS
 * du schéma côté client).
 */
(function () {
    "use strict";

    const typeSelect = document.getElementById("id_garment_type");
    if (!typeSelect) return;

    // Au chargement, on note le type actuel
    const initialType = typeSelect.value;

    typeSelect.addEventListener("change", function () {
        const newType = typeSelect.value;
        if (!newType || newType === initialType) return;

        // Recharge avec le nouveau type (formulaire reconstruit côté serveur)
        const url = new URL(window.location.href);
        url.searchParams.set("garment_type", newType);
        window.location.href = url.toString();
    });
})();