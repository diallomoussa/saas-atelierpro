(function () {
    "use strict";

    const container = document.getElementById("formsetContainer");
    const template = document.getElementById("emptyItemTemplate");
    const totalFormsInput = document.querySelector("input[name='items-TOTAL_FORMS']");
    const addBtn = document.getElementById("addItemBtn");
    const clientSelect = document.querySelector("select[name='client']");

    if (!container || !template || !totalFormsInput || !addBtn) return;

    // Ajout d'une ligne
    addBtn.addEventListener("click", function () {
        const index = parseInt(totalFormsInput.value, 10);
        const html = template.innerHTML.replace(/__prefix__/g, index);
        const wrapper = document.createElement("div");
        wrapper.innerHTML = html.trim();
        const node = wrapper.firstChild;
        container.appendChild(node);
        totalFormsInput.value = index + 1;
        attachRemoveHandler(node);
        loadMeasurementsForRow(node);
    });

    // Suppression (DELETE)
    function attachRemoveHandler(row) {
        const btn = row.querySelector(".remove-item");
        if (!btn) return;
        btn.addEventListener("click", function () {
            const delInput = row.querySelector("input[name$='-DELETE']");
            if (delInput) {
                delInput.checked = true;
                row.style.display = "none";
            } else {
                row.remove();
                totalFormsInput.value = Math.max(0, parseInt(totalFormsInput.value, 10) - 1);
            }
        });
    }

    // Chargement des mesures du client
    function loadMeasurementsForRow(row) {
        const select = row.querySelector(".measurement-select, select[name$='-measurement']");
        if (!select || !clientSelect) return;
        const clientId = clientSelect.value;
        if (!clientId) return;
        fetch(`/orders/api/client/${clientId}/measurements/`)
            .then(r => r.json())
            .then(data => {
                select.innerHTML = '<option value="">— Aucune —</option>';
                data.forEach(m => {
                    const opt = document.createElement("option");
                    opt.value = m.id;
                    opt.textContent = m.text;
                    select.appendChild(opt);
                });
            })
            .catch(err => console.error("Mesures:", err));
    }

    // Recharge toutes les mesures quand le client change
    if (clientSelect) {
        clientSelect.addEventListener("change", function () {
            document.querySelectorAll(".order-item").forEach(loadMeasurementsForRow);
        });
    }

    // Attacher aux lignes initiales
    document.querySelectorAll(".order-item").forEach(row => {
        attachRemoveHandler(row);
        loadMeasurementsForRow(row);
    });
})();