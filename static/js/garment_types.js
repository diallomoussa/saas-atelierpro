(function () {
    "use strict";
    const container = document.getElementById("fieldsetContainer");
    const template = document.getElementById("emptyFieldTemplate");
    const totalForms = document.querySelector("input[name='form-TOTAL_FORMS']");
    const addBtn = document.getElementById("addFieldBtn");
    if (!container || !template || !totalForms || !addBtn) return;

    addBtn.addEventListener("click", function () {
        const index = parseInt(totalForms.value, 10);
        const html = template.innerHTML.replace(/__prefix__/g, index);
        const wrapper = document.createElement("div");
        wrapper.innerHTML = html.trim();
        const node = wrapper.firstChild;
        container.appendChild(node);
        totalForms.value = index + 1;
        attachRemove(node);
    });

    function attachRemove(row) {
        const btn = row.querySelector(".remove-field");
        const del = row.querySelector("input[name$='-DELETE']");
        if (!btn) return;
        btn.addEventListener("click", function () {
            if (del) { del.checked = true; row.style.display = "none"; }
            else { row.remove(); totalForms.value = Math.max(0, parseInt(totalForms.value, 10) - 1); }
        });
    }

    document.querySelectorAll(".field-row").forEach(attachRemove);
})();