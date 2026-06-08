export function initChat() {
    const sendBtn = document.getElementById('chat-send-btn');
    const chatInput = document.getElementById('chat-input');

    if (sendBtn && chatInput) {
        sendBtn.addEventListener('click', sendMessage);
        chatInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') {
                sendMessage();
            }
        });
    }
}

async function sendMessage() {
    const input = document.getElementById('chat-input');
    const query = input.value.trim();
    if (!query) return;

    // Limpa input
    input.value = '';

    // 1. Adiciona mensagem do usuário no feed
    appendMessage(query, 'user');

    // 2. Exibe o painel de Pensamento dos Agentes
    const thoughtCard = document.getElementById('agent-thought-card');
    const thoughtList = document.getElementById('thought-steps-list');
    thoughtCard.style.display = 'block';
    thoughtList.innerHTML = '<li>🔍 Analisando intenção do usuário...</li>';

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query: query })
        });

        if (!response.ok) throw new Error("Erro na comunicação com os agentes.");
        const data = await response.json();

        // 3. Renderiza os passos de pensamento dinamicamente
        thoughtList.innerHTML = '';
        
        let delay = 0;
        data.steps.forEach((step, idx) => {
            setTimeout(() => {
                const li = document.createElement('li');
                const emoji = step.type === 'routing' ? '🧭' : '🤖';
                li.innerHTML = `<b>${emoji} ${step.type === 'routing' ? 'Roteador' : 'Especialista'}</b>: ${step.message}`;
                thoughtList.appendChild(li);
            }, delay);
            delay += 600; // Efeito cascata suave
        });

        // 4. Exibe a resposta final após o término dos passos
        setTimeout(() => {
            appendMessage(data.answer, 'assistant');
            
            // Oculta o pensamento com suavidade após alguns segundos
            setTimeout(() => {
                thoughtCard.style.display = 'none';
            }, 3000);
        }, delay + 400);

    } catch (e) {
        console.error('Falha no chat:', e);
        setTimeout(() => {
            appendMessage("❌ Desculpe, não consegui obter resposta dos agentes de monitoramento espacial. Verifique suas credenciais de IA no backend.", 'assistant');
            thoughtCard.style.display = 'none';
        }, 1000);
    }
}

function appendMessage(text, sender) {
    const history = document.getElementById('chat-history');
    const msgDiv = document.createElement('div');
    msgDiv.className = `chat-message ${sender}`;
    
    // Suporta renderização básica de Markdown (conversão de **negrito** e quebras de linha)
    let formattedText = text
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>')
        .replace(/\n/g, '<br>');
        
    msgDiv.innerHTML = formattedText;
    
    history.appendChild(msgDiv);
    
    // Auto-scroll para a última mensagem
    history.scrollTop = history.scrollHeight;
}
