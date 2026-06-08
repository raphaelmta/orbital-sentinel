// Módulo NASA Space Explorer — Orbital Sentinel (Fase 4)

// Destinos estáticos de fallback (usados se a API APOD falhar)
const fallbackDestinations = [
    {
        name: "SATURNO (Anéis e Luas)",
        image: "https://images-assets.nasa.gov/image/PIA06193/PIA06193~orig.jpg",
        distance: "1.4B KM",
        speed: "15.2 km/s",
        sensor: "Cassini Orbiter",
        eta: "1.2 Horas (Dobra)",
        details: "O maior retrato de Saturno já capturado pela sonda Cassini — anéis compostos por bilhões de partículas de gelo de água, poeira e rochas orbitando o gigante gasoso."
    },
    {
        name: "MARTE (Cratera Jezero)",
        image: "https://images-assets.nasa.gov/image/PIA24487/PIA24487~orig.jpg",
        distance: "225M KM",
        speed: "0 km/h (Pouso)",
        sensor: "Perseverance Rover",
        eta: "Instântaneo",
        details: "Cratera Jezero em Marte, antigo leito de lago e delta de rio onde o jipe robô Perseverance busca bioassinaturas e sinais de vida passada."
    },
    {
        name: "PILARES DA CRIAÇÃO",
        image: "https://images-assets.nasa.gov/image/PIA15256/PIA15256~orig.jpg",
        distance: "6,500 Anos-Luz",
        speed: "28,000 km/h",
        sensor: "Hubble Space Telescope",
        eta: "12 Dias (Dobra)",
        details: "Colunas gigantes de gás frio e poeira interestelar na Nebulosa da Águia, berço ativo de novas estrelas."
    },
    {
        name: "NEBULOSA DE ÓRION",
        image: "https://images-assets.nasa.gov/image/PIA25434/PIA25434~orig.jpg",
        distance: "1,344 Anos-Luz",
        speed: "30 km/s (relativo)",
        sensor: "Webb / Spitzer Telescope",
        eta: "3 Dias (Dobra)",
        details: "Maternidade estelar densa e brilhante visível a olho nu na constelação de Órion, capturada em infravermelho pelo Webb e Spitzer."
    },
    {
        name: "JÚPITER (Mancha Vermelha)",
        image: "https://images-assets.nasa.gov/image/PIA21971/PIA21971~orig.jpg",
        distance: "778M KM",
        speed: "58.0 km/s",
        sensor: "Juno Spacecraft",
        eta: "40 Minutos (Dobra)",
        details: "Supertempestade anticiclônica gigante em Júpiter, ativa há mais de três séculos. Capturada pela sonda Juno."
    },
    {
        name: "BURACO NEGRO M87*",
        image: "https://images-assets.nasa.gov/image/PIA23122/PIA23122~orig.jpg",
        distance: "55M Anos-Luz",
        speed: "300,000 km/s",
        sensor: "Event Horizon Telescope",
        eta: "3 Meses (Dobra Máxima)",
        details: "Primeira imagem real do horizonte de eventos de um buraco negro supermassivo no centro da galáxia M87."
    }
];

// Destinos ativos — substituídos por APOD diário ao carregar, fallback se API falhar
let spaceDestinations = [...fallbackDestinations];

let currentDestIndex = 0;
let isWarping = false;

// Rotina de animação de estrelas em túnel de dobra (Starfield Warp)
function startWarpAnimation(canvas, durationMs) {
    const ctx = canvas.getContext('2d');
    canvas.width = canvas.offsetWidth;
    canvas.height = canvas.offsetHeight;
    
    const stars = [];
    const numStars = 250;
    const centerX = canvas.width / 2;
    const centerY = canvas.height / 2;
    
    // Inicializa estrelas
    for (let i = 0; i < numStars; i++) {
        stars.push({
            x: (Math.random() - 0.5) * canvas.width,
            y: (Math.random() - 0.5) * canvas.height,
            z: Math.random() * canvas.width,
            color: `hsl(${190 + Math.random() * 50}, 100%, 85%)` // Matizes frios de ciano e roxo
        });
    }
    
    let speed = 2;
    let animId;
    const startTime = Date.now();
    
    function draw() {
        const elapsed = Date.now() - startTime;
        if (elapsed > durationMs) {
            cancelAnimationFrame(animId);
            return;
        }
        
        // Fundo preto semi-transparente para dar efeito de rastro
        ctx.fillStyle = 'rgba(11, 5, 13, 0.2)';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        
        // Aceleração e desaceleração progressiva
        if (elapsed < durationMs * 0.4) {
            speed += 0.9;
        } else if (elapsed > durationMs * 0.7) {
            speed -= 0.7;
            if (speed < 2) speed = 2;
        }
        
        for (let i = 0; i < numStars; i++) {
            const s = stars[i];
            s.z -= speed;
            
            if (s.z <= 0) {
                s.z = canvas.width;
                s.x = (Math.random() - 0.5) * canvas.width;
                s.y = (Math.random() - 0.5) * canvas.height;
            }
            
            // Projeção 3D
            const px = (s.x / s.z) * canvas.width + centerX;
            const py = (s.y / s.z) * canvas.height + centerY;
            
            // Rastro da estrela (túnel de velocidade)
            const tailLength = speed * 1.5;
            const pzPrev = s.z + tailLength;
            const pxPrev = (s.x / pzPrev) * canvas.width + centerX;
            const pyPrev = (s.y / pzPrev) * canvas.height + centerY;
            
            ctx.beginPath();
            ctx.strokeStyle = s.color;
            ctx.lineWidth = Math.max(0.5, (1 - s.z / canvas.width) * 3);
            ctx.moveTo(px, py);
            ctx.lineTo(pxPrev, pyPrev);
            ctx.stroke();
        }
        
        animId = requestAnimationFrame(draw);
    }
    
    draw();
}

