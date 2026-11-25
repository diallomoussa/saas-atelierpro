/**
 * Module Commandes — gestion dynamique du formset articles.
 *
 * - Ajout / suppression de lignes.
 * - Chargement des mesures du client sélectionné dans les selects.
 * - Calcul du total (prix unitaire × quantité) en temps réel.
 */
(function () {
    "use strict";

    const container = document.getElementById("formsetContainer");
    const template = document.getElementById("emptyItemTemplate");
    const totalFormsInput = document.querySelector("input[name='items-TOTAL_FORMS']");
    const addBtn = document.getElementById("addItemBtn");
    const clientSelect = document.querySelector("select[name='client']");
    const totalEl = document.getElementById("liveTotal");

    if (!container || !template || !totalFormsInput || !addBtn) return;

    // -------- Ajout / suppression de lignes --------
    addBtn.addEventListener("click", function () {
        const index = parseInt(totalFormsInput.value, 10);
        const html = template.innerHTML.replace(/__prefix__/g, index);
        const wrapper = document.createElement("div");
        wrapper.innerHTML = html.trim();
        const node = wrapper.firstChild;
        container.appendChild(node);
        totalFormsInput.value = index + 1;
        attachHandlers(node);
        loadMeasurements(node);
        recalcTotal();
    });

    function attachHandlers(row) {
        const removeBtn = row.querySelector(".row-delete");
        const deleteInput = row.querySelector("input[name$='-DELETE']");
        if (removeBtn) {
            removeBtn.addEventListener("click", function () {
                if (deleteInput) {
                    deleteInput.checked = true;
                    row.style.display = "none";
                } else {
                    row.remove();
                    totalFormsInput.value = Math.max(0, parseInt(totalFormsInput.value, 10) - 1);
                }
                recalcTotal();
            });
        }

        // Recalcul du total à chaque changement
        row.querySelectorAll("input[name$='-quantity'], input[name$='-unit_price']")
            .forEach(function (input) {
                input.addEventListener("input", recalcTotal);
            });
    }

    // -------- Chargement des mesures (API JSON existante) --------
    function loadMeasurements(row) {
        const select = row.querySelector("select[name$='-measurement']");
        if (!select || !clientSelect) return;
        const clientId = clientSelect.value;
        if (!clientId) return;

        fetch(`/orders/api/client/${clientId}/measurements/`)
            .then((r) => r.json())
            .then((data) => {
                const currentValue = select.value;
                select.innerHTML = '<option value="">— Aucune —</option>';
                data.forEach((m) => {
                    const opt = document.createElement("option");
                    opt.value = m.id;
                    opt.textContent = m.text;
                    select.appendChild(opt);
                });
                if (currentValue) select.value = currentValue;
            })
            .catch((err) => console.error("Mesures:", err));
    }

    // Recharge toutes les mesures quand le client change
    if (clientSelect) {
        clientSelect.addEventListener("change", function () {
            document.querySelectorAll(".ap-formset-row").forEach(loadMeasurements);
        });
    }

    // -------- Calcul du total en temps réel --------
    function recalcTotal() {
        if (!totalEl) return;
        let total = 0;
        document.querySelectorAll(".ap-formset-row").forEach(function (row) {
            if (row.style.display === "none") return;
            const qtyInput = row.querySelector("input[name$='-quantity']");
            const priceInput = row.querySelector("input[name$='-unit_price']");
            if (!qtyInput || !priceInput) return;
            const q = parseFloat(qtyInput.value) || 0;
            const p = parseFloat(priceInput.value) || 0;
            total += q * p;
        });
        totalEl.textContent = total.toLocaleString("fr-FR", { maximumFractionDigits: 0 }) + " FCFA";
    }

    // -------- Initialisation --------
    document.querySelectorAll(".ap-formset-row").forEach(function (row) {
        attachHandlers(row);
        loadMeasurements(row);
    });
    recalcTotal();
})();