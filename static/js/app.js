/* ============================================================
   AtelierPro — JS commun (v2)
   ============================================================ */
(function () {
    "use strict";

    // Topbar scroll-aware (ombre subtile au scroll)
    const topbar = document.getElementById("appTopbar");
    if (topbar) {
        const onScroll = () => {
            if (window.scrollY > 8) topbar.classList.add("scrolled");
            else topbar.classList.remove("scrolled");
        };
        window.addEventListener("scroll", onScroll, { passive: true });
        onScroll();
    }

    // Confirmation générique via data-confirm
    document.querySelectorAll("[data-confirm]").forEach(function (el) {
        el.addEventListener("click", function (evt) {
            const msg = el.getAttribute("data-confirm") || "Confirmer cette action ?";
            if (!window.confirm(msg)) {
                evt.preventDefault();
                evt.stopPropagation();
            }
        });
    });
})();