/* ── AirSense Dashboard JS ─────────────────────────────────────── */
"use strict";

const API = "";
let map, markers = {}, citiesData = [], activeCity = null;
let hourlyChart = null, predChart = null;

/* ── SVG ICON HELPER ────────────────────────────────────────────── */
function icon(id, size = 14) {
  return `<svg width="${size}" height="${size}" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><use href="#${id}"/></svg>`;
}

/* ── AQI CATEGORY ICON ──────────────────────────────────────────── */
function aqiIcon(category) {
  const map = {
    "Good":          "ic-check-circle",
    "Moderate":      "ic-info",
    "Unhealthy*":    "ic-alert-triangle",
    "Unhealthy":     "ic-alert-triangle",
    "Very Unhealthy":"ic-shield",
    "Hazardous":     "ic-shield",
  };
  return map[category] || "ic-activity";
}

/* ── CLOCK ─────────────────────────────────────────────────────── */
function updateClock() {
  const el = document.getElementById("clock");
  if (el) el.textContent = new Date().toLocaleTimeString("en-IN", { hour12: false });
}
setInterval(updateClock, 1000);
updateClock();

/* ── MAP INIT ───────────────────────────────────────────────────── */
function initMap() {
  map = L.map("map", { center: [22.5, 78.5], zoom: 5, zoomControl: false });
  L.control.zoom({ position: "topright" }).addTo(map);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "© OpenStreetMap contributors", maxZoom: 18
  }).addTo(map);
}

/* ── MARKER ─────────────────────────────────────────────────────── */
function createMarker(city) {
  const size = city.aqi > 200 ? 42 : city.aqi > 100 ? 36 : 30;
  const icon = L.divIcon({
    className: "",
    html: `<div class="aqi-marker" style="width:${size}px;height:${size}px;background:${city.color};box-shadow:0 0 ${size/2}px ${city.color}55;">${city.aqi}</div>`,
    iconSize: [size, size], iconAnchor: [size/2, size/2]
  });

  const marker = L.marker([city.lat, city.lon], { icon })
    .addTo(map)
    .bindPopup(makePopup(city), { maxWidth: 210 });

  marker.on("click", () => loadCityDetail(city.name));
  markers[city.name] = marker;
}

function makePopup(city) {
  return `
    <div style="min-width:170px;">
      <div class="popup-city-name">
        <svg width="14" height="14" fill="none" stroke="${city.color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><use href="#ic-map-pin"/></svg>
        ${city.name}
      </div>
      <div class="popup-aqi" style="color:${city.color}">${city.aqi}</div>
      <div class="popup-cat">${city.category} · Risk: ${city.risk}</div>
      <button class="popup-btn" onclick="loadCityDetail('${city.name}')">
        <svg width="12" height="12" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><use href="#ic-activity"/></svg>
        View Details
      </button>
    </div>`;
}

/* ── LOAD ALL CITIES ────────────────────────────────────────────── */
async function loadCities() {
  try {
    const res = await fetch(`${API}/api/cities`);
    citiesData = await res.json();
    citiesData.sort((a, b) => b.aqi - a.aqi);

    Object.values(markers).forEach(m => map.removeLayer(m));
    markers = {};
    citiesData.forEach(createMarker);

    renderCityList(citiesData);
    document.getElementById("cityCount").textContent = citiesData.length;
  } catch (e) {
    console.error("Failed loading cities", e);
  }
}

/* ── CITY LIST ──────────────────────────────────────────────────── */
function renderCityList(cities) {
  const list = document.getElementById("cityList");
  list.innerHTML = cities.map((c, i) => `
    <div class="city-row ${activeCity === c.name ? 'active' : ''}"
         onclick="loadCityDetail('${c.name}')"
         id="row-${c.name.replace(/\s/g,'_')}">
      <span class="city-rank">${i+1}</span>
      <span class="city-dot" style="background:${c.color};box-shadow:0 0 6px ${c.color}88"></span>
      <div class="city-info">
        <div class="city-name-text">${c.name}</div>
        <div class="city-category">${c.category}</div>
      </div>
      <span class="city-aqi-badge" style="color:${c.color}">${c.aqi}</span>
    </div>`).join("");
}