export function initNasa() {
    // 1. Elementos da interface
    const datePicker = document.getElementById('nasa-date-picker');
    const searchSpaceBtn = document.getElementById('nasa-search-space-btn');
    const searchEarthBtn = document.getElementById('nasa-search-earth-btn');
    
    const placeholderBox = document.getElementById('nasa-placeholder-box');
    const spaceLayout = document.getElementById('nasa-space-layout');
    const earthLayout = document.getElementById('nasa-earth-layout');
    const libSection = document.getElementById('nasa-library-section');
    
    // Sub-abas
    const subNavButtons = document.querySelectorAll('.nasa-sub-nav-item');
    const subContents = document.querySelectorAll('.nasa-sub-content');
    
    // Viagem Espacial Cockpit
    const cockpitImg = document.getElementById('cockpit-space-img');
    const hudDestName = document.getElementById('hud-dest-name');
    const hudDestDist = document.getElementById('hud-dest-dist');
    const hudDestSpeed = document.getElementById('hud-dest-speed');
    const hudDestSensor = document.getElementById('hud-dest-sensor');
    const hudWarpSpeed = document.getElementById('hud-warp-speed');
    
    const travelPrevBtn = document.getElementById('travel-prev-btn');
    const travelNextBtn = document.getElementById('travel-next-btn');
    const travelWarpBtn = document.getElementById('travel-warp-btn');
    const quickDestSelect = document.getElementById('quick-dest-select');
    
    // Chat Capsule Widget
    const agentInput = document.getElementById('nasa-agent-input');
    const agentSendBtn = document.getElementById('nasa-agent-send-btn');
    const agentHistory = document.getElementById('nasa-agent-history');
    const suggestionButtons = document.querySelectorAll('.suggestion-tag');
    
    // Configura a data padrão para hoje
    if (datePicker && !datePicker.value) {
        datePicker.value = new Date().toISOString().split('T')[0];
    }
    
    // Carrega dados iniciais do clima espacial
    loadSpaceWeather();
    
    // --- LÓGICA DE SUB-ABAS (SCAN vs TRAVEL) ---
    subNavButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            const targetSub = btn.getAttribute('data-sub');
            
            subNavButtons.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            
            subContents.forEach(c => {
                c.classList.remove('active');
                if (c.id === targetSub) c.classList.add('active');
            });
            
            // Ajusta visibilidade do placeholder e biblioteca baseado na aba ativa
            if (targetSub === 'nasa-travel-tab') {
                if (placeholderBox) placeholderBox.style.display = 'none';
                if (libSection) libSection.style.display = 'none';
            } else if (targetSub === 'nasa-scan-tab') {
                const spaceActive = spaceLayout && spaceLayout.style.display === 'grid';
                const earthActive = earthLayout && earthLayout.style.display === 'grid';
                
                if (spaceActive || earthActive) {
                    if (placeholderBox) placeholderBox.style.display = 'none';
                    if (libSection) {
                        libSection.style.display = spaceActive ? 'block' : 'none';
                    }
                } else {
                    if (placeholderBox) placeholderBox.style.display = 'flex';
                    if (libSection) libSection.style.display = 'none';
                }
            }
        });
    });

    // --- COCKPIT: VIAGEM ESPACIAL ---
    function updateCockpitUI() {
        const dest = spaceDestinations[currentDestIndex];
        hudDestName.textContent = dest.name;
        hudDestDist.textContent = dest.distance;
        hudDestSpeed.textContent = dest.speed;
        hudDestSensor.textContent = dest.sensor;
        hudWarpSpeed.textContent = isWarping ? "WARP 9.9" : "WARP 1.0";
        
        // Carrega imagem com fallback
        cockpitImg.onerror = () => {
            console.warn(`Falha ao carregar imagem de ${dest.name}, usando fallback.`);
            cockpitImg.src = 'data:image/svg+xml,' + encodeURIComponent(
                `<svg xmlns="http://www.w3.org/2000/svg" width="800" height="600">
                    <defs><linearGradient id="g" x1="0%" y1="0%" x2="100%" y2="100%">
                        <stop offset="0%" style="stop-color:#0B050D"/>
                        <stop offset="100%" style="stop-color:#1a0a2e"/>
                    </linearGradient></defs>
                    <rect fill="url(#g)" width="800" height="600"/>
                    <text x="400" y="280" text-anchor="middle" fill="#00F0FF" font-size="18" font-family="monospace">📡 SINAL PERDIDO</text>
                    <text x="400" y="320" text-anchor="middle" fill="#8892b0" font-size="14" font-family="monospace">${dest.name}</text>
                </svg>`
            );
        };
        cockpitImg.src = dest.image;
        
        // Detalhes truncados (APOD descriptions podem ser longas)
        const hudDetails = document.getElementById('hud-dest-details');
        if (hudDetails && dest.details) {
            const maxLen = 180;
            hudDetails.textContent = dest.details.length > maxLen 
                ? dest.details.substring(0, maxLen) + '…' 
                : dest.details;
        }
        
        // Mostra a data APOD na label se disponível
        const hudLabel = document.querySelector('.hud-dest-lbl');
        if (hudLabel && dest.date) {
            hudLabel.textContent = `NASA APOD — ${dest.date}`;
        } else if (hudLabel) {
            hudLabel.textContent = 'COORDENADAS ESPACIAIS:';
        }
        
        // Sincroniza o seletor rápido dropdown
        if (quickDestSelect) {
            quickDestSelect.value = currentDestIndex.toString();
        }
    }

    function triggerWarpJump(targetIndex) {
        if (isWarping) return;
        isWarping = true;
        
        const viewer = document.querySelector('.cockpit-viewer');
        const canvas = document.getElementById('warp-canvas');
        
        viewer.classList.add('warping');
        hudWarpSpeed.textContent = "WARP 9.9 (HIPERESPAÇO)";
        hudWarpSpeed.style.color = "var(--neon-red)";
        
        appendAgentMessage("system", "Propulsão de Dobra ativada! Entrando no hiperespaço rumo ao próximo destino...");
        
        // Ativa e executa a animação de túnel de dobra
        if (canvas) {
            canvas.style.display = 'block';
            startWarpAnimation(canvas, 2500);
        }
        
        setTimeout(() => {
            currentDestIndex = targetIndex;
            isWarping = false;
            updateCockpitUI();
            viewer.classList.remove('warping');
            hudWarpSpeed.style.color = "";
            
            if (canvas) {
                canvas.style.display = 'none';
            }
            
            appendAgentMessage("system", `Saltamos com sucesso! Estamos em órbita de ${spaceDestinations[currentDestIndex].name}. Coordenadas estabilizadas.`);
        }, 2500);
    }

    if (travelPrevBtn) {
        travelPrevBtn.addEventListener('click', () => {
            if (isWarping) return;
            const prevIndex = (currentDestIndex - 1 + spaceDestinations.length) % spaceDestinations.length;
            triggerWarpJump(prevIndex);
        });
    }

    if (travelNextBtn) {
        travelNextBtn.addEventListener('click', () => {
            if (isWarping) return;
            const nextIndex = (currentDestIndex + 1) % spaceDestinations.length;
            triggerWarpJump(nextIndex);
        });
    }

    if (travelWarpBtn) {
        travelWarpBtn.addEventListener('click', () => {
            if (isWarping) return;
            const nextIndex = (currentDestIndex + 1) % spaceDestinations.length;
            triggerWarpJump(nextIndex);
        });
    }

    if (quickDestSelect) {
        quickDestSelect.addEventListener('change', (e) => {
            const val = parseInt(e.target.value);
            if (val === currentDestIndex) return;
            triggerWarpJump(val);
        });
    }

    // Atualiza o dropdown de destinos rápidos com os destinos atuais
    function rebuildQuickDestSelect() {
        if (!quickDestSelect) return;
        quickDestSelect.innerHTML = '';
        spaceDestinations.forEach((dest, idx) => {
            const opt = document.createElement('option');
            opt.value = idx.toString();
            opt.textContent = dest.name;
            quickDestSelect.appendChild(opt);
        });
        quickDestSelect.value = currentDestIndex.toString();
    }

    // Carrega destinos dinâmicos das imagens APOD diárias da NASA
    async function loadDailyDestinations() {
        try {
            const res = await fetch('/api/nasa/travel-destinations');
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            const destinations = await res.json();
            
            if (destinations && destinations.length > 0) {
                spaceDestinations = destinations;
                currentDestIndex = 0;
                rebuildQuickDestSelect();
                updateCockpitUI();
                console.log(`🚀 Viagem Espacial: ${destinations.length} destinos APOD diários carregados da NASA.`);
                appendAgentMessage("system", 
                    `🌌 <b>Destinos atualizados!</b> ${destinations.length} imagens astronômicas publicadas recentemente pela NASA foram carregadas como destinos de viagem. As imagens mudam diariamente conforme a NASA publica novas capturas.`
                );
            }
        } catch (err) {
            console.warn('Viagem Espacial: usando destinos estáticos (fallback).', err.message);
        }
    }

    // Inicializa cockpit com destinos estáticos, depois tenta carregar os dinâmicos
    if (cockpitImg) {
        rebuildQuickDestSelect();
        updateCockpitUI();
        loadDailyDestinations();
    }

    // --- VARREDURA ESPACIAL (APOD + ASTEROIDS) ---
    if (searchSpaceBtn) {
        searchSpaceBtn.addEventListener('click', async () => {
            const date = datePicker.value;
            if (!date) {
                alert('Por favor, escolha uma data de varredura.');
                return;
            }
            
            searchSpaceBtn.disabled = true;
            const originalHtml = searchSpaceBtn.innerHTML;
            searchSpaceBtn.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i><span>Varrendo Espaço...</span>';
            
            try {
                const [apodRes, neoRes] = await Promise.all([
                    fetch(`/api/apod?date=${date}`),
                    fetch(`/api/nasa/asteroids?date=${date}`)
                ]);
                
                if (!apodRes.ok || !neoRes.ok) {
                    throw new Error("Erro na comunicação com a NASA.");
                }
                
                const apodData = await apodRes.json();
                const neoData = await neoRes.json();
                
                // Atualiza APOD
                const apodImg = document.getElementById('nasa-detail-img');
                const apodTitle = document.getElementById('nasa-detail-title');
                const apodDate = document.getElementById('nasa-detail-date');
                const apodCopyright = document.getElementById('nasa-detail-copyright');
                const apodExplanation = document.getElementById('nasa-detail-explanation');
                
                if (apodData.url) {
                    apodImg.src = apodData.url;
                    apodImg.style.display = (apodData.media_type === 'video' || apodData.url.includes('youtube')) ? 'none' : 'block';
                    apodTitle.textContent = apodData.title || 'Sensoriamento Planetário';
                    apodDate.innerHTML = `<i class="fa-solid fa-calendar"></i> ${apodData.date || date}`;
                    apodCopyright.innerHTML = `<i class="fa-solid fa-copyright"></i> ${apodData.copyright || 'NASA'}`;
                    apodExplanation.textContent = apodData.explanation || 'Sem explicação disponível.';
                }
                
                // Atualiza Asteroides
                const countBadge = document.getElementById('asteroids-count-badge');
                const listContainer = document.getElementById('asteroids-list-container');
                
                countBadge.textContent = `${neoData.length} Detectados`;
                listContainer.innerHTML = '';
                
                if (neoData.length === 0) {
                    listContainer.innerHTML = `
                        <div class="no-asteroids" style="text-align: center; padding: 2rem; color: var(--text-muted);">
                            <i class="fa-solid fa-circle-check" style="font-size: 2rem; color: var(--neon-emerald); margin-bottom: 0.5rem;"></i>
                            <p>Nenhum asteroide detectado nas proximidades terrestres nesta data.</p>
                        </div>
                    `;
                } else {
                    let hazardousCount = 0;
                    neoData.forEach(asteroid => {
                        if (asteroid.hazardous) hazardousCount++;
                        
                        const card = document.createElement('div');
                        card.className = `asteroid-card ${asteroid.hazardous ? 'hazardous' : 'safe'}`;
                        card.innerHTML = `
                            <div class="asteroid-header-card">
                                <span class="asteroid-name"><i class="fa-solid fa-meteor"></i> ${asteroid.name}</span>
                                <span class="asteroid-badge ${asteroid.hazardous ? 'badge-crit' : 'badge-emerald'}">
                                    ${asteroid.hazardous ? '<i class="fa-solid fa-triangle-exclamation pulse-icon"></i> PERIGO' : 'Seguro'}
                                </span>
                            </div>
                            <div class="asteroid-body-card">
                                <div class="asteroid-metric"><span class="m-label">Tamanho</span><span class="m-value">${asteroid.diameter_min}m - ${asteroid.diameter_max}m</span></div>
                                <div class="asteroid-metric"><span class="m-label">Velocidade</span><span class="m-value">${asteroid.velocity_kmh.toLocaleString('pt-BR')} km/h</span></div>
                                <div class="asteroid-metric"><span class="m-label">Aproximação</span><span class="m-value">${asteroid.miss_distance_km.toLocaleString('pt-BR')} km</span></div>
                                ${asteroid.hazardous ? `
                                <div class="asteroid-hazard-note" style="grid-column: 1 / -1; margin-top: 0.55rem; padding: 0.5rem; background: rgba(239, 68, 68, 0.08); border-left: 2px solid var(--neon-red); font-size: 0.68rem; line-height: 1.35; color: var(--text-secondary);">
                                    <i class="fa-solid fa-triangle-exclamation" style="color: var(--neon-red); margin-right: 0.25rem;"></i> 
                                    <strong>Explicação de Perigo:</strong> Diâmetro > 140m com aproximação menor que 7,5M km da Terra. Não significa colisão no momento, apenas monitoramento orbital prioritário pela NASA.
                                </div>
                                ` : ''}
                            </div>
                        `;
                        listContainer.appendChild(card);
                    });
                    
                    if (hazardousCount > 0) {
                        countBadge.className = 'feed-badge badge-crit';
                        countBadge.innerHTML = `<i class="fa-solid fa-triangle-exclamation"></i> ${neoData.length} NEOs (${hazardousCount} Perigo)`;
                    } else {
                        countBadge.className = 'feed-badge badge-emerald';
                        countBadge.innerHTML = `<i class="fa-solid fa-shield-halved"></i> ${neoData.length} NEOs (Seguros)`;
                    }
                }
                
                // Exibe resultados de espaço
                placeholderBox.style.display = 'none';
                earthLayout.style.display = 'none';
                spaceLayout.style.display = 'grid';
                if (libSection) libSection.style.display = 'block';
                
                appendAgentMessage("system", `Varredura espacial para a data ${date} concluída. Identificados ${neoData.length} asteroides no NeoWs.`);
                explainSpaceScan(apodData, neoData, date);
                
            } catch (err) {
                console.error(err);
                alert("Erro ao executar varredura espacial.");
            } finally {
                searchSpaceBtn.disabled = false;
                searchSpaceBtn.innerHTML = originalHtml;
            }
        });
    }

    function explainSpaceScan(apodData, neoData, date) {
        let hazardous = neoData.filter(a => a.hazardous);
        let html = `🚨 <b>[RELATÓRIO DE TELEMETRIA ESPACIAL - DATA: ${date}]</b><br><br>`;
        html += `🌌 <b>Registro de Monitoramento Planetário:</b> "${apodData.title || 'Sensoriamento Planetário'}"<br>`;
        html += `<i>Descrição Detalhada:</i> ${apodData.explanation || 'Sem telemetria explicativa disponível.'}<br><br>`;
        html += `☄️ <b>Tráfego de Asteroides (NeoWs):</b><br>`;
        html += `- Objetos Próximos Detectados: <b>${neoData.length}</b><br>`;
        
        if (hazardous.length > 0) {
            html += `- ⚠️ <b>Alerta de Proximidade PHA:</b> Foram detectados <b>${hazardous.length}</b> asteroides classificados como <b>Potencialmente Perigosos</b>. A classificação PHA significa que o objeto tem mais de 140 metros de diâmetro e cruza a órbita da Terra a uma distância menor que 7,5 milhões de km (0.05 UA). <b>Não há risco de colisão iminente nesta data</b>, mas a trajetória orbital é monitorada por precaução devido ao potencial destrutivo.`;
        } else {
            html += `- ✅ <b>Órbita Estável:</b> Todos os NEOs detectados passam a distâncias seguras, sem qualquer risco colisional classificado pela NASA.`;
        }
        
        appendAgentMessage("system", html);
    }

    // --- VARREDURA TERRESTRE (EONET GLOBAL ALERTS) ---
    window.currentEonetEvents = [];
    
    function triggerLocalRipple(blipElement) {
        const ripple = document.createElement('div');
        ripple.className = 'blip-ripple';
        ripple.style.position = 'absolute';
        ripple.style.border = '1px solid var(--neon-cyan)';
        ripple.style.borderRadius = '50%';
        ripple.style.width = '10px';
        ripple.style.height = '10px';
        ripple.style.top = '50%';
        ripple.style.left = '50%';
        ripple.style.transform = 'translate(-50%, -50%)';
        ripple.style.pointerEvents = 'none';
        ripple.style.animation = 'pulse-ring 1s ease-out forwards';
        
        blipElement.appendChild(ripple);
        setTimeout(() => {
            ripple.remove();
        }, 1000);
    }
    
    function renderEonetData(events) {
        const feedList = document.getElementById('earth-events-feed-list');
        const radarBlips = document.getElementById('radar-blips');
        const tooltip = document.getElementById('radar-tooltip');
        
        if (!feedList || !radarBlips) return;
        
        feedList.innerHTML = '';
        radarBlips.innerHTML = '';
        
        if (events.length === 0) {
            feedList.innerHTML = '<div style="text-align: center; padding: 2rem; color: var(--text-muted); font-size: 0.8rem;">Nenhum alerta ambiental ativo para este filtro.</div>';
            return;
        }
        
        events.forEach((event, index) => {
            const eventId = `eonet-event-${index}`;
            const blipId = `eonet-blip-${index}`;
            
            // 1. Adiciona Card no feed
            const card = document.createElement('div');
            card.className = 'earth-event-card';
            card.id = eventId;
            
            let catBadge = 'badge-med';
            if (event.category.includes('Storms')) catBadge = 'badge-high';
            if (event.category.includes('Volcanoes')) catBadge = 'badge-crit';
            if (event.category.includes('Wildfires')) catBadge = 'badge-crit';
            
            card.innerHTML = `
                <div class="earth-event-card-header">
                    <span class="earth-event-title">${event.title}</span>
                    <span class="feed-badge ${catBadge}">${event.category}</span>
                </div>
                <div class="earth-event-coords">LAT: ${event.latitude.toFixed(2)} | LON: ${event.longitude.toFixed(2)}</div>
                <div class="earth-event-meta">Fonte: ${event.source} | Data: ${event.date.slice(0,10)}</div>
            `;
            
            card.addEventListener('click', () => {
                document.querySelectorAll('.earth-event-card').forEach(c => c.classList.remove('active-card'));
                document.querySelectorAll('.radar-blip').forEach(b => b.classList.remove('active-blip'));
                
                card.classList.add('active-card');
                
                const blip = document.getElementById(blipId);
                if (blip) {
                    blip.classList.add('active-blip');
                    triggerLocalRipple(blip);
                }
                
                agentInput.value = `Explique o desastre ambiental "${event.title}" que está ocorrendo em Lat: ${event.latitude}, Lon: ${event.longitude}.`;
                agentSendBtn.click();
            });
            
            feedList.appendChild(card);
            
            // 2. Adiciona Blip no Radar
            const rad_r = 110 * Math.random(); 
            const rad_theta = Math.random() * 2 * Math.PI;
            
            const leftPercent = 50 + (rad_r * Math.cos(rad_theta) / 1.25);
            const topPercent = 50 + (rad_r * Math.sin(rad_theta) / 1.25);
            
            let blipColor = 'var(--neon-yellow)';
            if (event.category.includes('Storms')) blipColor = 'var(--neon-cyan)';
            if (event.category.includes('Volcanoes')) blipColor = 'var(--neon-purple)';
            if (event.category.includes('Wildfires')) blipColor = 'var(--neon-red)';
            
            const blip = document.createElement('div');
            blip.className = 'radar-blip';
            blip.id = blipId;
            blip.style.left = `${leftPercent}%`;
            blip.style.top = `${topPercent}%`;
            blip.style.backgroundColor = blipColor;
            blip.style.boxShadow = `0 0 10px ${blipColor}`;
            
            blip.addEventListener('mouseover', (e) => {
                if (tooltip) {
                    tooltip.innerHTML = `
                        <div style="font-weight: 700; color: var(--neon-cyan); margin-bottom: 2px;">TELEMETRIA EONET</div>
                        <div><b>Evento:</b> ${event.title}</div>
                        <div><b>Lat:</b> ${event.latitude.toFixed(2)}</div>
                        <div><b>Lon:</b> ${event.longitude.toFixed(2)}</div>
                        <div><b>Categoria:</b> ${event.category}</div>
                    `;
                    tooltip.style.display = 'block';
                    const rect = radarBlips.getBoundingClientRect();
                    const x = e.clientX - rect.left + 15;
                    const y = e.clientY - rect.top + 15;
                    tooltip.style.left = `${x}px`;
                    tooltip.style.top = `${y}px`;
                }
            });
            
            blip.addEventListener('mouseout', () => {
                if (tooltip) tooltip.style.display = 'none';
            });
            
            blip.addEventListener('click', () => {
                document.querySelectorAll('.radar-blip').forEach(b => b.classList.remove('active-blip'));
                document.querySelectorAll('.earth-event-card').forEach(c => c.classList.remove('active-card'));
                
                blip.classList.add('active-blip');
                
                const matchingCard = document.getElementById(eventId);
                if (matchingCard) {
                    matchingCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
                    matchingCard.classList.add('highlight-flash');
                    setTimeout(() => {
                        matchingCard.classList.remove('highlight-flash');
                    }, 1500);
                }
                
                agentInput.value = `Explique o desastre ambiental de EONET: ${event.title}. Quais as principais consequências e histórico de eventos desse tipo no Brasil ou no bioma correspondente?`;
                agentSendBtn.click();
            });
            
            radarBlips.appendChild(blip);
        });
    }

    if (searchEarthBtn) {
        searchEarthBtn.addEventListener('click', async () => {
            searchEarthBtn.disabled = true;
            const originalHtml = searchEarthBtn.innerHTML;
            searchEarthBtn.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i><span>Varrendo Terra...</span>';
            
            try {
                const res = await fetch('/api/nasa/earth');
                if (!res.ok) throw new Error("Erro na varredura terrestre.");
                const events = await res.json();
                
                window.currentEonetEvents = events;
                renderEonetData(events);
                
                // Exibe resultados terrestres
                placeholderBox.style.display = 'none';
                spaceLayout.style.display = 'none';
                earthLayout.style.display = 'grid';
                if (libSection) libSection.style.display = 'none';
                
                appendAgentMessage("system", `Varredura terrestre global via NASA EONET concluída. Identificados ${events.length} desastres ambientais ativos de severidade média/alta.`);
                
            } catch (err) {
                console.error(err);
                alert("Erro ao executar varredura terrestre.");
            } finally {
                searchEarthBtn.disabled = false;
                searchEarthBtn.innerHTML = originalHtml;
            }
        });
    }

    // Configura os botões de filtros de categoria
    const filterButtons = document.querySelectorAll('#earth-filters-row .map-nav-btn');
    filterButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            filterButtons.forEach(b => b.classList.remove('active-filter'));
            btn.classList.add('active-filter');
            
            const filterVal = btn.getAttribute('data-filter');
            if (filterVal === 'all') {
                renderEonetData(window.currentEonetEvents);
            } else {
                const filtered = window.currentEonetEvents.filter(e => e.category.toLowerCase().includes(filterVal.toLowerCase()));
                renderEonetData(filtered);
            }
        });
    });

    // Configura o pulso do sonar sintético e efeito de áudio
    const pingBtn = document.getElementById('radar-ping-btn');
    const sonarRipple = document.getElementById('sonar-ripple');
    
    if (pingBtn && sonarRipple) {
        pingBtn.addEventListener('click', () => {
            try {
                const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
                const osc = audioCtx.createOscillator();
                const gain = audioCtx.createGain();
                
                osc.type = 'sine';
                osc.frequency.setValueAtTime(800, audioCtx.currentTime);
                osc.frequency.exponentialRampToValueAtTime(120, audioCtx.currentTime + 1.2);
                
                gain.gain.setValueAtTime(0.2, audioCtx.currentTime);
                gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + 1.2);
                
                osc.connect(gain);
                gain.connect(audioCtx.destination);
                
                osc.start();
                osc.stop(audioCtx.currentTime + 1.3);
            } catch (err) {
                console.error("Falha ao inicializar áudio do sonar:", err);
            }
            
            sonarRipple.classList.remove('pinging');
            void sonarRipple.offsetWidth;
            sonarRipple.classList.add('pinging');
            
            const blips = document.querySelectorAll('.radar-blip');
            blips.forEach(blip => {
                const left = parseFloat(blip.style.left);
                const top = parseFloat(blip.style.top);
                const dx = left - 50;
                const dy = top - 50;
                const dist = Math.sqrt(dx*dx + dy*dy);
                
                const delay = dist * 10;
                setTimeout(() => {
                    blip.style.transform = 'translate(-50%, -50%) scale(1.8)';
                    setTimeout(() => {
                        blip.style.transform = 'translate(-50%, -50%) scale(1)';
                    }, 300);
                }, delay);
            });
        });
    }

    // --- AGENTE ESPECIALISTA DA NASA CHAT WIDGET ---
    function appendAgentMessage(sender, text) {
        const msgDiv = document.createElement('div');
        msgDiv.className = `agent-msg ${sender}`;
        msgDiv.innerHTML = `<p>${text.replace(/\n/g, '<br>')}</p>`;
        agentHistory.appendChild(msgDiv);
        agentHistory.scrollTop = agentHistory.scrollHeight;
    }

    async function sendNasaAgentQuery() {
        const query = agentInput.value.trim();
        if (!query) return;
        
        appendAgentMessage("user", query);
        agentInput.value = '';
        
        // Coloca indicador de digitação (thinking)
        const thinkingDiv = document.createElement('div');
        thinkingDiv.className = 'agent-msg system thinking';
        thinkingDiv.innerHTML = '<p class="thinking-dots"><span></span><span></span><span></span></p>';
        agentHistory.appendChild(thinkingDiv);
        agentHistory.scrollTop = agentHistory.scrollHeight;
        
        // Prepara contexto baseado na aba de navegação ativa
        let contextText = "Estamos visualizando a aba da NASA no painel principal.";
        const travelTab = document.getElementById('nasa-travel-tab');
        if (travelTab && travelTab.classList.contains('active')) {
            const dest = spaceDestinations[currentDestIndex];
            contextText = `O usuário está na viagem espacial interativa visualizando o destino ${dest.name}. Detalhes do destino: ${dest.details}. Distância: ${dest.distance}, Sensor: ${dest.sensor}, Velocidade: ${dest.speed}.`;
        } else {
            const date = datePicker.value;
            contextText = `O usuário está consultando a varredura científica para a data de referência ${date}.`;
        }
        
        try {
            const res = await fetch('/api/nasa/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ query, context: contextText })
            });
            
            // Remove o thinking indicador
            thinkingDiv.remove();
            
            if (!res.ok) throw new Error("Erro de resposta do agente.");
            const data = await res.json();
            
            appendAgentMessage("system", data.answer);
            
        } catch (err) {
            thinkingDiv.remove();
            console.error(err);
            appendAgentMessage("system", "Houve uma interrupção na telemetria de comunicações do agente Sentinela-AI. Por favor, repita a pergunta.");
        }
    }

    if (agentSendBtn) {
        agentSendBtn.addEventListener('click', sendNasaAgentQuery);
    }
    
    if (agentInput) {
        agentInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') {
                sendNasaAgentQuery();
            }
        });
    }

    suggestionButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            agentInput.value = btn.getAttribute('data-query');
            sendNasaAgentQuery();
        });
    });

    const sugExplainBtn = document.getElementById('sug-explain-current');
    if (sugExplainBtn) {
        sugExplainBtn.addEventListener('click', () => {
            const dest = spaceDestinations[currentDestIndex];
            agentInput.value = `Explique detalhadamente o que estou observando em ${dest.name} na viagem espacial atual.`;
            sendNasaAgentQuery();
        });
    }

    // --- Biblioteca de Mídia da NASA (Pesquisa por termo) ---
    const libInput = document.getElementById('nasa-library-input');
    const libBtn = document.getElementById('nasa-library-btn');
    const libGrid = document.getElementById('nasa-library-grid');

    if (libBtn) {
        libBtn.addEventListener('click', async () => {
            const query = libInput.value.trim();
            if (!query) {
                alert('Por favor, digite um termo para pesquisar na biblioteca da NASA.');
                return;
            }
            
            libBtn.disabled = true;
            const originalHtml = libBtn.innerHTML;
            libBtn.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i><span>Buscando...</span>';
            libGrid.innerHTML = '';
            
            try {
                const res = await fetch(`https://images-api.nasa.gov/search?q=${encodeURIComponent(query)}&media_type=image`);
                if (!res.ok) throw new Error("Erro ao consultar biblioteca.");
                const data = await res.json();
                
                const items = data.collection.items.slice(0, 8);
                
                if (items.length === 0) {
                    libGrid.innerHTML = '<div class="no-results" style="grid-column: 1/-1; text-align: center; color: var(--text-muted); padding: 2rem;"><p>Nenhum resultado encontrado.</p></div>';
                } else {
                    items.forEach(item => {
                        const info = item.data[0];
                        const link = item.links[0];
                        
                        const card = document.createElement('div');
                        card.className = 'nasa-lib-card';
                        card.innerHTML = `
                            <div class="nasa-lib-img-box">
                                <img src="${link.href}" alt="${info.title}">
                            </div>
                            <div class="nasa-lib-info">
                                <h4 class="nasa-lib-title">${info.title}</h4>
                                <p class="nasa-lib-desc">${info.description || 'Sem descrição.'}</p>
                                <div class="nasa-lib-meta">
                                    <span>${info.date_created ? info.date_created.slice(0, 10) : 'Data N/I'}</span>
                                    <span>${info.center || 'NASA'}</span>
                                </div>
                            </div>
                        `;
                        card.addEventListener('click', () => {
                            // Clicar no card faz uma pergunta ao agente da NASA sobre a imagem
                            agentInput.value = `Explique a imagem histórica da NASA sobre "${info.title}": ${info.description || ''}`;
                            agentSendBtn.click();
                            
                            // Também abre o link da imagem
                            window.open(link.href, '_blank');
                        });
                        libGrid.appendChild(card);
                    });
                }
            } catch (err) {
                console.error("Erro na biblioteca de mídia:", err);
            } finally {
                libBtn.disabled = false;
                libBtn.innerHTML = originalHtml;
            }
        });
    }

    // --- Simulação do Clima Espacial (Kp Index) ---
    const btnNormal = document.getElementById('sim-btn-normal');
    const btnAlert = document.getElementById('sim-btn-alert');
    const btnCritical = document.getElementById('sim-btn-critical');

    if (btnNormal) {
        btnNormal.addEventListener('click', () => {
            setActiveSimBtn(btnNormal);
            updateSpaceWeatherUI({
                kp_index: 1.8,
                solar_wind_speed: 340.2,
                radiation_level: "NORMAL",
                solar_flare: "C1.2",
                details: "Atividade solar calma (Kp 1.8). Todos os satélites de monitoramento em operação normal 100%.",
                gst_active: false
            });
        });
    }

    if (btnAlert) {
        btnAlert.addEventListener('click', () => {
            setActiveSimBtn(btnAlert);
            updateSpaceWeatherUI({
                kp_index: 5.4,
                solar_wind_speed: 580.4,
                radiation_level: "ALERT",
                solar_flare: "M3.4",
                details: "Tempestade geomagnética moderada. Transmissões de satélites no Cerrado sob interferência.",
                gst_active: true
            });
        });
    }

    if (btnCritical) {
        btnCritical.addEventListener('click', () => {
            setActiveSimBtn(btnCritical);
            updateSpaceWeatherUI({
                kp_index: 8.7,
                solar_wind_speed: 895.1,
                radiation_level: "CRITICAL",
                solar_flare: "X2.5",
                details: "Tempestade solar severa. Sentinel-2A em standby automático para proteção térmica dos sensores ópticos.",
                gst_active: true
            });
        });
    }
}

