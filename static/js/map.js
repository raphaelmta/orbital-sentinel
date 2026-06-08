import { selectAlertForVision } from './vision.js';

let map;
let markerLayer;
let satelliteOrbits = [];
let satelliteMarkers = [];

export function initMap() {
    // Camada 1: Satélite Realista da Esri (Colorido)
    const esriSatelite = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {
        maxZoom: 19,
        attribution: 'Tiles &copy; Esri &mdash; Source: Esri, i-cubed, USDA, USGS, AEX, GeoEye, Getmapping, Aerogrid, IGN, IGP, UPR-EGP, and the GIS User Community'
    });

    // Camada 2: OpenStreetMap colorido clássico
    const osmColorido = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{y}/{x}.png', {
        maxZoom: 19,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    });

    // Camada 3 (Sobreposição): Rótulos e divisas da Esri (Híbrido)
    const esriLabels = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}', {
        maxZoom: 19,
        attribution: 'Labels &copy; Esri'
    });

    // Inicializa o mapa Leaflet com o Satélite + Rótulos como padrão (com limites de zoom para estabilidade)
    map = L.map('map', {
        zoomControl: true,
        attributionControl: false,
        maxZoom: 18,
        minZoom: 3,
        layers: [esriSatelite, esriLabels]
    }).setView([-15.7801, -47.9292], 4); // Centro no Brasil

    // Definição dos mapas base e sobreposições para o seletor de camadas
    const baseMaps = {
        "Satélite Realista (Esri)": esriSatelite,
        "Mapa de Ruas (OpenStreetMap)": osmColorido
    };

    const overlayMaps = {
        "Rótulos e Divisas (Híbrido)": esriLabels
    };

    // Adiciona o controle de camadas no mapa
    L.control.layers(baseMaps, overlayMaps, { position: 'topright' }).addTo(map);

    markerLayer = L.layerGroup().addTo(map);

    // Inicializa botões do painel de navegação rápida
    const navButtons = document.querySelectorAll('.map-nav-btn');
    navButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            const lat = parseFloat(btn.getAttribute('data-lat'));
            const lon = parseFloat(btn.getAttribute('data-lon'));
            const zoom = parseInt(btn.getAttribute('data-zoom'));
            map.setView([lat, lon], zoom);
        });
    });
    
    // Atualiza HUD militar em tempo real ao mover/zoom o mapa
    map.on('move', () => {
        const center = map.getCenter();
        const latEl = document.getElementById('hud-lat');
        const lonEl = document.getElementById('hud-lon');
        if (latEl) latEl.textContent = center.lat.toFixed(4);
        if (lonEl) lonEl.textContent = center.lng.toFixed(4);
    });

    map.on('zoomend', () => {
        const zoomEl = document.getElementById('hud-zoom');
        if (zoomEl) zoomEl.textContent = map.getZoom();
    });

    // Carrega os dados iniciais
    loadMapData();
    loadSatelliteOrbits();
}

