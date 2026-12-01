/**
 * Formulaire Employé — bascule dynamique entre salaire mensuel
 * et prix par complet selon le mode de rémunération choisi.
 */
(function () {
    "use strict";

    const salaryTypeEl = document.getElementById("id_salary_type");
    const monthlyWrap = document.getElementById("monthlyFieldWrap");
    const perCompleteWrap = document.getElementById("perCompleteFieldWrap");

    if (!salaryTypeEl || !monthlyWrap || !perCompleteWrap) return;

    function updateVisibility() {
        const isMonthly = salaryTypeEl.value === "monthly";
        monthlyWrap.style.display = isMonthly ? "" : "none";
        perCompleteWrap.style.display = isMonthly ? "none" : "";
    }

    salaryTypeEl.addEventListener("change", updateVisibility);
    updateVisibility();
})();