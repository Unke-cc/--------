const roleModules = new Set(window.currentRoleModules || []);

// 后端只渲染当前角色允许的模块，这里按实际存在的 DOM 初始化图表。
const chartElements = {
  worldMap: document.getElementById("worldMapChart"),
  trend: document.getElementById("trendChart"),
  continentPie: document.getElementById("continentPieChart"),
  caseRank: document.getElementById("caseRankChart"),
  vaccination: document.getElementById("vaccinationChart"),
  medicalPolicy: document.getElementById("medicalPolicyChart"),
};

const charts = {};
Object.entries(chartElements).forEach(([key, element]) => {
  if (element) charts[key] = echarts.init(element);
});

const state = {
  continents: [],
  locations: [],
  dateList: [],
  isTimelineReady: false,
};

const chartColors = ["#168a8f", "#4c83b6", "#76b7a8", "#c4872b", "#c45664", "#7a8fa3"];
const axisLabelColor = "#667b86";
const axisLineColor = "rgba(45, 85, 104, 0.22)";
const splitLineColor = "rgba(45, 85, 104, 0.1)";
const legendTextColor = "#1d3340";
let timelineRefreshTimer = null;
let timelinePlayTimer = null;
let isTimelinePlaying = false;
let worldMapReady = false;
let worldMapPromise = null;
let latestWorldMapPayload = null;

function hasModule(moduleName) {
  return roleModules.has(moduleName);
}

function applyRoleModules() {
  // 双重保护：即使模板里存在模块节点，也按当前角色模块列表隐藏无权限区域。
  document.querySelectorAll("[data-module]").forEach((element) => {
    const moduleName = element.dataset.module;
    element.hidden = !hasModule(moduleName);
  });
}

function formatNumber(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return "-";
  }
  return Number(value).toLocaleString("zh-CN");
}

function formatPercent(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return "-";
  }
  return `${Number(value).toFixed(2)}%`;
}

async function requestJson(url) {
  const response = await fetch(url);
  const payload = await response.json();
  if (!payload.success) {
    throw new Error(payload.message || "接口请求失败");
  }
  return payload.data;
}

function currentParams() {
  const params = new URLSearchParams();
  const continentId = document.getElementById("continentSelect").value;
  const locationId = document.getElementById("locationSelect").value;
  const startDate = document.getElementById("startDate").value;
  const endDate = document.getElementById("endDate").value;

  if (continentId) params.set("continent_id", continentId);
  if (locationId) params.set("location_id", locationId);
  if (startDate) params.set("start_date", startDate);
  if (endDate) params.set("end_date", endDate);
  return params;
}

function endpoint(path, params) {
  const query = params.toString();
  return query ? `${path}?${query}` : path;
}

function setText(id, value) {
  const element = document.getElementById(id);
  if (element) element.textContent = value;
}

function setKpis(data) {
  setText("totalCases", formatNumber(data.totalCases));
  setText("totalDeaths", formatNumber(data.totalDeaths));
  setText("peopleVaccinated", formatNumber(data.peopleVaccinated));
  setText("fatalityRate", formatPercent(data.fatalityRate));
  setText("vaccinatedRate", formatPercent(data.vaccinatedRate));
  setText("globeTotalCases", formatNumber(data.totalCases));
  const riskText = data.fatalityRate >= 2 ? "高位监测" : data.fatalityRate >= 1 ? "持续观察" : "常态监测";
  setText("riskLevelText", riskText);
}

function buildDateList(startDate, endDate) {
  const dates = [];
  const current = new Date(`${startDate}T00:00:00`);
  const end = new Date(`${endDate}T00:00:00`);
  while (current <= end) {
    dates.push(current.toISOString().slice(0, 10));
    current.setDate(current.getDate() + 7);
  }
  if (dates[dates.length - 1] !== endDate) {
    dates.push(endDate);
  }
  return dates;
}