function filterCities() {
  const q = document.getElementById("citySearch").value.toLowerCase();
  const filtered = citiesData.filter(c => c.name.toLowerCase().includes(q));
  renderCityList(filtered);
}

/* ── STATS BAR ──────────────────────────────────────────────────── */
async function loadStats() {
  try {
    const res = await fetch(`${API}/api/stats`);
    const s = await res.json();
    document.getElementById("statCities").textContent = s.total_cities;
    document.getElementById("statAvg").textContent = s.avg_aqi;
    document.getElementById("statWorst").textContent = `${s.worst_city} (${s.max_aqi})`;
    document.getElementById("statBest").textContent = `${s.best_city} (${s.min_aqi})`;
    document.getElementById("statUnhealthy").textContent = s.unhealthy_count;
    document.getElementById("statGood").textContent = s.good_count;
  } catch(e) { console.error("Stats error", e); }
}

/* ── CITY DETAIL ────────────────────────────────────────────────── */
async function loadCityDetail(name) {
  activeCity = name;

  document.querySelectorAll(".city-row").forEach(r => r.classList.remove("active"));
  const row = document.getElementById(`row-${name.replace(/\s/g,'_')}`);
  if (row) row.classList.add("active");

  if (markers[name]) {
    map.setView(markers[name].getLatLng(), 7, { animate: true });
    markers[name].openPopup();
  }

  document.getElementById("panelPlaceholder").style.display = "none";
  const detail = document.getElementById("cityDetail");
  detail.style.display = "block";
  detail.innerHTML = `
    <div style="text-align:center;padding:40px;color:var(--text3);font-family:var(--font-mono);display:flex;align-items:center;justify-content:center;gap:8px;">
      <svg width="16" height="16" class="spin" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><use href="#ic-refresh"/></svg>
      Loading ${name}…
    </div>`;

  try {
    const res = await fetch(`${API}/api/city/${encodeURIComponent(name)}`);
    const city = await res.json();
    renderCityDetail(city);
  } catch(e) {
    detail.innerHTML = `<div style="color:var(--danger);padding:20px;display:flex;align-items:center;gap:8px;">
      <svg width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><use href="#ic-alert-triangle"/></svg>
      Error loading city data.
    </div>`;
  }
}

function renderCityDetail(city) {
  const pct = Math.min(100, (city.aqi / 500) * 100);
  const polls = city.pollutants;
  const iconId = aqiIcon(city.category);

  const detail = document.getElementById("cityDetail");
  detail.innerHTML = `
    <div class="detail-header">
      <div class="detail-status-icon" style="background:${city.color}22;color:${city.color}">
        <svg width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><use href="#${iconId}"/></svg>
      </div>
      <div>
        <div class="detail-city-name">${city.name}</div>
        <div class="detail-meta">
          <svg width="10" height="10" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><use href="#ic-map-pin"/></svg>
          Pop: ${(city.population/1e6).toFixed(2)}M &nbsp;·&nbsp; ${city.lat.toFixed(2)}°N ${city.lon.toFixed(2)}°E
        </div>
      </div>
    </div>

    <div class="aqi-big-card" style="border-color:${city.color}44">
      <div class="aqi-number" style="color:${city.color}">${city.aqi}</div>
      <div class="aqi-info">
        <div class="aqi-category-label" style="color:${city.color}">${city.category}</div>
        <div class="aqi-risk">
          <svg width="11" height="11" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><use href="#ic-shield"/></svg>
          Health Risk: ${city.risk}
        </div>
        <div class="aqi-bar-wrap">
          <div class="aqi-bar-fill" style="width:${pct}%;background:${city.color}"></div>
        </div>
      </div>
    </div>

    <div class="section-title">
      ${icon("ic-cloud", 11)}
      Pollutant Levels
    </div>
    <div class="pollutants-grid">
      <div class="poll-card"><div class="poll-name">PM2.5</div><div class="poll-val">${polls['PM2.5']}</div><div class="poll-unit">µg/m³</div></div>
      <div class="poll-card"><div class="poll-name">PM10</div><div class="poll-val">${polls['PM10']}</div><div class="poll-unit">µg/m³</div></div>
      <div class="poll-card"><div class="poll-name">NO₂</div><div class="poll-val">${polls['NO2']}</div><div class="poll-unit">µg/m³</div></div>
      <div class="poll-card"><div class="poll-name">SO₂</div><div class="poll-val">${polls['SO2']}</div><div class="poll-unit">µg/m³</div></div>
      <div class="poll-card"><div class="poll-name">CO</div><div class="poll-val">${polls['CO']}</div><div class="poll-unit">mg/m³</div></div>
      <div class="poll-card"><div class="poll-name">O₃</div><div class="poll-val">${polls['O3']}</div><div class="poll-unit">µg/m³</div></div>
    </div>

    <div class="health-advice">
      <svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><use href="#ic-heart-pulse"/></svg>
      ${city.health_advice}
    </div>

    <div class="chart-wrap">
      <div class="chart-title">
        ${icon("ic-activity", 11)}
        24-Hour AQI Trend
      </div>
      <canvas id="hourlyChart"></canvas>
    </div>

    <div class="detail-actions">
      <button class="btn-primary" onclick="openPredictionModal('${city.name}')">
        ${icon("ic-trending-up", 13)}
        ML Forecast
      </button>
      <button class="btn-secondary" onclick="openHistoryModal('${city.name}')">
        ${icon("ic-calendar", 13)}
        History
      </button>
    </div>

    <div class="updated-time">
      ${icon("ic-clock", 9)}
      Updated: ${city.updated}
    </div>
  `;

  renderHourlyChart(city.hourly);
  window._currentCity = city;
}

