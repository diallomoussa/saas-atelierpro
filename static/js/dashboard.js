(function () {
    "use strict";

    const salesEl = document.getElementById("salesChartData");
    const statusEl = document.getElementById("statusChartData");
    if (!salesEl || !statusEl || typeof Chart === "undefined") return;

    // Thème global
    Chart.defaults.font.family = "'Inter', system-ui, -apple-system, sans-serif";
    Chart.defaults.font.size = 12;
    Chart.defaults.color = "#78716c";
    Chart.defaults.borderColor = "#e7e5e0";

    const sales = JSON.parse(salesEl.textContent);
    const status = JSON.parse(statusEl.textContent);

    new Chart(document.getElementById("salesChart"), {
        type: "line",
        data: {
            labels: sales.labels,
            datasets: [{
                label: "CA (FCFA)",
                data: sales.data,
                borderColor: "#3b5bdb",
                backgroundColor: (ctx) => {
                    const g = ctx.chart.ctx.createLinearGradient(0, 0, 0, 260);
                    g.addColorStop(0, "rgba(59, 91, 219, 0.22)");
                    g.addColorStop(1, "rgba(59, 91, 219, 0.00)");
                    return g;
                },
                borderWidth: 2.5,
                pointBackgroundColor: "#3b5bdb",
                pointBorderColor: "#fff",
                pointBorderWidth: 2,
                pointRadius: 4,
                pointHoverRadius: 6,
                fill: true,
                tension: 0.35,
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: "#0b1428",
                    titleFont: { weight: "600" },
                    padding: 10,
                    cornerRadius: 8,
                    displayColors: false,
                },
            },
            scales: {
                y: {
                    beginAtZero: true,
                    grid: { color: "#e7e5e0", drawBorder: false },
                    ticks: { callback: (v) => new Intl.NumberFormat("fr-FR").format(v) },
                },
                x: { grid: { display: false } },
            },
        },
    });

    new Chart(document.getElementById("statusChart"), {
        type: "doughnut",
        data: {
            labels: status.labels,
            datasets: [{
                data: status.data,
                backgroundColor: ["#a8a29e", "#3b5bdb", "#d97706", "#059669", "#0b1428", "#dc2626"],
                borderWidth: 0,
                hoverOffset: 6,
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: "65%",
            plugins: {
                legend: {
                    position: "right",
                    labels: { boxWidth: 10, boxHeight: 10, padding: 12, font: { size: 12 } },
                },
                tooltip: {
                    backgroundColor: "#0b1428",
                    padding: 10,
                    cornerRadius: 8,
                },
            },
        },
    });
})();