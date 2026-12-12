const API_BASE = "/api";

let currentUser = null;
let housesList = [];
let housesMap = {};

async function apiFetch(endpoint, options = {}) {
    const isFormData = options.body instanceof FormData;
    const headers = isFormData
        ? { ...options.headers }
        : {
            "Content-Type": "application/json",
            ...options.headers
        };

    const response = await fetch(API_BASE + endpoint, {
        credentials: "same-origin",
        ...options,
        headers
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
        throw new Error(data.error || "Request failed (" + response.status + ")");
    }
    return data;
}

function showAlert(message, isError = false) {
    const box = document.getElementById("alert-box");
    if (!box) return;
    box.textContent = message;
    box.className = isError ? "alert error" : "alert";
    setTimeout(() => box.classList.add("hidden"), 5000);
}

function getHouseBannerStyle(houseId) {
    if (houseId === null || houseId === undefined || houseId === "" || isNaN(Number(houseId))) {
        return "background: linear-gradient(135deg, #1f242d 0%, #353b48 100%);";
    }

    const id = Number(houseId);
    const hue = Math.round((id * 137.508) % 360);
    const colorStart = `hsl(${hue}, 75%, 28%)`;
    const colorEnd = `hsl(${(hue + 40) % 360}, 85%, 46%)`;

    return `background: linear-gradient(135deg, ${colorStart} 0%, ${colorEnd} 100%);`;
}

function getHouseBannerClass(houseName) {
    return "";
}

function getInitials(name) {
    if (!name) return "?";
    const parts = name.trim().split(/\s+/);
    if (parts.length === 1) return parts[0].substring(0, 2).toUpperCase();
    return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
}

async function loadDictionaries() {
    try {
        const [roles, houses] = await Promise.all([
            apiFetch("/roles"),
            apiFetch("/houses")
        ]);

        housesList = houses;
        housesMap = {};
        houses.forEach(h => { housesMap[h.id] = h; });

        const roleSelect = document.getElementById("reg-role");
        if (roleSelect) {
            roleSelect.innerHTML = roles.map(r =>
                '<option value="' + r.id + '">' + r.role_name.toUpperCase() + '</option>'
            ).join("");
        }

        const houseOptionsHtml = '<option value="all">All Great Houses</option>' +
            houses.map(h => '<option value="' + h.id + '">House ' + h.name + '</option>').join("");

        const filterKnights = document.getElementById("filter-knights");
        if (filterKnights) filterKnights.innerHTML = houseOptionsHtml;

        const filterLords = document.getElementById("filter-lords");
        if (filterLords) filterLords.innerHTML = houseOptionsHtml;

        const params = new URLSearchParams(window.location.search);
        const houseParam = params.get("house");
        if (houseParam) {
            if (filterKnights) filterKnights.value = houseParam;
            if (filterLords) filterLords.value = houseParam;
        }
    } catch (err) {
        console.warn("Could not load dictionaries:", err.message);
    }
}

async function checkAuth() {
    try {
        currentUser = await apiFetch("/me");
        updateNavUI(currentUser);
    } catch (_) {
        currentUser = null;
        updateNavUI(null);
    }
}

function updateNavUI(user) {
    const isLoggedIn = Boolean(user);
    const navInbox = document.getElementById("nav-inbox-wrapper");
    if (navInbox) navInbox.classList.toggle("hidden", !isLoggedIn);
    const hasHouse = isLoggedIn && user.house_id !== null;
    const navProfile = document.getElementById("nav-profile");
    if (navProfile) navProfile.classList.toggle("hidden", !isLoggedIn);
    const navLogout = document.getElementById("nav-logout");
    if (navLogout) navLogout.classList.toggle("hidden", !isLoggedIn);
    const navAuth = document.getElementById("nav-auth");
    if (navAuth) navAuth.classList.toggle("hidden", isLoggedIn);
    const navHouse = document.getElementById("nav-house");
    if (navHouse) navHouse.classList.toggle("hidden", !hasHouse);

    let badgeText = "Guest (Spectator)";
    if (user) {
        const houseObj = housesMap[user.house_id];
        const houseLabel = houseObj ? "House " + houseObj.name : "No House";
        badgeText = user.username + " • " + user.role + " (" + houseLabel + ")";
    }

    const badgeKnights = document.getElementById("user-badge-knights");
    if (badgeKnights) badgeKnights.textContent = badgeText;
    const badgeLords = document.getElementById("user-badge-lords");
    if (badgeLords) badgeLords.textContent = badgeText;
}

async function logout() {
    try {
        await apiFetch("/auth/logout", { method: "POST" });
    } catch (_) { }
    currentUser = null;
    updateNavUI(null);
    showAlert("You have left the realm.");
    setTimeout(() => {
        window.location.href = "/login";
    }, 300);
}

window.coreInitPromise = (async () => {
    await loadDictionaries();
    await checkAuth();
})();

function formatNotif(n) {
    const p = n.payload || {};
    if (n.type === "house_ownership_req") return `${p.username} requested ownership approval for House ${p.house_name}`;
    if (n.type === "house_join_req") return `${p.username} wants to join House ${p.house_name}`;
    if (n.type === "duel_invite") return `${p.challenger} invited you to a ${p.discipline} duel`;
    if (n.type === "duel_result") {
        return p.won === false
            ? `You lost duel vs ${p.opponent} (${p.discipline}) - Earned: ${p.reward}`
            : `You won duel vs ${p.opponent} (${p.discipline}) - Earned: ${p.reward}`;
    }
    if (n.type === "tournament_result") {
        const isChampion = String(p.reward || "").includes("Champion");
        return isChampion
            ? `You won ${p.tournament} - Earned: ${p.reward}`
            : `You lost ${p.tournament} - Earned: ${p.reward}`;
    }
    return "New notification";
}

async function toggleInboxPopup(e) {
    e.stopPropagation();
    const popup = document.getElementById("inbox-popup");
    const list = document.getElementById("inbox-list");
    popup.classList.toggle("hidden");
    if (!popup.classList.contains("hidden")) {
        const items = await apiFetch("/notifications");
        list.innerHTML = items.length
            ? items.map(n => `<div class="inbox-item">${formatNotif(n)}</div>`).join("")
            : '<p class="muted" style="padding: 0.8rem;">No notifications.</p>';
    }
}

async function clearInbox() {
    await apiFetch("/notifications", { method: "DELETE" });
    document.getElementById("inbox-list").innerHTML = '<p class="muted" style="padding: 0.8rem;">No notifications.</p>';
}

document.addEventListener("click", (e) => {
    const w = document.getElementById("nav-inbox-wrapper");
    const p = document.getElementById("inbox-popup");
    if (w && p && !w.contains(e.target)) p.classList.add("hidden");
});