function renderHourlyChart(hourly) {
  const ctx = document.getElementById("hourlyChart");
  if (!ctx) return;
  if (hourlyChart) hourlyChart.destroy();

  hourlyChart = new Chart(ctx, {
    type: "line",
    data: {
      labels: hourly.map(h => h.hour),
      datasets: [{
        data: hourly.map(h => h.aqi),
        borderColor: "#00d4ff",
        backgroundColor: "rgba(0,212,255,.08)",
        fill: true, tension: 0.4, pointRadius: 2,
        pointBackgroundColor: hourly.map(h => h.color),
        borderWidth: 2,
      }]
    },
    options: {
      responsive: true, maintainAspectRatio: true,
      plugins: { legend: { display: false }, tooltip: {
        backgroundColor: "#0f1318", borderColor: "#1e2733", borderWidth: 1,
        titleColor: "#8a9ab5", bodyColor: "#e2eaf5",
        callbacks: { label: i => `AQI: ${i.raw}` }
      }},
      scales: {
        x: { ticks: { color: "#4a5a72", font: { family: "DM Mono", size: 9 }, maxTicksLimit: 8 }, grid: { color: "#1e2733" } },
        y: { ticks: { color: "#4a5a72", font: { family: "DM Mono", size: 9 } }, grid: { color: "#1e2733" } }
      }
    }
  });
}