function setActiveSimBtn(activeBtn) {
    const buttons = document.querySelectorAll('.sim-btn');
    buttons.forEach(btn => btn.classList.remove('active'));
    activeBtn.classList.add('active');
}

export async function loadSpaceWeather() {
    try {
        const res = await fetch('/api/nasa/spaceweather');
        if (!res.ok) throw new Error("Erro ao buscar clima espacial.");
        const data = await res.json();
        updateSpaceWeatherUI(data);
    } catch (e) {
        console.error("Falha ao carregar clima espacial:", e);
    }
}

function updateSpaceWeatherUI(data) {
    const kpVal = document.getElementById('weather-kp-val');
    const kpDesc = document.getElementById('weather-kp-desc');
    const windVal = document.getElementById('weather-wind-val');
    const flareVal = document.getElementById('weather-flare-val');
    const radVal = document.getElementById('weather-rad-val');
    const alertCard = document.getElementById('weather-alert-card');
    const statusVal = document.getElementById('weather-const-status');
    const alertDetails = document.getElementById('weather-alert-details');

    if (!kpVal) return;

    kpVal.textContent = data.kp_index.toFixed(1);
    windVal.textContent = `${data.solar_wind_speed.toLocaleString('pt-BR')} km/s`;
    flareVal.textContent = data.solar_flare;
    radVal.textContent = data.radiation_level;
    alertDetails.textContent = data.details;

    alertCard.className = 'weather-alert-card';
    radVal.className = 'w-value';

    if (data.radiation_level === 'CRITICAL') {
        alertCard.classList.add('alert-critical');
        radVal.classList.add('text-fiap');
        statusVal.textContent = 'CRÍTICO';
        kpDesc.textContent = 'G4/G5 Extrema';
        updateHeaderSatelliteStatus('CRITICAL', 'Constelação: 2 Ativos (S2-A Standby)');
    } else if (data.radiation_level === 'ALERT') {
        alertCard.classList.add('alert-warning');
        radVal.classList.add('text-warn');
        statusVal.textContent = 'DEGRADADO';
        kpDesc.textContent = 'G1/G2 Moderada';
        updateHeaderSatelliteStatus('ALERT', 'Constelação: 3 Ativos (Landsat-9 Degradado)');
    } else {
        alertCard.classList.add('alert-normal');
        radVal.classList.add('text-emerald');
        statusVal.textContent = 'NOMINAL';
        kpDesc.textContent = 'Kp Calmo';
        updateHeaderSatelliteStatus('NORMAL', 'Constelação: 4 Ativos (100% Nominal)');
    }
}

function updateHeaderSatelliteStatus(status, text) {
    const badge = document.querySelector('.satellite-badge');
    if (!badge) return;
    
    badge.className = 'satellite-badge';
    
    let iconClass = 'fa-satellite';
    if (status === 'CRITICAL') {
        badge.classList.add('pulse-red');
        iconClass = 'fa-triangle-exclamation';
    } else if (status === 'ALERT') {
        badge.classList.add('pulse-yellow');
        iconClass = 'fa-circle-exclamation';
    } else {
        badge.classList.add('pulse-green');
        iconClass = 'fa-satellite';
    }
    badge.innerHTML = `<i class="fa-solid ${iconClass}"></i> <span>${text}</span> <i class="fa-solid fa-circle-question" style="opacity: 0.8; font-size: 0.85rem; margin-left: 0.25rem;"></i>`;
}