function setupTimeline(dateRange) {
  if (!dateRange || !dateRange.start_date || !dateRange.end_date) return;

  state.dateList = buildDateList(dateRange.start_date, dateRange.end_date);
  const slider = document.getElementById("dateRangeSlider");
  slider.min = 0;
  slider.max = Math.max(state.dateList.length - 1, 0);
  slider.defaultValue = slider.max;
  slider.valueAsNumber = Number(slider.max);
  state.isTimelineReady = true;

  document.getElementById("endDate").value = dateRange.end_date;
  setText("latestDateText", dateRange.end_date);
  setText("timelineDateText", dateRange.end_date);

  slider.addEventListener("pointerdown", () => {
    if (isTimelinePlaying) stopTimelinePlayback();
  });

  slider.addEventListener("input", () => {
    // 拖动时间轴时实时刷新地图和图表，不等待松手。
    const selectedDate = state.dateList[Number(slider.value)] || dateRange.end_date;
    document.getElementById("endDate").value = selectedDate;
    setText("timelineDateText", selectedDate);
    window.clearTimeout(timelineRefreshTimer);
    timelineRefreshTimer = window.setTimeout(loadDashboard, 80);
  });
}

function stopTimelinePlayback() {
  isTimelinePlaying = false;
  window.clearInterval(timelinePlayTimer);
  timelinePlayTimer = null;
  setText("timelinePlayBtn", "播放");
}

function startTimelinePlayback() {
  if (!state.isTimelineReady || isTimelinePlaying) return;
  isTimelinePlaying = true;
  setText("timelinePlayBtn", "暂停");

  timelinePlayTimer = window.setInterval(() => {
    const slider = document.getElementById("dateRangeSlider");
    const max = Number(slider.max);
    const nextValue = Number(slider.value) >= max ? 0 : Number(slider.value) + 1;
    slider.value = nextValue;
    slider.dispatchEvent(new Event("input", { bubbles: true }));

    if (nextValue >= max) {
      stopTimelinePlayback();
    }
  }, 420);
}

function toggleTimelinePlayback() {
  if (isTimelinePlaying) {
    stopTimelinePlayback();
  } else {
    startTimelinePlayback();
  }
}

function updateImportStatus(rows) {
  const latest = rows && rows[0];
  setText("importedRowsText", latest ? formatNumber(latest.imported_rows) : "-");
}

function syncTimelineFromEndDate() {
  if (!state.isTimelineReady) return;
  const endDate = document.getElementById("endDate").value;
  const slider = document.getElementById("dateRangeSlider");
  const exactIndex = state.dateList.indexOf(endDate);
  const selectedIndex =
    exactIndex >= 0
      ? exactIndex
      : state.dateList.findIndex((item) => item >= endDate);
  const safeIndex = selectedIndex >= 0 ? selectedIndex : state.dateList.length - 1;
  slider.value = safeIndex;
  setText("timelineDateText", state.dateList[safeIndex] || endDate);
}

async function ensureWorldMap() {
  // 世界地图 GeoJSON 只加载一次，后续日期切换直接更新数据。
  if (worldMapReady) return;
  if (!worldMapPromise) {
    worldMapPromise = fetch("/static/world.geo.json")
      .then((response) => {
        if (!response.ok) throw new Error("世界地图数据加载失败");
        return response.json();
      })
      .then((geoJson) => {
        echarts.registerMap("world", geoJson);
        worldMapReady = true;
      });
  }
  await worldMapPromise;
}

function renderMapRank(caseRank) {
  const rankRows = caseRank || [];
  const rankList = document.getElementById("globeRankList");
  if (!rankList) return;
  rankList.innerHTML = rankRows
    .slice(0, 8)
    .map(
      (item, index) => `
        <li>
          <b>${index + 1}</b>
          <div>${item.location_name}<span>${formatNumber(item.total_cases)} 例</span></div>
        </li>
      `
    )
    .join("");
}