/* ── ML FORECAST MODAL ──────────────────────────────────────────── */
async function openPredictionModal(name) {
  const modal = document.getElementById("modalOverlay");
  const content = document.getElementById("modalContent");
  modal.classList.add("open");
  content.innerHTML = `
    <div style="text-align:center;padding:40px;color:var(--text3);font-family:var(--font-mono);display:flex;align-items:center;justify-content:center;gap:8px;">
      <svg width="16" height="16" class="spin" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><use href="#ic-refresh"/></svg>
      Loading ML predictions…
    </div>`;

  try {
    const res = await fetch(`${API}/api/predict/${encodeURIComponent(name)}?hours=24`);
    const data = await res.json();
    const city = window._currentCity;
    const iconId = aqiIcon(city.category);

    content.innerHTML = `
      <div class="modal-city-title">
        <div class="modal-title-icon" style="background:${city.color}22;color:${city.color}">
          <svg width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><use href="#${iconId}"/></svg>
        </div>
        ${name} — ML Forecast
      </div>
      <div style="font-family:var(--font-mono);font-size:11px;color:var(--text3);margin-bottom:16px;display:flex;align-items:center;gap:6px;">
        <svg width="11" height="11" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><use href="#ic-cpu"/></svg>
        24-Hour AQI Prediction · XGBoost + LSTM Ensemble Model
      </div>

      <div style="background:var(--bg3);border:1px solid var(--border);border-radius:var(--radius);padding:14px;margin-bottom:16px;">
        <canvas id="predCanvas" height="80"></canvas>
      </div>

      <div class="section-title" style="margin-top:0">
        ${icon("ic-bar-chart", 11)}
        Hourly Breakdown
      </div>
      <div class="prediction-grid">
        ${data.predictions.slice(0,12).map(p => `
          <div class="pred-card" style="border-color:${p.color}44">
            <div class="pred-hour">${p.hour}</div>
            <div class="pred-aqi" style="color:${p.color}">${p.aqi}</div>
            <div class="pred-conf">${Math.round(p.confidence*100)}%</div>
          </div>`).join("")}
      </div>

      <div class="model-info-box">
        <svg width="12" height="12" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><use href="#ic-cpu"/></svg>
        <div>
          Model stack: XGBoost · Random Forest · LSTM (Keras) · Prophet ensemble<br/>
          Features: hour-of-day, day-of-week, temperature, humidity, wind speed, PM history<br/>
          Training data: CPCB India · OpenAQ · OpenWeatherMap APIs
        </div>
      </div>
    `;

    setTimeout(() => {
      const ctx = document.getElementById("predCanvas");
      if (predChart) predChart.destroy();
      predChart = new Chart(ctx, {
        type: "line",
        data: {
          labels: data.predictions.map(p => p.hour),
          datasets: [{
            label: "Predicted AQI",
            data: data.predictions.map(p => p.aqi),
            borderColor: "#00d4ff",
            backgroundColor: "rgba(0,212,255,.06)",
            fill: true, tension: 0.4, pointRadius: 0, borderWidth: 2,
          },{
            label: "Upper CI",
            data: data.predictions.map(p => Math.round(p.aqi * 1.1)),
            borderColor: "rgba(0,212,255,.2)", fill: false, tension: 0.4,
            pointRadius: 0, borderWidth: 1, borderDash: [4,4],
          },{
            label: "Lower CI",
            data: data.predictions.map(p => Math.round(p.aqi * 0.9)),
            borderColor: "rgba(0,212,255,.2)",
            backgroundColor: "rgba(0,212,255,.03)",
            fill: "-1", tension: 0.4, pointRadius: 0, borderWidth: 1, borderDash: [4,4],
          }]
        },
        options: {
          responsive: true, maintainAspectRatio: true,
          plugins: {
            legend: { labels: { color: "#8a9ab5", font: { family: "DM Mono", size: 9 } } },
            tooltip: { backgroundColor: "#0f1318", borderColor: "#1e2733", borderWidth: 1, titleColor: "#8a9ab5", bodyColor: "#e2eaf5" }
          },
          scales: {
            x: { ticks: { color: "#4a5a72", font: { family: "DM Mono", size: 8 }, maxTicksLimit: 12 }, grid: { color: "#1e2733" } },
            y: { ticks: { color: "#4a5a72", font: { family: "DM Mono", size: 9 } }, grid: { color: "#1e2733" } }
          }
        }
      });
    }, 50);

  } catch(e) {
    content.innerHTML = `<div style="color:var(--danger);display:flex;align-items:center;gap:8px;">
      <svg width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><use href="#ic-alert-triangle"/></svg>
      Error loading forecast.
    </div>`;
  }
}

