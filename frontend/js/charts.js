/**
 * Chart.js helper managing responsive dark/light theme charts.
 */

const activeCharts = new Map();

export function destroyAllCharts() {
  for (const chart of activeCharts.values()) {
    chart.destroy();
  }
  activeCharts.clear();
}

export function renderChart(canvasId, config) {
  const canvas = document.getElementById(canvasId);
  if (!canvas || typeof window.Chart === "undefined") {
    return null;
  }
  if (activeCharts.has(canvasId)) {
    activeCharts.get(canvasId).destroy();
  }

  const gridColor = "#E8EBEF";
  const tickColor = "#737B89";

  const mergedOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: { labels: { color: tickColor, boxWidth: 12 } },
      ...(config.options?.plugins || {}),
    },
    scales: {
      x: { grid: { color: gridColor }, ticks: { color: tickColor } },
      y: { beginAtZero: true, suggestedMax: 1.0, grid: { color: gridColor }, ticks: { color: tickColor } },
      ...(config.options?.scales || {}),
    },
    ...config.options,
  };

  const instance = new window.Chart(canvas, {
    type: config.type,
    data: config.data,
    options: mergedOptions,
  });
  activeCharts.set(canvasId, instance);
  return instance;
}
