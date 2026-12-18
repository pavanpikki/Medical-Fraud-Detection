(() => {
  const canvas = document.getElementById("probabilityGauge");
  if (!canvas || !window.Chart) return;

  const probability = Math.max(0, Math.min(100, Number(canvas.dataset.probability) || 0));
  const isFraud = canvas.dataset.fraud === "true";
  const color = isFraud ? "#dc5b55" : "#0f766e";
  const remainder = getComputedStyle(document.documentElement).getPropertyValue("--border").trim();
  let gauge;

  const render = () => {
    if (gauge) gauge.destroy();
    gauge = new Chart(canvas, {
      type: "doughnut",
      data: {
        datasets: [{
          data: [probability, 100 - probability],
          backgroundColor: [color, remainder],
          borderWidth: 0,
          circumference: 180,
          rotation: 270,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "78%",
        plugins: { legend: { display: false }, tooltip: { enabled: false } },
      },
    });
  };
  render();
  document.addEventListener("themechange", render);
})();
