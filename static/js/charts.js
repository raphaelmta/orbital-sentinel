// =====================================================================
//  Data Warehouse — Analytics (Chart.js)
//  Todos os gráficos consomem os endpoints /api/analytics/* que leem o DW
//  Snowflake carregado com dados públicos reais (INPE DETER + NASA EONET).
// =====================================================================

let chartTrends, chartCategories, chartSatellites, chartMunicipios, chartBiomes;

// Paleta consistente com o tema neon
const C = {
    red: '#ef4444', orange: '#f97316', yellow: '#f59e0b',
    cyan: '#06b6d4', emerald: '#10b981', purple: '#8b5cf6',
    blue: '#3b82f6', pink: '#ec4899', grid: 'rgba(255,255,255,0.05)',
    tick: '#94a3b8', text: '#f1f5f9'
};

// Cor por categoria DETER (semântica)
const CAT_COLOR = {
    'Desmatamento': C.red,
    'Degradação Florestal': C.orange,
    'Mineração': C.purple,
    'Incêndio Florestal': C.yellow
};

const nf = (v) => Number(v || 0).toLocaleString('pt-BR');
const nf1 = (v) => Number(v || 0).toLocaleString('pt-BR', { maximumFractionDigits: 1 });
const fmtDay = (iso) => {
    const p = (iso || '').split('-');
    return p.length === 3 ? `${p[2]}/${p[1]}` : iso;
};
const setText = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
const setHTML = (id, val) => { const el = document.getElementById(id); if (el) el.innerHTML = val; };

const baseScales = (yLabel) => ({
    y: {
        beginAtZero: true,
        grid: { color: C.grid },
        ticks: { color: C.tick, callback: (v) => nf(v) },
        title: { display: !!yLabel, text: yLabel, color: C.tick, font: { size: 10 } }
    },
    x: { grid: { color: C.grid }, ticks: { color: C.tick, maxRotation: 0, autoSkip: true } }
});

const legendCfg = { labels: { color: C.text, usePointStyle: true, boxWidth: 8, font: { size: 11 } } };

