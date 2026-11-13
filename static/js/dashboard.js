(function () {
    "use strict";
    const salesEl = document.getElementById("salesChartData");
    const statusEl = document.getElementById("statusChartData");
    if (!salesEl || !statusEl || typeof Chart === "undefined") return;

    const sales = JSON.parse(document.getElementById("salesChartData").textContent);
    const status = JSON.parse(document.getElementById("statusChartData").textContent);

    new Chart(document.getElementById("salesChart"), {
        type: "line",
        data: {
            labels: sales.labels,
            datasets: [{
                label: "CA (FCFA)",
                data: sales.data,
                borderColor: "#1f3a5f",
                backgroundColor: "rgba(31,58,95,0.1)",
                fill: true,
                tension: 0.3,
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: { y: { beginAtZero: true } },
        },
    });

    new Chart(document.getElementById("statusChart"), {
        type: "doughnut",
        data: {
            labels: status.labels,
            datasets: [{
                data: status.data,
                backgroundColor: [
                    "#9ca3af", "#2563eb", "#d97706",
                    "#059669", "#1f3a5f", "#dc2626",
                ],
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { position: "right" } },
        },
    });
})();