export async function loadSatelliteOrbits() {
    try {
        const res = await fetch('/api/nasa/tle');
        if (!res.ok) throw new Error("Falha ao buscar órbitas");
        const orbitsData = await res.json();
        
        satelliteOrbits = orbitsData;
        
        // Desenha as linhas orbitais
        orbitsData.forEach(sat => {
            const polyline = L.polyline(sat.path, {
                color: sat.color,
                weight: 1.5,
                opacity: 0.6,
                dashArray: '5, 5'
            }).addTo(map);
            
            // Ícone personalizado para o satélite
            const satIcon = L.divIcon({
                className: 'satellite-icon-container',
                html: `<div class="satellite-marker-dot" style="background-color: ${sat.color}; box-shadow: 0 0 10px ${sat.color};"></div><i class="fa-solid fa-satellite" style="color: ${sat.color};"></i>`,
                iconSize: [25, 25],
                iconAnchor: [12, 12]
            });
            
            // Inicia o satélite no ponto 0
            const marker = L.marker(sat.path[0], { icon: satIcon }).addTo(map);
            
            marker.currentPointIndex = 0;
            marker.path = sat.path;
            marker.satData = sat;
            
            const tleText = sat.tle.join('\n');
            marker.bindPopup(`
                <div class="sat-popup" style="font-family: monospace; font-size: 0.75rem; color: #cbd5e1; min-width: 250px;">
                    <h4 style="color: ${sat.color}; font-size: 0.9rem; margin-bottom: 0.5rem;"><i class="fa-solid fa-satellite"></i> ${sat.name}</h4>
                    <div style="margin-bottom: 0.5rem; line-height: 1.4;">
                        <b>Altitude:</b> ${sat.altitude_km} km<br>
                        <b>Velocidade:</b> ${sat.velocity_kms} km/s<br>
                        <b>Inclinação:</b> ${sat.inclination_deg}°
                    </div>
                    <b>TLE Bruto:</b>
                    <pre style="background: rgba(0,0,0,0.5); padding: 0.35rem; border-radius: 4px; font-size: 0.6rem; overflow-x: auto; white-space: pre; border: 1px solid rgba(255,255,255,0.05); margin-top: 0.25rem;">${tleText}</pre>
                </div>
            `);
            
            satelliteMarkers.push(marker);
        });
        
        // Inicia ciclo de animação
        animateSatellites();
        
    } catch (e) {
        console.error("Falha ao carregar órbitas dos satélites:", e);
    }
}

function animateSatellites() {
    setInterval(() => {
        satelliteMarkers.forEach(marker => {
            // Avança o marcador para o próximo ponto
            marker.currentPointIndex = (marker.currentPointIndex + 1) % marker.path.length;
            const newPos = marker.path[marker.currentPointIndex];
            marker.setLatLng(newPos);
        });
    }, 1500);
}

export function zoomToRegion(lat, lon, zoom) {
    if (map) {
        map.setView([lat, lon], zoom);
    }
}

export async function loadMapData() {
    try {
        const res = await fetch('/api/alerts');
        if (!res.ok) throw new Error("Falha ao buscar alertas.");
        const data = await res.json();
        
        // Limpa marcadores existentes
        markerLayer.clearLayers();
        
        // Atualiza KPIs
        document.getElementById('kpi-fires').textContent = data.nasa_fires.length;
        document.getElementById('kpi-deforestation').textContent = data.inpe_alerts.length;
        
        // Plota Incêndios NASA EONET (Marcadores vermelhos)
        data.nasa_fires.forEach(fire => {
            const marker = L.circleMarker([fire.latitude, fire.longitude], {
                radius: 8,
                fillColor: '#ef4444',
                color: '#ef4444',
                weight: 1,
                opacity: 0.9,
                fillOpacity: 0.85
            });
            
            marker.bindTooltip(`<b>${fire.title}</b><br>Fonte: NASA EONET`, { permanent: false, sticky: true });
            
            marker.on('click', () => {
                openAlertDetails(fire, 'Incêndio Florestal');
            });
            
            markerLayer.addLayer(marker);
        });

        // Plota Alertas INPE DETER (Círculos laranjas proporcionais à área, em pixels para estabilidade no zoom)
        data.inpe_alerts.forEach(alert => {
            const radius = Math.min(Math.max(alert.area_ha / 5, 6), 25);
            const marker = L.circleMarker([alert.latitude, alert.longitude], {
                radius: radius, // Agora em pixels! Muito mais estável no zoom.
                fillColor: '#f97316',
                color: '#ea580c',
                weight: 1.5,
                opacity: 0.9,
                fillOpacity: 0.6
            });

            marker.bindTooltip(`<b>Alerta: ${alert.area_ha} ha</b><br>Estado: ${alert.estado}<br>Fonte: INPE DETER`, { permanent: false, sticky: true });

            marker.on('click', () => {
                openAlertDetails(alert, 'Desmatamento (INPE)');
            });

            markerLayer.addLayer(marker);
        });

        // Monta o Feed na lateral
        renderAlertsFeed(data.nasa_fires, data.inpe_alerts);
    } catch (e) {
        console.error('Falha ao renderizar dados do mapa:', e);
    }
}

