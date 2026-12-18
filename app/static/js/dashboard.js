(() => {
  if (!window.Chart) return;

  Chart.defaults.font.family = '"Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif';
  Chart.defaults.font.size = 10;
  Chart.defaults.color = getComputedStyle(document.documentElement).getPropertyValue("--text-secondary").trim();

  const colors = {
    text: () => getComputedStyle(document.documentElement).getPropertyValue("--text-secondary").trim(),
    grid: () => getComputedStyle(document.documentElement).getPropertyValue("--border").trim(),
  };
  const charts = [];
  const fraudCanvas = document.getElementById("fraudChart");
  if (fraudCanvas) {
    charts.push(new Chart(fraudCanvas, {
      type: "doughnut",
      data: {
        labels: ["Potential Fraud", "Genuine"],
        datasets: [{
          data: [Number(fraudCanvas.dataset.fraud), Number(fraudCanvas.dataset.genuine)],
          backgroundColor: ["#dc5b55", "#0f766e"],
          borderWidth: 0,
          hoverOffset: 5,
        }],
      },
      options: {
        maintainAspectRatio: false,
        cutout: "74%",
        plugins: { legend: { display: false }, tooltip: { padding: 10, cornerRadius: 8 } },
      },
    }));
  }

  const riskCanvas = document.getElementById("riskChart");
  if (riskCanvas) {
    charts.push(new Chart(riskCanvas, {
      type: "bar",
      data: {
        labels: ["Low", "Medium", "High", "Critical"],
        datasets: [{
          data: ["low", "medium", "high", "critical"].map((level) => Number(riskCanvas.dataset[level])),
          backgroundColor: ["#22a06b", "#d99b19", "#e8753d", "#dc5b55"],
          borderRadius: 6,
          maxBarThickness: 44,
        }],
      },
      options: {
        maintainAspectRatio: false,
        plugins: { legend: { display: false }, tooltip: { padding: 10, cornerRadius: 8 } },
        scales: {
          x: { grid: { display: false }, border: { display: false }, ticks: { color: colors.text } },
          y: { beginAtZero: true, grid: { color: colors.grid }, border: { display: false }, ticks: { precision: 0, color: colors.text, padding: 8 } },
        },
      },
    }));
  }

  document.addEventListener("themechange", () => {
    Chart.defaults.color = colors.text();
    charts.forEach((chart) => {
      if (chart.options.scales) {
        if (chart.options.scales.x) chart.options.scales.x.ticks.color = colors.text();
        if (chart.options.scales.y) {
          chart.options.scales.y.ticks.color = colors.text();
          chart.options.scales.y.grid.color = colors.grid();
        }
      }
      chart.update("none");
    });
  });
})();