/* ── HISTORY MODAL ──────────────────────────────────────────────── */
function openHistoryModal(name) {
  const city = window._currentCity;
  const modal = document.getElementById("modalOverlay");
  const content = document.getElementById("modalContent");
  modal.classList.add("open");

  const history = city.history;
  const maxAqi = Math.max(...history.map(h => h.aqi));
  const avgAqi = Math.round(history.reduce((a,h)=>a+h.aqi,0)/history.length);
  const minAqi = Math.min(...history.map(h=>h.aqi));

  content.innerHTML = `
    <div class="modal-city-title">
      <div class="modal-title-icon" style="background:rgba(0,212,255,.12);color:var(--accent)">
        <svg width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><use href="#ic-calendar"/></svg>
      </div>
      ${name} — 7-Day History
    </div>
    <div style="font-family:var(--font-mono);font-size:11px;color:var(--text3);margin-bottom:16px;display:flex;align-items:center;gap:6px;">
      <svg width="11" height="11" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><use href="#ic-calendar"/></svg>
      Historical AQI · Past 7 Days
    </div>

    <div style="background:var(--bg3);border:1px solid var(--border);border-radius:var(--radius);padding:16px 20px;margin-bottom:16px;">
      <div class="history-bars">
        ${history.map(h => `
          <div class="hist-bar-wrap">
            <div class="hist-bar" style="height:${Math.round((h.aqi/maxAqi)*52)+8}px;background:${h.color};box-shadow:0 0 8px ${h.color}44"></div>
          </div>`).join("")}
      </div>
      <div style="display:flex;gap:4px;margin-top:6px;">
        ${history.map(h => `<div style="flex:1;text-align:center;font-family:var(--font-mono);font-size:8px;color:var(--text3)">${h.date}</div>`).join("")}
      </div>
      <div style="display:flex;gap:4px;margin-top:4px;">
        ${history.map(h => `<div style="flex:1;text-align:center;font-family:var(--font-mono);font-size:9px;font-weight:700;color:${h.color}">${h.aqi}</div>`).join("")}
      </div>
    </div>

    <div style="display:grid;grid-template-columns:repeat(7,1fr);gap:6px;margin-bottom:16px;">
      ${history.map(h => `
        <div style="background:var(--bg3);border:1px solid ${h.color}44;border-radius:8px;padding:8px 4px;text-align:center;">
          <div style="font-family:var(--font-mono);font-size:8px;color:var(--text3)">${h.date}</div>
          <div style="font-family:var(--font-head);font-size:18px;font-weight:800;color:${h.color};margin:4px 0">${h.aqi}</div>
          <div style="font-size:8px;color:var(--text3);font-family:var(--font-mono)">${h.category}</div>
        </div>`).join("")}
    </div>

    <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;">
      <div style="background:var(--bg3);border:1px solid var(--border);border-radius:8px;padding:12px;text-align:center">
        <div style="font-family:var(--font-mono);font-size:10px;color:var(--text3);display:flex;align-items:center;justify-content:center;gap:4px;">
          ${icon("ic-activity", 10)} 7-Day Avg
        </div>
        <div style="font-family:var(--font-head);font-size:22px;font-weight:800;margin-top:4px">${avgAqi}</div>
      </div>
      <div style="background:var(--bg3);border:1px solid var(--border);border-radius:8px;padding:12px;text-align:center">
        <div style="font-family:var(--font-mono);font-size:10px;color:var(--text3);display:flex;align-items:center;justify-content:center;gap:4px;">
          ${icon("ic-alert-triangle", 10)} Peak AQI
        </div>
        <div style="font-family:var(--font-head);font-size:22px;font-weight:800;color:var(--danger);margin-top:4px">${maxAqi}</div>
      </div>
      <div style="background:var(--bg3);border:1px solid var(--border);border-radius:8px;padding:12px;text-align:center">
        <div style="font-family:var(--font-mono);font-size:10px;color:var(--text3);display:flex;align-items:center;justify-content:center;gap:4px;">
          ${icon("ic-check-circle", 10)} Lowest AQI
        </div>
        <div style="font-family:var(--font-head);font-size:22px;font-weight:800;color:var(--good);margin-top:4px">${minAqi}</div>
      </div>
    </div>
  `;
}

/* ── MODAL CLOSE ────────────────────────────────────────────────── */
function closeModal() {
  document.getElementById("modalOverlay").classList.remove("open");
}

/* ── REFRESH ALL ────────────────────────────────────────────────── */
async function refreshAll() {
  await Promise.all([loadCities(), loadStats()]);
  if (activeCity) loadCityDetail(activeCity);
}

/* ── INIT ───────────────────────────────────────────────────────── */
document.addEventListener("DOMContentLoaded", async () => {
  initMap();
  await Promise.all([loadCities(), loadStats()]);
  if (citiesData.length) loadCityDetail(citiesData[0].name);
  setInterval(refreshAll, 60000);
});
