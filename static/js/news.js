// Módulo Central de Notícias Climáticas — Orbital Sentinel (Fase 5 Estendida)

let selectedNewsIds = [];

export function initNews() {
    const gridContainer = document.getElementById('news-grid-container');
    const analyzeBtn = document.getElementById('news-analyze-btn');
    const crossBtn = document.getElementById('news-cross-btn');
    const counterBadge = document.getElementById('selected-news-counter');
    const agentHistory = document.getElementById('news-agent-history');

    if (!gridContainer) return;

    // 1. Carrega notícias iniciais do Backend
    loadNewsGrid();

    async function loadNewsGrid() {
        try {
            const res = await fetch('/api/news');
            if (!res.ok) throw new Error("Erro ao buscar notícias climáticas.");
            const newsList = await res.json();

            gridContainer.innerHTML = '';
            selectedNewsIds = [];
            updateControlPanel();

            newsList.forEach(news => {
                const card = document.createElement('div');
                card.className = 'news-card';
                card.setAttribute('data-id', news.id);

                card.innerHTML = `
                    <div class="news-card-header">
                        <span class="feed-badge badge-med">${news.category}</span>
                        <div class="news-checkbox"><i class="fa-solid fa-check"></i></div>
                    </div>
                    <h4 class="news-card-title">${news.title}</h4>
                    <p class="news-card-desc">${news.description}</p>
                    <div class="news-card-footer" style="margin-bottom: 0.5rem;">
                        <span><i class="fa-solid fa-earth-americas text-fiap"></i> ${news.impact_biome}</span>
                        <span><i class="fa-solid fa-calendar"></i> ${news.date}</span>
                    </div>
                    <div class="news-card-link-row" style="margin-top: auto; border-top: 1px solid rgba(255,255,255,0.05); padding-top: 0.55rem; display: flex; justify-content: flex-end;">
                        <a href="${news.link || '#'}" target="_blank" class="news-link-btn" style="color: var(--neon-cyan); text-decoration: none; font-size: 0.75rem; font-weight: 600; display: inline-flex; align-items: center; gap: 0.25rem; transition: var(--transition-smooth);">
                            <i class="fa-solid fa-arrow-up-right-from-square"></i> Ver Publicação ↗
                        </a>
                    </div>
                `;

                card.addEventListener('click', (e) => {
                    // Previne duplicação e cliques indesejados
                    toggleNewsSelection(news.id, card);
                });

                const linkBtn = card.querySelector('.news-link-btn');
                if (linkBtn) {
                    linkBtn.addEventListener('click', (e) => {
                        e.stopPropagation();
                    });
                }

                gridContainer.appendChild(card);
            });
        } catch (e) {
            console.error(e);
            gridContainer.innerHTML = '<div style="grid-column: 1/-1; text-align: center; color: var(--text-muted); padding: 3rem;"><i class="fa-solid fa-circle-exclamation" style="font-size: 2rem; margin-bottom: 0.5rem;"></i><p>Falha ao carregar compilação de notícias ecológicas.</p></div>';
        }
    }

    function toggleNewsSelection(id, cardElement) {
        const index = selectedNewsIds.indexOf(id);

        if (index > -1) {
            // Remove da seleção
            selectedNewsIds.splice(index, 1);
            cardElement.classList.remove('selected');
        } else {
            // Adiciona se não exceder o limite de 2
            if (selectedNewsIds.length >= 2) {
                alert("Você pode cruzar e analisar no máximo duas notícias simultaneamente.");
                return;
            }
            selectedNewsIds.push(id);
            cardElement.classList.add('selected');
        }

        updateControlPanel();
    }

    function updateControlPanel() {
        const count = selectedNewsIds.length;

        // Atualiza contador textual
        if (count === 0) {
            counterBadge.textContent = "Nenhuma notícia selecionada";
            counterBadge.style.color = "var(--text-secondary)";
            analyzeBtn.disabled = true;
            crossBtn.disabled = true;
        } else if (count === 1) {
            counterBadge.textContent = "1 notícia selecionada";
            counterBadge.style.color = "var(--neon-cyan)";
            analyzeBtn.disabled = false;
            crossBtn.disabled = true;
        } else {
            counterBadge.textContent = "2 notícias selecionadas (Limite atingido)";
            counterBadge.style.color = "var(--neon-purple)";
            analyzeBtn.disabled = true;
            crossBtn.disabled = false;
        }
    }

    function appendAgentMessage(sender, text) {
        const msgDiv = document.createElement('div');
        msgDiv.className = `agent-msg ${sender}`;
        msgDiv.innerHTML = `<p>${text.replace(/\n/g, '<br>')}</p>`;
        agentHistory.appendChild(msgDiv);
        agentHistory.scrollTop = agentHistory.scrollHeight;
    }

    async function executeNewsAnalysis(isCrossMode) {
        if (selectedNewsIds.length === 0) return;

        // Mensagem de log do usuário
        let userQuery = "";
        if (isCrossMode) {
            userQuery = `Solicito o cruzamento e a análise climática das notícias ecológicas selecionadas (IDs: ${selectedNewsIds.join(', ')}).`;
        } else {
            userQuery = `Por favor, faça uma análise detalhada do impacto ecológico da notícia selecionada (ID: ${selectedNewsIds[0]}).`;
        }

        appendAgentMessage("user", userQuery);

        // Adiciona indicador de digitação (thinking)
        const thinkingDiv = document.createElement('div');
        thinkingDiv.className = 'agent-msg system thinking';
        thinkingDiv.innerHTML = '<p class="thinking-dots"><span></span><span></span><span></span></p>';
        agentHistory.appendChild(thinkingDiv);
        agentHistory.scrollTop = agentHistory.scrollHeight;

        try {
            const res = await fetch('/api/news/analyze', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ news_ids: selectedNewsIds })
            });

            // Remove o indicador de digitação
            thinkingDiv.remove();

            if (!res.ok) throw new Error("Erro na comunicação com a API de análise.");
            const data = await res.json();

            // Renderiza resposta formatada em Markdown simples
            appendAgentMessage("system", data.answer);
        } catch (err) {
            thinkingDiv.remove();
            console.error(err);
            appendAgentMessage("system", "Houve um erro de telemetria ao conectar com o Analista Climático da Orbital Sentinel. Por favor, tente novamente.");
        }
    }

    if (analyzeBtn) {
        analyzeBtn.addEventListener('click', () => executeNewsAnalysis(false));
    }

    if (crossBtn) {
        crossBtn.addEventListener('click', () => executeNewsAnalysis(true));
    }
}
