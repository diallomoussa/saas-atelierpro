/* ============================================================
   AtelierPro — JS commun
   ============================================================ */
(function () {
    "use strict";

    // Auto-dismiss des alertes après 6 secondes
    document.querySelectorAll(".ap-alert[data-autodismiss]").forEach(function (el) {
        setTimeout(function () {
            el.style.transition = "opacity 0.3s ease";
            el.style.opacity = "0";
            setTimeout(function () { el.remove(); }, 300);
        }, 6000);
    });

    // Confirmation générique sur les liens/boutons avec data-confirm
    document.querySelectorAll("[data-confirm]").forEach(function (el) {
        el.addEventListener("click", function (evt) {
            var message = el.getAttribute("data-confirm") || "Confirmer cette action ?";
            if (!window.confirm(message)) {
                evt.preventDefault();
                evt.stopPropagation();
            }
        });
    });
})();