export function initCharts() {
    const elTrends = document.getElementById('chart-trends');
    if (!elTrends) return;

    // 1) Série temporal diária (dois eixos: área + alertas)
    chartTrends = new Chart(elTrends.getContext('2d'), {
        type: 'line',
        data: {
            labels: [],
            datasets: [
                {
                    label: 'Área desmatada (ha)', data: [], yAxisID: 'y',
                    borderColor: C.red, backgroundColor: 'rgba(239,68,68,0.12)',
                    borderWidth: 2, fill: true, tension: 0.35, pointRadius: 2
                },
                {
                    label: 'Alertas/dia', data: [], yAxisID: 'y1',
                    borderColor: C.cyan, backgroundColor: 'transparent',
                    borderWidth: 2, borderDash: [5, 4], tension: 0.35, pointRadius: 0
                }
            ]
        },
        options: {
            responsive: true, maintainAspectRatio: false,
            interaction: { mode: 'index', intersect: false },
            plugins: { legend: legendCfg, tooltip: { callbacks: {
                label: (c) => `${c.dataset.label}: ${nf1(c.parsed.y)}`
            } } },
            scales: {
                x: { grid: { color: C.grid }, ticks: { color: C.tick, maxRotation: 0, autoSkip: true, maxTicksLimit: 10 } },
                y: { position: 'left', beginAtZero: true, grid: { color: C.grid },
                     ticks: { color: C.red, callback: (v) => nf(v) },
                     title: { display: true, text: 'hectares', color: C.red, font: { size: 10 } } },
                y1: { position: 'right', beginAtZero: true, grid: { drawOnChartArea: false },
                      ticks: { color: C.cyan }, title: { display: true, text: 'nº alertas', color: C.cyan, font: { size: 10 } } }
            }
        }
    });

    // 2) Categorias DETER (doughnut)
    chartCategories = new Chart(document.getElementById('chart-categories').getContext('2d'), {
        type: 'doughnut',
        data: { labels: [], datasets: [{ data: [], backgroundColor: [], borderColor: '#0f172a', borderWidth: 2 }] },
        options: {
            responsive: true, maintainAspectRatio: false, cutout: '58%',
            plugins: {
                legend: { position: 'bottom', ...legendCfg },
                tooltip: { callbacks: {
                    label: (c) => {
                        const meta = c.dataset._area ? c.dataset._area[c.dataIndex] : 0;
                        const total = c.dataset.data.reduce((a, b) => a + b, 0);
                        const pct = total ? ((c.parsed / total) * 100).toFixed(1) : 0;
                        return ` ${c.label}: ${nf(c.parsed)} alertas (${pct}%) · ${nf1(meta)} ha`;
                    }
                } }
            }
        }
    });

    // 3) Satélites / operador (barras)
    chartSatellites = new Chart(document.getElementById('chart-satellites').getContext('2d'), {
        type: 'bar',
        data: { labels: [], datasets: [{ label: 'Detecções', data: [], backgroundColor: [], borderRadius: 6 }] },
        options: {
            responsive: true, maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: { callbacks: {
                    label: (c) => {
                        const op = c.dataset._op ? c.dataset._op[c.dataIndex] : '';
                        return ` ${nf(c.parsed.y)} detecções · operador: ${op}`;
                    }
                } }
            },
            scales: baseScales('detecções')
        }
    });

    // 4) Top municípios (barras horizontais)
    chartMunicipios = new Chart(document.getElementById('chart-municipios').getContext('2d'), {
        type: 'bar',
        data: { labels: [], datasets: [{ label: 'Área monitorada (ha)', data: [], backgroundColor: C.orange, borderRadius: 5 }] },
        options: {
            indexAxis: 'y', responsive: true, maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: { callbacks: {
                    label: (c) => {
                        const a = c.dataset._alertas ? c.dataset._alertas[c.dataIndex] : 0;
                        return ` ${nf1(c.parsed.x)} ha · ${nf(a)} alertas`;
                    }
                } }
            },
            scales: {
                x: { beginAtZero: true, grid: { color: C.grid }, ticks: { color: C.tick, callback: (v) => nf(v) },
                     title: { display: true, text: 'hectares', color: C.tick, font: { size: 10 } } },
                y: { grid: { display: false }, ticks: { color: C.tick, font: { size: 10 } } }
            }
        }
    });

    // 5) Pressão por bioma (barras agrupadas)
    chartBiomes = new Chart(document.getElementById('chart-biomes').getContext('2d'), {
        type: 'bar',
        data: {
            labels: [],
            datasets: [
                { label: 'Área desmatada (ha)', data: [], backgroundColor: 'rgba(249,115,22,0.8)', borderRadius: 5, yAxisID: 'y' },
                { label: 'Focos de incêndio', data: [], backgroundColor: 'rgba(245,158,11,0.85)', borderRadius: 5, yAxisID: 'y1' }
            ]
        },
        options: {
            responsive: true, maintainAspectRatio: false,
            plugins: { legend: legendCfg },
            scales: {
                x: { grid: { display: false }, ticks: { color: C.tick } },
                y: { position: 'left', beginAtZero: true, grid: { color: C.grid }, ticks: { color: C.orange, callback: (v) => nf(v) },
                     title: { display: true, text: 'hectares', color: C.orange, font: { size: 10 } } },
                y1: { position: 'right', beginAtZero: true, grid: { drawOnChartArea: false }, ticks: { color: C.yellow },
                      title: { display: true, text: 'focos', color: C.yellow, font: { size: 10 } } }
            }
        }
    });

    loadChartsData();
}

export async function loadChartsData() {
    try {
        const [sum, trends, cats, sats, munis, biomes] = await Promise.all([
            fetch('/api/analytics/summary').then(r => r.ok ? r.json() : null),
            fetch('/api/analytics/trends').then(r => r.ok ? r.json() : []),
            fetch('/api/analytics/categories').then(r => r.ok ? r.json() : []),
            fetch('/api/analytics/satellites').then(r => r.ok ? r.json() : []),
            fetch('/api/analytics/municipios?limit=10').then(r => r.ok ? r.json() : []),
            fetch('/api/analytics/biomes').then(r => r.ok ? r.json() : [])
        ]);

        if (sum) renderKpis(sum);
        renderTrends(trends);
        renderCategories(cats);
        renderSatellites(sats);
        renderMunicipios(munis);
        renderBiomes(biomes);
    } catch (e) {
        console.error('Falha ao carregar analytics do DW:', e);
    }
}

// ------------------------------------------------------------------ KPIs
function renderKpis(s) {
    setText('kpi-dw-total', nf(s.total_alerts));
    setText('kpi-dw-area', `${nf1(s.total_deforested_ha)} ha`);
    setText('kpi-dw-degraded', `${nf1(s.total_degraded_ha)} ha`);
    setText('kpi-dw-munis', nf(s.num_municipios));
    setText('kpi-dw-estados', nf(s.num_estados));
    setText('kpi-avg-area', `${nf1(s.avg_area_ha)} ha`);
    setText('kpi-fires', nf(s.total_fire_spots));
    setText('kpi-mining', nf(s.total_mining));
    setText('kpi-top-sat', s.top_satellite || '—');
    setText('kpi-dw-confidence', `${nf1(s.avg_confidence)}%`);
    if (s.periodo_inicio && s.periodo_inicio !== '—') {
        setText('kpi-periodo', `${fmtDay(s.periodo_inicio)} a ${fmtDay(s.periodo_fim)}`);
    }
}

