/**
 * Real-time 60-second heart-rate line graph, drawn on a <canvas> with
 * plain 2D drawing calls (no charting library). One sample is pushed per
 * WebSocket tick, which arrives roughly once a second, so 60 samples ≈ the
 * last 60 seconds.
 */

const HR_HISTORY_LENGTH = 60;
let hrHistory = [];

const ZONE_COLOR_VARS = {
  blue: "--zone-blue",
  green: "--zone-green",
  yellow: "--zone-yellow",
  red: "--zone-red",
};

function initHrGraph(canvasId) {
  const canvas = document.getElementById(canvasId);
  const ctx = canvas.getContext("2d");

  function resize() {
    canvas.width = canvas.clientWidth;
    canvas.height = canvas.clientHeight;
  }
  resize();
  window.addEventListener("resize", resize);

  return { canvas, ctx };
}

function pushHrSample(bpm) {
  hrHistory.push(bpm);
  if (hrHistory.length > HR_HISTORY_LENGTH) {
    hrHistory.shift();
  }
}

function cssColor(varName, fallback) {
  const value = getComputedStyle(document.documentElement).getPropertyValue(varName).trim();
  return value || fallback;
}

function drawHrGraph(ctx, canvas, zoneConfig, currentZone) {
  const w = canvas.width;
  const h = canvas.height;
  if (w === 0 || h === 0) return;
  ctx.clearRect(0, 0, w, h);

  const blueMax = zoneConfig ? zoneConfig.blue_max : 100;
  const yellowMax = zoneConfig ? zoneConfig.yellow_max : 160;
  const yMin = Math.max(30, blueMax - 40);
  const yMax = yellowMax + 30;

  const yFor = (bpm) => {
    const clamped = Math.min(yMax, Math.max(yMin, bpm));
    return h - ((clamped - yMin) / (yMax - yMin)) * h;
  };

  if (zoneConfig) {
    ctx.strokeStyle = "rgba(255, 255, 255, 0.15)";
    ctx.lineWidth = 1;
    [zoneConfig.blue_max, zoneConfig.green_max, zoneConfig.yellow_max].forEach((threshold) => {
      const y = yFor(threshold);
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
      ctx.stroke();
    });
  }

  ctx.strokeStyle = cssColor(ZONE_COLOR_VARS[currentZone], cssColor("--muted", "#6b7680"));
  ctx.lineWidth = 3;
  ctx.lineJoin = "round";
  ctx.beginPath();
  let penDown = false;
  hrHistory.forEach((bpm, i) => {
    const x = (i / (HR_HISTORY_LENGTH - 1)) * w;
    if (bpm == null) {
      penDown = false;
      return;
    }
    const y = yFor(bpm);
    if (!penDown) {
      ctx.moveTo(x, y);
      penDown = true;
    } else {
      ctx.lineTo(x, y);
    }
  });
  ctx.stroke();
}
