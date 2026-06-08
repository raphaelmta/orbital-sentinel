let currentAlert = null;
let currentType = null;

export function initVision() {
    const runBtn = document.getElementById('run-yolo-btn');
    const closeBtn = document.getElementById('close-panel-btn');

    if (runBtn) {
        runBtn.addEventListener('click', executeYoloDetection);
    }

    if (closeBtn) {
        closeBtn.addEventListener('click', () => {
            const panel = document.getElementById('detail-panel');
            panel.classList.remove('open');
        });
    }
}

export function selectAlertForVision(alert, type) {
    currentAlert = alert;
    currentType = type;

    // Reinicia o estado da imagem para visão bruta (antes do YOLO)
    const imgView = document.getElementById('satellite-raw-img');
    const resultsCard = document.getElementById('vision-results-card');
    const scanLine = document.getElementById('scan-line-effect');

    // Cena de satélite REAL e DINÂMICA: recorte da NASA GIBS para as coordenadas/data do alerta.
    if (alert && alert.latitude != null && alert.longitude != null) {
        const date = (alert.timestamp || alert.date || '').slice(0, 10);
        const params = new URLSearchParams({
            lat: alert.latitude,
            lon: alert.longitude,
            event_type: type || 'desmatamento'
        });
        if (date) params.set('date', date);
        imgView.src = `/api/scene?${params.toString()}&t=${Date.now()}`;
    } else if (type.includes('Incêndio') || type.includes('Fogo')) {
        imgView.src = '/data/satellite_images/fire_satellite_1.jpg';
    } else {
        imgView.src = '/data/satellite_images/deforestation_satellite_1.jpg';
    }

    // Limpa detecções antigas
    resultsCard.style.display = 'none';
    scanLine.style.display = 'none';
}

async function executeYoloDetection() {
    if (!currentAlert) return;

    const scanLine = document.getElementById('scan-line-effect');
    const resultsCard = document.getElementById('vision-results-card');
    const detectionsList = document.getElementById('detections-list-view');
    const imgView = document.getElementById('satellite-raw-img');

    // 1. Inicia efeito visual de scanner
    scanLine.style.display = 'block';
    resultsCard.style.display = 'none';

    try {
        const response = await fetch('/api/detect', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                alert_id: currentAlert.id,
                event_type: currentType,
                latitude: currentAlert.latitude,
                longitude: currentAlert.longitude,
                date: (currentAlert.timestamp || currentAlert.date || '').slice(0, 10)
            })
        });

        if (!response.ok) throw new Error("Erro ao executar detecção.");
        const data = await response.json();

        // 2. Para scanner e atualiza a imagem com o resultado do YOLO
        scanLine.style.display = 'none';
        
        // Cache busting para garantir que atualize a imagem
        imgView.src = `${data.image_url}?t=${new Date().getTime()}`;

        // 3. Monta lista de detecções detalhadas (Fase 4)
        detectionsList.innerHTML = '';
        
        if (data.detections.length === 0) {
            detectionsList.innerHTML = '<li class="detection-item-expanded" style="text-align: center; color: var(--text-muted); padding: 1rem;"><i class="fa-solid fa-circle-info"></i> Nenhuma ameaça identificada na cena.</li>';
        } else {
            data.detections.forEach(det => {
                const li = document.createElement('li');
                li.className = `detection-item-expanded ${det.type}`;
                
                // Cor para a barra de progresso baseada no tipo
                let colorBar = 'var(--neon-cyan)';
                if (det.type === 'intrusion') colorBar = 'var(--neon-orange)';
                if (det.type === 'wildfire') colorBar = 'var(--neon-red)';
                if (det.type === 'deforestation') colorBar = 'var(--neon-yellow)';

                const explanation = det.explanation || "Detecção automática de atividade incomum na imagem satélite.";
                const matchReason = det.match_reason || "Correspondência geométrica e espectral processada pelo modelo de visão.";

                li.innerHTML = `
                    <div class="detection-item-header">
                        <span class="det-label"><i class="fa-solid fa-triangle-exclamation"></i> <b>${det.label}</b></span>
                        <span class="det-conf-badge">${(det.confidence * 100).toFixed(0)}% Confiança</span>
                    </div>
                    
                    <div class="detection-confidence-wrapper">
                        <div class="detection-confidence-bar">
                            <div class="detection-confidence-fill" style="width: ${(det.confidence * 100).toFixed(0)}%; background-color: ${colorBar};"></div>
                        </div>
                    </div>
                    
                    <div class="detection-details-body">
                        <div class="detection-desc"><b>Ocorrência:</b> ${explanation}</div>
                        <div class="detection-reason"><b>Motivo do Match:</b> ${matchReason}</div>
                    </div>
                `;
                detectionsList.appendChild(li);
            });
        }

        resultsCard.style.display = 'block';

    } catch (e) {
        console.error('Erro na detecção YOLO:', e);
        scanLine.style.display = 'none';
        alert('Falha ao processar detecção YOLOv8 no servidor.');
    }
}

// Executa inicialização
initVision();
