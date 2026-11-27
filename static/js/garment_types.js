/**
 * Éditeur de champs pour les types de vêtements.
 * Ajout, suppression et prévisualisation en temps réel du schéma.
 */
(function () {
    "use strict";

    const container = document.getElementById("fieldsetContainer");
    const template = document.getElementById("emptyFieldTemplate");
    const totalForms = document.querySelector("input[name='form-TOTAL_FORMS']");
    const addBtn = document.getElementById("addFieldBtn");
    const preview = document.getElementById("schemaPreview");

    if (!container || !template || !totalForms || !addBtn) return;

    // -------- Ajout d'une ligne --------
    addBtn.addEventListener("click", function () {
        const index = parseInt(totalForms.value, 10);
        const html = template.innerHTML.replace(/__prefix__/g, index);
        const wrapper = document.createElement("div");
        wrapper.innerHTML = html.trim();
        const node = wrapper.firstChild;
        container.appendChild(node);
        totalForms.value = index + 1;
        attachHandlers(node);
        updatePreview();
    });

    // -------- Suppression --------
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
                    totalForms.value = Math.max(0, parseInt(totalForms.value, 10) - 1);
                }
                updatePreview();
            });
        }

        // Écoute pour l'aperçu en temps réel
        row.querySelectorAll("input").forEach(function (input) {
            input.addEventListener("input", updatePreview);
        });
    }

    // -------- Aperçu en temps réel --------
    function updatePreview() {
        if (!preview) return;
        const rows = document.querySelectorAll(".ap-field-row");
        const items = [];
        rows.forEach(function (row) {
            if (row.style.display === "none") return;
            const keyInput = row.querySelector("input[name$='-key']");
            const labelInput = row.querySelector("input[name$='-label']");
            const unitInput = row.querySelector("input[name$='-unit']");
            if (!keyInput || !labelInput) return;
            const key = keyInput.value.trim();
            const label = labelInput.value.trim();
            const unit = unitInput ? unitInput.value.trim() : "";
            if (key && label) {
                items.push({ key, label, unit });
            }
        });

        if (items.length === 0) {
            preview.innerHTML = '<p class="ap-text-muted small mb-0">Aucun champ configuré.</p>';
            return;
        }

        const list = items
            .map(function (item) {
                const unit = item.unit ? ` <span style="color:var(--ap-text-light);">(${item.unit})</span>` : "";
                return `<li>${item.label}${unit} <span style="color:var(--ap-text-light);font-size:0.7rem;">· ${item.key}</span></li>`;
            })
            .join("");

        preview.innerHTML = '<ul>' + list + '</ul>';
    }

    // -------- Initialisation --------
    document.querySelectorAll(".ap-field-row").forEach(function (row) {
        attachHandlers(row);
    });
    updatePreview();
})();