// ------------------------------------------------------------------ Trends
function renderTrends(data) {
    if (!chartTrends) return;
    chartTrends.data.labels = data.map(d => fmtDay(d.periodo));
    chartTrends.data.datasets[0].data = data.map(d => d.area_ha);
    chartTrends.data.datasets[1].data = data.map(d => d.alertas);
    chartTrends.update();

    if (data.length) {
        const peak = data.reduce((a, b) => (b.area_ha > a.area_ha ? b : a), data[0]);
        const totalHa = data.reduce((a, b) => a + (b.area_ha || 0), 0);
        const totalAl = data.reduce((a, b) => a + (b.alertas || 0), 0);
        setHTML('insight-trends',
            `Pico de supressão em <b>${fmtDay(peak.periodo)}</b> (<b>${nf1(peak.area_ha)} ha</b> em um único dia). ` +
            `No período: <b>${nf1(totalHa)} ha</b> em <b>${nf(totalAl)}</b> alertas — média de <b>${nf1(totalHa / data.length)} ha/dia</b>.`);
    }
}

// ------------------------------------------------------------------ Categorias
function renderCategories(data) {
    if (!chartCategories) return;
    chartCategories.data.labels = data.map(d => d.categoria);
    chartCategories.data.datasets[0].data = data.map(d => d.total);
    chartCategories.data.datasets[0].backgroundColor = data.map(d => CAT_COLOR[d.categoria] || C.blue);
    chartCategories.data.datasets[0]._area = data.map(d => d.area_ha);
    chartCategories.update();

    if (data.length) {
        const total = data.reduce((a, b) => a + b.total, 0);
        const top = data[0];
        const pct = total ? ((top.total / total) * 100).toFixed(0) : 0;
        setHTML('insight-categories',
            `<b>${top.categoria}</b> domina com <b>${pct}%</b> dos alertas. ` +
            `A plataforma distingue ${data.length} classes oficiais do DETER, separando corte raso de degradação e mineração.`);
    }
}

// ------------------------------------------------------------------ Satélites
function renderSatellites(data) {
    if (!chartSatellites) return;
    const palette = [C.cyan, C.emerald, C.purple, C.blue, C.pink];
    chartSatellites.data.labels = data.map(d => d.satelite);
    chartSatellites.data.datasets[0].data = data.map(d => d.total);
    chartSatellites.data.datasets[0].backgroundColor = data.map((_, i) => palette[i % palette.length]);
    chartSatellites.data.datasets[0]._op = data.map(d => d.operador);
    chartSatellites.update();

    if (data.length) {
        const ops = [...new Set(data.map(d => d.operador))];
        const top = data[0];
        setHTML('insight-satellites',
            `<b>${top.satelite}</b> (${top.operador}) lidera as detecções. ` +
            `Dados originados por <b>${ops.length}</b> operadores espaciais: ${ops.join(', ')}.`);
    }
}

// ------------------------------------------------------------------ Municípios
function renderMunicipios(data) {
    if (!chartMunicipios) return;
    const sorted = [...data].sort((a, b) => a.area_ha - b.area_ha); // horizontal: maior no topo
    chartMunicipios.data.labels = sorted.map(d => `${d.municipio} (${d.uf})`);
    chartMunicipios.data.datasets[0].data = sorted.map(d => d.area_ha);
    chartMunicipios.data.datasets[0]._alertas = sorted.map(d => d.alertas);
    chartMunicipios.update();

    if (data.length) {
        const top = data[0];
        setHTML('insight-municipios',
            `<b>${top.municipio} (${top.uf})</b> é o maior hotspot, com <b>${nf1(top.area_ha)} ha</b> monitorados. ` +
            `O ranking direciona a fiscalização para onde a pressão é mais intensa.`);
    }
}

// ------------------------------------------------------------------ Biomas
function renderBiomes(data) {
    if (!chartBiomes) return;
    const sorted = [...data].sort((a, b) => b.area_desmatada_ha - a.area_desmatada_ha);
    chartBiomes.data.labels = sorted.map(d => d.bioma);
    chartBiomes.data.datasets[0].data = sorted.map(d => d.area_desmatada_ha);
    chartBiomes.data.datasets[1].data = sorted.map(d => d.focos_incendio);
    chartBiomes.update();

    if (sorted.length) {
        const top = sorted[0];
        setHTML('insight-biomes',
            `<b>${top.bioma}</b> concentra a maior área desmatada (<b>${nf1(top.area_desmatada_ha)} ha</b>). ` +
            `O cruzamento área × focos revela o tipo de pressão predominante em cada ecossistema.`);
    }
}