async function renderWorldMap(overview, caseRank, mapRows) {
  if (!charts.worldMap || !hasModule("overview")) return;
  renderMapRank(caseRank);
  await ensureWorldMap();
  latestWorldMapPayload = { overview, caseRank, mapRows };

  // visualMap 的最大值来自当前筛选结果，保证不同日期和洲筛选下颜色有区分度。
  const values = (mapRows || []).map((item) => Number(item.value || 0));
  const maxValue = Math.max(...values, 1);

  charts.worldMap.setOption({
    tooltip: {
      trigger: "item",
      formatter(params) {
        const data = params.data || {};
        const cases = data.value ? formatNumber(data.value) : "无数据";
        const deaths = data.total_deaths ? formatNumber(data.total_deaths) : "-";
        return `${params.name}<br>累计确诊：${cases}<br>累计死亡：${deaths}`;
      },
    },
    visualMap: {
      min: 0,
      max: maxValue,
      left: 16,
      bottom: 22,
      itemWidth: 12,
      itemHeight: 92,
      text: ["高", "低"],
      calculable: true,
      textStyle: { color: legendTextColor },
      inRange: {
        color: ["#eef7fa", "#bcdedc", "#5aa9a6", "#c45664"],
      },
    },
    series: [
      {
        name: "累计确诊",
        type: "map",
        map: "world",
        roam: true,
        zoom: 1,
        layoutCenter: ["50%", "50%"],
        layoutSize: "94%",
        emphasis: {
          label: { color: "#1d3340" },
          itemStyle: { areaColor: "#d8eef4" },
        },
        label: { show: false },
        itemStyle: {
          areaColor: "#f7fbfd",
          borderColor: "rgba(45, 85, 104, 0.26)",
          borderWidth: 0.7,
        },
        data: mapRows || [],
      },
    ],
  });
}

function renderTrend(rows) {
  if (!charts.trend || !hasModule("trend")) return;
  charts.trend.setOption({
    color: ["#168a8f", "#c45664"],
    tooltip: { trigger: "axis" },
    legend: { textStyle: { color: legendTextColor }, top: 0 },
    grid: { left: 55, right: 22, top: 44, bottom: 38 },
    xAxis: {
      type: "category",
      data: rows.map((row) => row.date),
      axisLabel: { color: axisLabelColor },
      axisLine: { lineStyle: { color: axisLineColor } },
    },
    yAxis: {
      type: "value",
      axisLabel: { color: axisLabelColor },
      splitLine: { lineStyle: { color: splitLineColor } },
    },
    series: [
      {
        name: "新增确诊",
        type: "line",
        smooth: true,
        symbol: "none",
        data: rows.map((row) => Number(row.new_cases || 0)),
      },
      {
        name: "新增死亡",
        type: "line",
        smooth: true,
        symbol: "none",
        data: rows.map((row) => Number(row.new_deaths || 0)),
      },
    ],
  });
}

function renderCaseRank(rows) {
  if (!charts.caseRank || !hasModule("case_ranking")) return;
  const ordered = [...rows].reverse();
  charts.caseRank.setOption({
    color: ["#4c83b6"],
    tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
    grid: { left: 105, right: 24, top: 20, bottom: 28 },
    xAxis: {
      type: "value",
      axisLabel: { color: axisLabelColor },
      splitLine: { lineStyle: { color: splitLineColor } },
    },
    yAxis: {
      type: "category",
      data: ordered.map((row) => row.location_name),
      axisLabel: { color: legendTextColor },
      axisLine: { lineStyle: { color: axisLineColor } },
    },
    series: [
      {
        name: "累计确诊",
        type: "bar",
        data: ordered.map((row) => Number(row.total_cases || 0)),
        barWidth: 14,
      },
    ],
  });
}

function renderContinentPie(rows) {
  if (!charts.continentPie || !hasModule("continent_distribution")) return;
  charts.continentPie.setOption({
    color: chartColors,
    tooltip: { trigger: "item" },
    legend: {
      bottom: 0,
      textStyle: { color: legendTextColor },
    },
    series: [
      {
        name: "累计确诊",
        type: "pie",
        radius: ["42%", "70%"],
        center: ["50%", "44%"],
        data: rows.map((row) => ({ name: row.name, value: Number(row.value || 0) })),
        label: { color: legendTextColor },
      },
    ],
  });
}

