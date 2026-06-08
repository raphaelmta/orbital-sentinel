/*
   Orbital Sentinel — Autenticação (gate de login)
   Grupo 26 · FIAP Global Solution
   Usuário = e-mail do integrante · Senha = RM (aceita com ou sem o prefixo "RM")
*/

// Credenciais dos integrantes do grupo
const USERS = [
    { email: "ph_meneses@hotmail.com", rm: "566417", name: "Luiz Phelipe Araujo", role: "Representante" },
    { email: "arthurthomazini40@gmail.com", rm: "562260", name: "Arthur Thomazini", role: "Membro" },
    { email: "raphaelmartins111@gmail.com", rm: "562664", name: "Raphael Amaral", role: "Membro" },
    { email: "maioelom@gmail.com", rm: "564921", name: "Elom Nascimento", role: "Membro" },
    { email: "henriquemeira@outlook.com", rm: "565646", name: "Henrique Meira", role: "Membro" },
];

const SESSION_KEY = "orbital_sentinel_session";

// Normaliza a senha: remove "RM"/espaços e mantém só os dígitos
function normalizeRM(value) {
    return (value || "").toString().trim().toUpperCase().replace(/^RM/, "").replace(/\s+/g, "");
}

function findUser(email, password) {
    const emailNorm = (email || "").trim().toLowerCase();
    const rmNorm = normalizeRM(password);
    return USERS.find(u => u.email.toLowerCase() === emailNorm && u.rm === rmNorm) || null;
}

function getSession() {
    try {
        return JSON.parse(sessionStorage.getItem(SESSION_KEY));
    } catch {
        return null;
    }
}

function setSession(user) {
    sessionStorage.setItem(SESSION_KEY, JSON.stringify({
        email: user.email,
        name: user.name,
        role: user.role,
        at: Date.now(),
    }));
}

function clearSession() {
    sessionStorage.removeItem(SESSION_KEY);
}

function initials(name) {
    const parts = name.split(/\s+/).filter(Boolean);
    return ((parts[0]?.[0] || "") + (parts[parts.length - 1]?.[0] || "")).toUpperCase();
}

// Mostra a barra de usuário logado na sidebar e ativa o logout
function renderSessionBar(session) {
    const footer = document.querySelector(".sidebar-footer");
    if (!footer || document.getElementById("user-session-bar")) return;

    const bar = document.createElement("div");
    bar.className = "user-session-bar";
    bar.id = "user-session-bar";
    bar.innerHTML = `
        <div class="user-avatar">${initials(session.name)}</div>
        <div class="user-meta">
            <span class="user-name" title="${session.email}">${session.name}</span>
            <span class="user-role">${session.role} · Grupo RHEAL</span>
        </div>
        <button class="logout-btn" id="logout-btn" title="Sair">
            <i class="fa-solid fa-arrow-right-from-bracket"></i>
        </button>
    `;
    footer.appendChild(bar);

    document.getElementById("logout-btn").addEventListener("click", () => {
        clearSession();
        window.location.reload();
    });
}

function unlockApp(session) {
    const overlay = document.getElementById("login-overlay");
    if (overlay) overlay.classList.add("hidden");
    document.body.style.overflow = "";
    renderSessionBar(session);
}

function wireLoginForm() {
    const form = document.getElementById("login-form");
    const errorBox = document.getElementById("login-error");
    const toggle = document.getElementById("toggle-password");
    const pwdInput = document.getElementById("login-password");

    if (toggle && pwdInput) {
        toggle.addEventListener("click", () => {
            const isPwd = pwdInput.type === "password";
            pwdInput.type = isPwd ? "text" : "password";
            toggle.innerHTML = isPwd
                ? '<i class="fa-solid fa-eye-slash"></i>'
                : '<i class="fa-solid fa-eye"></i>';
        });
    }

    if (!form) return;
    form.addEventListener("submit", (e) => {
        e.preventDefault();
        const email = document.getElementById("login-email").value;
        const password = pwdInput.value;
        const user = findUser(email, password);

        if (user) {
            setSession(user);
            unlockApp(getSession());
        } else {
            errorBox.classList.add("show");
            setTimeout(() => errorBox.classList.remove("show"), 2500);
        }
    });
}

document.addEventListener("DOMContentLoaded", () => {
    const session = getSession();
    if (session) {
        unlockApp(session);
    } else {
        // Garante que a tela de login bloqueie a interação
        document.body.style.overflow = "hidden";
    }
    wireLoginForm();
});
