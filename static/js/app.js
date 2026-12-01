/* ============================================================
   AtelierPro — JS commun (v3)
   Fusion : topbar scroll-aware + confirmation générique
          + affichage du nom de fichier uploadé
   ============================================================ */
(function () {
    "use strict";

    document.addEventListener("DOMContentLoaded", function () {

        // ------------------------------------------------------------
        // 1. Topbar scroll-aware (ombre subtile au scroll)
        // ------------------------------------------------------------
        const topbar = document.getElementById("appTopbar");
        if (topbar) {
            const onScroll = () => {
                if (window.scrollY > 8) topbar.classList.add("scrolled");
                else topbar.classList.remove("scrolled");
            };
            window.addEventListener("scroll", onScroll, { passive: true });
            onScroll();
        }

        // ------------------------------------------------------------
        // 2. Confirmation générique via data-confirm
        // ------------------------------------------------------------
        document.querySelectorAll("[data-confirm]").forEach(function (el) {
            el.addEventListener("click", function (evt) {
                const msg = el.getAttribute("data-confirm") || "Confirmer cette action ?";
                if (!window.confirm(msg)) {
                    evt.preventDefault();
                    evt.stopPropagation();
                }
            });
        });

        // ------------------------------------------------------------
        // 3. Affiche le nom du fichier choisi à côté du bouton d'upload photo
        // ------------------------------------------------------------
        document.querySelectorAll(".photo-native-input").forEach(function (input) {
            const label = document.querySelector('label[for="' + input.id + '"]');
            if (!label) return;

            const originalText = label.innerHTML;

            input.addEventListener("change", function () {
                if (input.files && input.files.length > 0) {
                    const name = input.files[0].name;
                    label.innerHTML = '<i class="bi bi-check2"></i> ' + name;
                } else {
                    label.innerHTML = originalText;
                }
            });
        });

    });
})();