function openAlertDetails(alert, type) {
    const panel = document.getElementById('detail-panel');
    const title = document.getElementById('panel-alert-title');
    const desc = document.getElementById('panel-alert-desc');
    const methodology = document.getElementById('panel-alert-methodology');
    
    // Atualiza dados no painel
    title.textContent = `${type} - ${alert.id || 'Sem ID'}`;
    
    const lat = alert.latitude.toFixed(4);
    const lon = alert.longitude.toFixed(4);
    const info = alert.area_ha ? `Área: ${alert.area_ha} hectares<br>Local: ${alert.estado || 'Geral'}<br>Coordenadas: Lat: ${lat}, Lon: ${lon}` : `Fonte: NASA EONET<br>Coordenadas: Lat: ${lat}, Lon: ${lon}`;
    
    desc.innerHTML = info;

    // Define metodologia e origem de forma rica
    if (methodology) {
        if (alert.area_ha) {
            methodology.innerHTML = "Este alerta foi gerado pelo sistema de alta precisão <b>INPE DETER</b> utilizando imagens diárias dos satélites ópticos <i>Amazonia-1</i> e <i>CBERS-4A</i>. Ele sinaliza clareiras de desmatamento por corte raso ou degradação progressiva, detectadas através da variação abrupta de reflectância espectral (NDVI) da vegetação.";
        } else {
            methodology.innerHTML = "Este alerta foi capturado pela rede <b>NASA EONET</b> integrando os sensores termais de reflectância <i>MODIS</i> (satélites Terra/Aqua) e <i>VIIRS</i> (Suomi NPP). Ele sinaliza anomalias térmicas extremas compatíveis com focos ativos de incêndio florestal de rápida propagação.";
        }
    }

    // Configura o painel no modulo de visao
    selectAlertForVision(alert, type);

    // Abre painel lateral
    panel.classList.add('open');
}

function renderAlertsFeed(fires, alerts) {
    const list = document.getElementById('alerts-feed-list');
    list.innerHTML = '';

    // Junta e ordena feeds por data recente
    const feedItems = [];
    fires.forEach(f => {
        feedItems.push({
            id: f.id,
            timestamp: f.date,
            title: 'Queimada Ativa Detectada',
            detail: `NASA EONET - Lat: ${f.latitude.toFixed(3)}, Lon: ${f.longitude.toFixed(3)}`,
            raw: f,
            type: 'Incêndio Florestal',
            badgeClass: 'badge-crit',
            badgeText: 'Fogo'
        });
    });

    alerts.forEach(a => {
        feedItems.push({
            id: a.id,
            timestamp: a.timestamp,
            title: `Desmate de ${a.area_ha} ha`,
            detail: `INPE DETER - ${a.estado} (${a.estado_sigla})`,
            raw: a,
            type: 'Desmatamento (INPE)',
            badgeClass: a.alert_level === 'CRITICAL' ? 'badge-crit' : (a.alert_level === 'HIGH' ? 'badge-high' : 'badge-med'),
            badgeText: a.alert_level
        });
    });

    // Ordenação descrescente por tempo
    feedItems.sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp));

    feedItems.slice(0, 15).forEach(item => {
        const div = document.createElement('div');
        div.className = 'feed-item';
        div.innerHTML = `
            <div class="feed-item-header">
                <span class="feed-label">${item.title}</span>
                <span class="feed-time">${item.timestamp.slice(11, 16)}</span>
            </div>
            <div class="feed-detail">${item.detail}</div>
            <div class="feed-footer">
                <span class="feed-meta">${item.raw.satellite || 'Constelação'}</span>
                <span class="feed-badge ${item.badgeClass}">${item.badgeText}</span>
            </div>
        `;

        div.addEventListener('click', () => {
            // Foca o mapa no ponto clicado
            map.setView([item.raw.latitude, item.raw.longitude], 7);
            openAlertDetails(item.raw, item.type);
        });

        list.appendChild(div);
    });
}