function renderVaccination(rows) {
  if (!charts.vaccination || !hasModule("vaccination")) return;
  const ordered = [...rows].reverse();
  charts.vaccination.setOption({
    color: ["#168a8f"],
    tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
    grid: { left: 105, right: 24, top: 20, bottom: 28 },
    xAxis: {
      type: "value",
      axisLabel: { color: axisLabelColor, formatter: "{value}%" },
      splitLine: { lineStyle: { color: splitLineColor } },
    },
    yAxis: {
      type: "category",
      data: ordered.map((row) => row.location_name),
      axisLabel: { color: legendTextColor },
      axisLine: { lineStyle: { color: axisLineColor } },
    },
    series: [
      {
        name: "至少一针接种率",
        type: "bar",
        data: ordered.map((row) => Number(row.people_vaccinated_per_hundred || 0)),
        barWidth: 14,
      },
    ],
  });
}

function renderMedicalPolicy(rows) {
  if (!charts.medicalPolicy || !hasModule("medical_policy")) return;
  charts.medicalPolicy.setOption({
    color: ["#4c83b6", "#c4872b", "#168a8f"],
    tooltip: { trigger: "axis" },
    legend: { textStyle: { color: legendTextColor }, top: 0 },
    grid: { left: 55, right: 48, top: 44, bottom: 38 },
    xAxis: {
      type: "category",
      data: rows.map((row) => row.date),
      axisLabel: { color: axisLabelColor },
      axisLine: { lineStyle: { color: axisLineColor } },
    },
    yAxis: [
      {
        type: "value",
        axisLabel: { color: axisLabelColor },
        splitLine: { lineStyle: { color: splitLineColor } },
      },
      {
        type: "value",
        axisLabel: { color: axisLabelColor },
        splitLine: { show: false },
      },
    ],
    series: [
      {
        name: "住院人数",
        type: "line",
        smooth: true,
        symbol: "none",
        data: rows.map((row) => Number(row.hosp_patients || 0)),
      },
      {
        name: "阳性率",
        type: "line",
        smooth: true,
        symbol: "none",
        yAxisIndex: 1,
        data: rows.map((row) => Number(row.positive_rate || 0)),
      },
      {
        name: "严格指数",
        type: "line",
        smooth: true,
        symbol: "none",
        yAxisIndex: 1,
        data: rows.map((row) => Number(row.stringency_index || 0)),
      },
    ],
  });
}

function renderRiskTable(rows) {
  if (!hasModule("risk_profile")) return;
  const body = document.getElementById("riskTableBody");
  if (!body) return;
  body.innerHTML = rows
    .map(
      (row) => `
        <tr>
          <td>${row.location_name || "-"}</td>
          <td>${row.continent || "-"}</td>
          <td>${formatPercent(row.aged_65_older)}</td>
          <td>${formatPercent(row.diabetes_prevalence)}</td>
          <td>${formatNumber(row.total_deaths_per_million)}</td>
        </tr>
      `
    )
    .join("");
}

function renderImportLogs(rows) {
  updateImportStatus(rows);
  if (!hasModule("import_logs")) return;
  const body = document.getElementById("importLogBody");
  if (!body) return;
  body.innerHTML = rows
    .map(
      (row) => `
        <tr>
          <td>${row.id}</td>
          <td>${row.file_name || "-"}</td>
          <td>${formatNumber(row.imported_rows)}</td>
          <td>${row.status || "-"}</td>
          <td>${row.started_at || "-"}</td>
          <td>${row.finished_at || "-"}</td>
        </tr>
      `
    )
    .join("");
}

function populateFilters(data) {
  state.continents = data.continents || [];
  state.locations = data.locations || [];

  const continentSelect = document.getElementById("continentSelect");
  const locationSelect = document.getElementById("locationSelect");

  continentSelect.innerHTML = '<option value="">全球</option>';
  state.continents.forEach((item) => {
    continentSelect.insertAdjacentHTML("beforeend", `<option value="${item.id}">${item.name}</option>`);
  });

  locationSelect.innerHTML = '<option value="">默认国家</option>';
  state.locations.forEach((item) => {
    locationSelect.insertAdjacentHTML("beforeend", `<option value="${item.id}">${item.location_name}</option>`);
  });

  if (data.dateRange) {
    document.getElementById("startDate").value = "2020-01-01";
    document.getElementById("endDate").value = data.dateRange.end_date || "";
    setupTimeline(data.dateRange);
  }
}

