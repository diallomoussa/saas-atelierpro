(function () {
    "use strict";

    // ==================================================================
    // Quick view
    // ==================================================================
    var quickModalEl = document.getElementById("quickViewModal");
    var quickModal = quickModalEl ? new bootstrap.Modal(quickModalEl) : null;
    var quickContent = document.getElementById("quickViewContent");

    document.addEventListener("click", function (event) {
        var btn = event.target.closest("[data-quick-view]");
        if (!btn || !quickModal) return;
        event.preventDefault();

        var pk = btn.getAttribute("data-quick-view");
        var slug = btn.getAttribute("data-tenant-slug");
        var url = "/catalog/boutique/" + slug + "/api/item/" + pk + "/quick-view/";

        quickContent.innerHTML =
            '<div class="modal-body text-center py-5">' +
            '<div class="spinner-border text-primary" role="status"><span class="visually-hidden">Chargement…</span></div>' +
            '</div>';

        quickModal.show();

        fetch(url)
            .then(function (r) { return r.json(); })
            .then(function (data) {
                renderQuickView(data);
            })
            .catch(function (err) {
                console.error("Quick view error:", err);
                quickContent.innerHTML =
                    '<div class="modal-body text-center py-5 text-danger">Erreur de chargement.</div>';
            });
    });

    function renderQuickView(data) {
        var imagesHtml = "";
        if (data.images && data.images.length > 0) {
            imagesHtml =
                '<div class="ap-quick-image-main"><img id="quickMainImage" src="' + data.images[0] + '" alt="' + escapeHtml(data.name) + '"></div>';
            if (data.images.length > 1) {
                imagesHtml += '<div class="ap-quick-thumbs">';
                for (var i = 0; i < data.images.length; i++) {
                    imagesHtml +=
                        '<button type="button" class="ap-quick-thumb ' + (i === 0 ? "is-active" : "") +
                        '" data-src="' + data.images[i] + '"><img src="' + data.images[i] + '" alt=""></button>';
                }
                imagesHtml += "</div>";
            }
        } else {
            imagesHtml =
                '<div class="ap-quick-image-main" style="display:flex;align-items:center;justify-content:center;color:var(--ap-text-light);font-size:3rem;"><i class="bi bi-image"></i></div>';
        }

        var priceHtml = "";
        if (data.has_promo) {
            priceHtml =
                '<div class="ap-quick-price">' +
                '<span class="ap-quick-price-old">' + data.price_display + '</span>' +
                '<span class="ap-quick-price-new">' + data.promo_display + '</span>' +
                '<span class="ap-badge ap-badge-danger">-' + data.discount + '%</span>' +
                '</div>';
        } else {
            priceHtml = '<div class="ap-quick-price"><span class="ap-quick-price-new">' + data.price_display + '</span></div>';
        }

        // ------------------------------------------------------------------
        // Boutons d'action — styles INLINE (indépendants du CSS)
        // ------------------------------------------------------------------
        var actionsHtml = '<div style="display: flex; flex-direction: column; gap: 8px; margin-top: 16px;">';

        if (data.whatsapp_url) {
            actionsHtml +=
                '<a href="' + data.whatsapp_url + '" target="_blank" rel="noopener" ' +
                'style="display: block; width: 100%; box-sizing: border-box; text-align: center; ' +
                'padding: 12px 16px; background: #3b5bdb; border: 1px solid #3b5bdb; color: #ffffff; ' +
                'border-radius: 8px; font-weight: 500; text-decoration: none; font-size: 0.92rem; line-height: 1.4;">' +
                '<i class="bi bi-whatsapp" style="margin-right: 8px;"></i>Commander sur WhatsApp</a>';
        }

        actionsHtml +=
            '<a href="' + data.detail_url + '" ' +
            'style="display: block; width: 100%; box-sizing: border-box; text-align: center; ' +
            'padding: 12px 16px; background: transparent; border: 1px solid #d1d5db; color: #1c1917; ' +
            'border-radius: 8px; font-weight: 500; text-decoration: none; font-size: 0.92rem; line-height: 1.4;">' +
            'Voir la fiche complète</a>';

        actionsHtml += '</div>';

        quickContent.innerHTML =
            '<div class="modal-header border-0">' +
            '<h5 class="modal-title" id="quickViewModalLabel">' + escapeHtml(data.name) + '</h5>' +
            '<button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Fermer"></button>' +
            "</div>" +
            '<div class="modal-body p-0">' +
            '<div class="row g-0">' +
            '<div class="col-12 col-md-6">' + imagesHtml + "</div>" +
            '<div class="col-12 col-md-6" style="padding: 24px;">' +
            '<div class="ap-quick-category">' + escapeHtml(data.category) +
            (data.subcategory ? " · " + escapeHtml(data.subcategory) : "") +
            (data.brand ? " · " + escapeHtml(data.brand) : "") +
            "</div>" +
            priceHtml +
            '<div class="ap-quick-stock ' + (data.in_stock ? "in-stock" : "out-of-stock") + '">' +
            (data.in_stock ? "✓ En stock" : "✗ Épuisé") +
            "</div>" +
            (data.description
                ? '<p class="ap-quick-description">' + escapeHtml(data.description).substring(0, 200) + (data.description.length > 200 ? "…" : "") + "</p>"
                : "") +
            actionsHtml +
            "</div>" +
            "</div>" +
            "</div>";
    }

    // Miniatures de la quick view
    document.addEventListener("click", function (event) {
        var thumb = event.target.closest(".ap-quick-thumb");
        if (!thumb) return;
        var main = document.getElementById("quickMainImage");
        if (!main) return;
        main.src = thumb.getAttribute("data-src");
        document.querySelectorAll(".ap-quick-thumb").forEach(function (b) {
            b.classList.remove("is-active");
        });
        thumb.classList.add("is-active");
    });

    // ==================================================================
    // Favoris (toggle AJAX)
    // ==================================================================
    document.addEventListener("click", function (event) {
        var btn = event.target.closest("[data-toggle-fav]");
        if (!btn) return;
        event.preventDefault();
        event.stopPropagation();

        var pk = btn.getAttribute("data-toggle-fav");
        var slug = btn.getAttribute("data-tenant-slug");
        var url = "/catalog/boutique/" + slug + "/api/favorite/" + pk + "/toggle/";

        var csrfToken = getCsrfToken();
        if (!csrfToken) {
            console.error("CSRF token introuvable");
            return;
        }

        fetch(url, {
            method: "POST",
            headers: {
                "X-CSRFToken": csrfToken,
                "X-Requested-With": "XMLHttpRequest",
            },
        })
            .then(function (r) { return r.json(); })
            .then(function (data) {
                var icon = btn.querySelector("i");
                if (data.is_favorite) {
                    btn.classList.add("is-active");
                    icon.classList.remove("bi-heart");
                    icon.classList.add("bi-heart-fill");
                } else {
                    btn.classList.remove("is-active");
                    icon.classList.remove("bi-heart-fill");
                    icon.classList.add("bi-heart");
                }
                // Mettre à jour le compteur s'il existe
                var counter = document.getElementById("fav-count-inline");
                if (counter) counter.textContent = data.count;
            })
            .catch(function (err) {
                console.error("Favorite toggle error:", err);
            });
    });

    // ==================================================================
    // Helpers
    // ==================================================================
    function getCsrfToken() {
        // 1. Meta tag
        var meta = document.querySelector('meta[name="csrf-token"]');
        if (meta) return meta.getAttribute("content");
        // 2. Cookie
        var match = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/);
        if (match) return match[1];
        // 3. Hidden input dans un form
        var input = document.querySelector("input[name='csrfmiddlewaretoken']");
        if (input) return input.value;
        return null;
    }

    function escapeHtml(text) {
        if (!text) return "";
        var div = document.createElement("div");
        div.textContent = text;
        return div.innerHTML;
    }
})();