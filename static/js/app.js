import { initMap, loadMapData, zoomToRegion } from './map.js';
import { initChat } from './chat.js';
import { initCharts, loadChartsData } from './charts.js';
import { initNasa } from './nasa.js';
import { initNews } from './news.js';

document.addEventListener('DOMContentLoaded', () => {
    // 1. Inicializa Módulos (resiliente: falha em um módulo não derruba a navegação)
    [initMap, initChat, initCharts, initNasa, initNews].forEach((fn) => {
        try { fn(); } catch (e) { console.error('Falha ao inicializar módulo:', e); }
    });

    // 2. Tab Navigation
    const navItems = document.querySelectorAll('.nav-item');
    const contentViews = document.querySelectorAll('.content-view');
    const viewTitle = document.getElementById('view-title');
    const viewSubtitle = document.getElementById('view-subtitle');

    const viewMeta = {
        'view-map': {
            title: '🌍 Monitor de Eventos Orbitais',
            subtitle: 'Alertas ecológicos integrados da NASA e INPE DETER em tempo real'
        },
        'view-dw': {
            title: '📊 Data Warehouse & Analytics',
            subtitle: 'Modelagem dimensional Snowflake e análise de tendências de desmatamento'
        },
        'view-chat': {
            title: '🤖 Central de Agentes (Chat)',
            subtitle: 'Orquestração Multi-Agente baseada em IA para análise espacial avançada'
        },
        'view-nasa': {
            title: '🚀 NASA Space Hub',
            subtitle: 'Capturas de sensoriamento ambiental diário e rastreamento de asteroides próximos (NeoWs)'
        },
        'view-news': {
            title: '📰 Central de Notícias Climáticas',
            subtitle: 'Análise inteligente e cruzamento de dados sobre eventos ecológicos no Brasil'
        }
    };

    navItems.forEach(item => {
        item.addEventListener('click', () => {
            const target = item.getAttribute('data-target');
            
            // Ativa nav item
            navItems.forEach(nav => nav.classList.remove('active'));
            item.classList.add('active');
            
            // Ativa view
            contentViews.forEach(view => {
                if (view.id === target) {
                    view.classList.add('active');
                } else {
                    view.classList.remove('active');
                }
            });

            // Atualiza Título
            if (viewMeta[target]) {
                viewTitle.innerHTML = viewMeta[target].title;
                viewSubtitle.innerHTML = viewMeta[target].subtitle;
            }

            // Recarrega dados específicos se mudar de aba
            if (target === 'view-map') {
                loadMapData();
            } else if (target === 'view-dw') {
                loadChartsData();
            }
        });
    });

    // 3. Load NASA APOD Widget
    loadApodWidget();

    // 4. Sidebar Collapsible Toggle
    const sidebar = document.getElementById('app-sidebar');
    const toggleBtn = document.getElementById('sidebar-toggle-btn');

    if (toggleBtn && sidebar) {
        toggleBtn.addEventListener('click', () => {
            sidebar.classList.toggle('collapsed');
        });
    }

    // 5. CCTV Camera Screens (Central de Segurança - Click to Zoom)
    const cctvScreens = document.querySelectorAll('.cctv-screen');
    cctvScreens.forEach(screen => {
        screen.addEventListener('click', () => {
            const lat = parseFloat(screen.getAttribute('data-lat'));
            const lon = parseFloat(screen.getAttribute('data-lon'));
            const zoom = parseInt(screen.getAttribute('data-zoom'));
            
            // Alterna para a aba do mapa se não estiver nela
            const mapTab = document.querySelector('.nav-item[data-target="view-map"]');
            if (mapTab) mapTab.click();
            
            // Foca o mapa
            zoomToRegion(lat, lon, zoom);
        });
    });

    // Glossário de Constelação
    const constellationBadge = document.getElementById('constellation-badge');
    const glossaryModal = document.getElementById('glossary-modal');
    const closeGlossaryBtn = document.getElementById('close-glossary-btn');
    const closeGlossaryBtnBottom = document.getElementById('close-glossary-btn-bottom');

    if (constellationBadge && glossaryModal) {
        constellationBadge.addEventListener('click', () => {
            glossaryModal.style.display = 'flex';
        });
        
        const closeGlossary = () => {
            glossaryModal.style.display = 'none';
        };
        
        if (closeGlossaryBtn) closeGlossaryBtn.addEventListener('click', closeGlossary);
        if (closeGlossaryBtnBottom) closeGlossaryBtnBottom.addEventListener('click', closeGlossary);
        
        glossaryModal.addEventListener('click', (e) => {
            if (e.target === glossaryModal) {
                closeGlossary();
            }
        });
    }
});


function loadApodWidget() {
    const title = document.getElementById('apod-title');
    if (!title) return;
    
    const telemetryStates = [
        "SENTINELA-1B: NOMINAL",
        "ALTITUDE: 693.2 KM",
        "MODO: VARREDURA SAR",
        "COORD: BR-AMAZÔNIA",
        "SINAL ORBITAL: 100%",
        "TEMPO DE OPERAÇÃO: 5Y",
        "CONSTELAÇÃO: ATIVA"
    ];
    
    let currentIndex = 0;
    title.textContent = telemetryStates[0];
    
    setInterval(() => {
        currentIndex = (currentIndex + 1) % telemetryStates.length;
        title.style.opacity = '0';
        setTimeout(() => {
            title.textContent = telemetryStates[currentIndex];
            title.style.opacity = '1';
        }, 300);
    }, 4000);
}
