const picker = document.getElementById("method-picker");
const panels = document.querySelectorAll("[data-method-panel]");
const data = JSON.parse(document.getElementById("chart-data").textContent);
const drawn = new Set();
const colors = ["#3157d5", "#ffb800", "#12a594", "#e5604d", "#8b5cf6", "#38a3d9", "#d9468f", "#7a8699"];

function drawCharts(method) {
  if (drawn.has(method) || typeof Chart === "undefined") return;
  const { shares, months } = data[method];
  const doughnut = document.getElementById(`shares-${method}`);
  if (doughnut) {
    new Chart(doughnut, {
      type: "doughnut",
      data: {
        labels: shares.map(([name]) => name),
        datasets: [{
          label: "DH par mois",
          data: shares.map(([, amount]) => amount),
          backgroundColor: shares.map((_, index) => colors[index % colors.length]),
        }],
      },
      options: { animation: false, maintainAspectRatio: false, cutout: "65%", plugins: { legend: { position: "bottom" } } },
    });
  }
  const bars = document.getElementById(`months-${method}`);
  if (bars) {
    new Chart(bars, {
      type: "bar",
      data: {
        labels: months.map(([month]) => month),
        datasets: [{
          label: "DH",
          data: months.map(([, amount]) => amount),
          backgroundColor: colors[0],
          borderRadius: 6,
        }],
      },
      options: {
        animation: false,
        maintainAspectRatio: false,
        scales: { y: { beginAtZero: true, title: { display: true, text: "DH" } } },
        plugins: { legend: { display: false } },
      },
    });
  }
  drawn.add(method);
}

function selectMethod() {
  const selected = picker.querySelector("input:checked").value;
  for (const panel of panels) {
    panel.hidden = panel.dataset.methodPanel !== selected;
  }
  drawCharts(selected);
}

picker.addEventListener("change", selectMethod);
selectMethod();