async function loadDashboard() {
  const params = currentParams();
  const overviewParams = new URLSearchParams(params);
  overviewParams.delete("start_date");
  overviewParams.delete("location_id");

  const commonRequests = [
    requestJson(endpoint("/api/overview", overviewParams)),
    requestJson("/api/import-logs"),
  ];

  // 只请求当前角色页面会显示的数据接口，避免无关图表留下空位或浪费查询。
  const roleRequests = {
    trends: hasModule("trend") ? requestJson(endpoint("/api/trends/global", params)) : Promise.resolve([]),
    caseRank: hasModule("case_ranking") || hasModule("overview") ? requestJson(endpoint("/api/rankings/cases", overviewParams)) : Promise.resolve([]),
    mapRows: hasModule("overview") ? requestJson(endpoint("/api/map/cases", overviewParams)) : Promise.resolve([]),
    continentDistribution: hasModule("continent_distribution") ? requestJson(endpoint("/api/distribution/continents", overviewParams)) : Promise.resolve([]),
    vaccinationRank: hasModule("vaccination") ? requestJson(endpoint("/api/vaccinations/ranking", overviewParams)) : Promise.resolve([]),
    medicalPolicy: hasModule("medical_policy") ? requestJson(endpoint("/api/medical/policy", params)) : Promise.resolve([]),
    riskRows: hasModule("risk_profile") ? requestJson("/api/profile/risk") : Promise.resolve([]),
  };

  const [
    overview,
    importLogs,
    trends,
    caseRank,
    mapRows,
    continentDistribution,
    vaccinationRank,
    medicalPolicy,
    riskRows,
  ] = await Promise.all([
    ...commonRequests,
    roleRequests.trends,
    roleRequests.caseRank,
    roleRequests.mapRows,
    roleRequests.continentDistribution,
    roleRequests.vaccinationRank,
    roleRequests.medicalPolicy,
    roleRequests.riskRows,
  ]);

  setKpis(overview);
  await renderWorldMap(overview, caseRank, mapRows);
  renderTrend(trends);
  renderCaseRank(caseRank);
  renderContinentPie(continentDistribution);
  renderVaccination(vaccinationRank);
  renderMedicalPolicy(medicalPolicy);
  renderRiskTable(riskRows);
  renderImportLogs(importLogs);
}

async function init() {
  try {
    applyRoleModules();
    const filterData = await requestJson("/api/filters");
    populateFilters(filterData);
    await loadDashboard();
  } catch (error) {
    console.error(error);
    alert(`加载失败：${error.message}`);
  }
}

document.getElementById("refreshBtn").addEventListener("click", loadDashboard);
document.getElementById("timelinePlayBtn").addEventListener("click", toggleTimelinePlayback);
document.getElementById("endDate").addEventListener("change", () => {
  stopTimelinePlayback();
  syncTimelineFromEndDate();
  loadDashboard();
});
document.getElementById("continentSelect").addEventListener("change", () => {
  const continentId = document.getElementById("continentSelect").value;
  const locationSelect = document.getElementById("locationSelect");
  const continent = state.continents.find((item) => String(item.id) === continentId);
  const filteredLocations = continentId
    ? state.locations.filter((item) => String(item.continent) === String(continent?.name))
    : state.locations;

  locationSelect.innerHTML = '<option value="">默认国家</option>';
  filteredLocations.forEach((item) => {
    locationSelect.insertAdjacentHTML("beforeend", `<option value="${item.id}">${item.location_name}</option>`);
  });
});

window.addEventListener("resize", () => {
  Object.values(charts).forEach((chart) => chart.resize());
  if (latestWorldMapPayload) {
    renderWorldMap(
      latestWorldMapPayload.overview,
      latestWorldMapPayload.caseRank,
      latestWorldMapPayload.mapRows
    );
  }
});

init();
