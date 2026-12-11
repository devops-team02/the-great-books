function formatGearLabel(weapon, armor) {
    const clean = [weapon, armor].filter(v => v && v !== "None equipped");
    return clean.length ? clean.join(" • ") : "None equipped";
}

function renderTournamentMatchCard(label, k1, gear1, k2, gear2, discipline, winner) {
    return `
        <div style="background: rgba(255, 255, 255, 0.025); border: 1px solid rgba(212, 175, 55, 0.25); border-radius: 8px; padding: 0.7rem 0.9rem;">
            <div style="display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; flex-wrap: wrap; margin-bottom: 0.4rem;">
                <div>
                    <span class="muted" style="font-size: 0.8rem; margin-right: 0.4rem;">${label}</span>
                    <strong>${k1}</strong> vs <strong>${k2}</strong>
                    <span class="muted" style="font-size: 0.85rem;">(${discipline})</span>
                </div>
                <span style="font-size: 0.78rem; color: #d4af37; background: rgba(212, 175, 55, 0.12); border: 1px solid rgba(212, 175, 55, 0.35); padding: 0.15rem 0.5rem; border-radius: 4px;">
                    Winner: <b>${winner}</b>
                </span>
            </div>
            <div style="font-size: 0.84rem; color: var(--text-muted); display: flex; flex-direction: column; gap: 0.15rem;">
                <div><strong style="color: var(--text-main);">${k1}:</strong> ${gear1}</div>
                <div><strong style="color: var(--text-main);">${k2}:</strong> ${gear2}</div>
            </div>
        </div>
    `;
}

function openCreateTournamentModal() {
    const modal = document.getElementById("create-tournament-modal");
    if (modal) modal.classList.remove("hidden");
}

function closeCreateTournamentModal() {
    const modal = document.getElementById("create-tournament-modal");
    if (modal) modal.classList.add("hidden");
}

function handleTournamentModalBackdrop(e) {
    if (e.target && e.target.id === "create-tournament-modal") {
        closeCreateTournamentModal();
    }
}

function formatLocalDate(isoStr) {
    if (!isoStr) return "";
    const utcStr = isoStr.endsWith("Z") || isoStr.includes("+") ? isoStr : isoStr + "Z";
    return new Date(utcStr).toLocaleString("uk-UA", {
        year: "numeric",
        month: "2-digit",
        day: "2-digit",
        hour: "2-digit",
        minute: "2-digit"
    });
}

async function loadTournamentsList() {
    const grid = document.getElementById("tournaments-grid");
    if (!grid) return;

    const createBtn = document.getElementById("btn-open-create-tournament");
    if (createBtn && currentUser && currentUser.role.toLowerCase() === "noble") {
        createBtn.classList.remove("hidden");
    }

    try {
        const tournaments = await apiFetch("/tournaments");
        if (tournaments.length === 0) {
            grid.innerHTML = '<p class="muted">No active or upcoming tournaments right now.</p>';
            return;
        }

        grid.innerHTML = tournaments.map(t => {
            const houseName = t.lord ? t.lord.house_name : null;
            const bannerClass = getHouseBannerClass(houseName);
            const houseLabel = houseName ? "House " + houseName : "Great House";
            const hostName = t.lord ? t.lord.username : "Unknown Lord";
            const statusTag = t.is_ended ? "Finished" : (t.is_started ? "In Progress (Closed)" : "Open for Entry");
            return (
                '<div class="knight-card">' +
                '<div class="card-crest-bg ' + bannerClass + '">' +
                '<div class="crest-monogram">&#9876;</div>' +
                '<span class="card-role-tag">' + statusTag + '</span>' +
                '</div>' +
                '<div class="card-body">' +
                '<div class="card-house">' + houseLabel + '</div>' +
                '<div class="card-name">' + t.tournament_date + '</div>' +
                '<div class="card-motto">Hosted by Lord ' + hostName + '</div>' +
                '<div class="card-stats">' +
                '<div class="stats-visible" style="margin-bottom: 0.6rem;">' +
                '<span>Knights: <b>' + t.participants_count + ' / ' + t.max_participants + '</b></span>' +
                '</div>' +
                '<div class="muted" style="font-size: 0.8rem; margin-bottom: 0.6rem;">' +
                'Starts: ' + formatLocalDate(t.start_date) + '<br>' +
                'Ends: ' + formatLocalDate(t.end_date) +
                '</div>' +
                '<a href="/tournaments/' + t.id + '" class="btn-secondary" style="width: 100%;">View Tournament</a>' +
                '</div>' +
                '</div>' +
                '</div>'
            );
        }).join("");
    } catch (err) {
        showAlert(err.message, true);
    }
}

async function handleCreateTournament(e) {
    e.preventDefault();
    const btn = document.getElementById("btn-submit-tournament");
    if (btn) btn.disabled = true;

    const tournament_date = document.getElementById("tourn-date-label").value.trim();
    const max_participants = Number(document.getElementById("tourn-max-participants").value);
    const startRaw = document.getElementById("tourn-start-date").value;
    const endRaw = document.getElementById("tourn-end-date").value;

    if (!startRaw || !endRaw) {
        showAlert("Please select both start and end dates.", true);
        if (btn) btn.disabled = false;
        return;
    }

    const start_date = new Date(startRaw).toISOString();
    const end_date = new Date(endRaw).toISOString();

    try {
        const res = await apiFetch("/tournaments", {
            method: "POST",
            body: JSON.stringify({
                tournament_date,
                max_participants,
                start_date,
                end_date
            })
        });
        showAlert(res.message || "Tournament created!");
        closeCreateTournamentModal();
        document.getElementById("create-tournament-form").reset();
        await loadTournamentsList();
    } catch (err) {
        showAlert(err.message, true);
    } finally {
        if (btn) btn.disabled = false;
    }
}

async function loadTournamentDetail() {
    const participantsGrid = document.getElementById("participants-grid");
    if (!participantsGrid) return;

    const parts = window.location.pathname.split("/").filter(Boolean);
    const tournamentId = parts[parts.length - 1];

    try {
        const me = await apiFetch("/me");
        const t = await apiFetch("/tournaments/" + tournamentId);

        const houseName = t.lord ? t.lord.house_name : null;
        const houseLabel = houseName ? " (House " + houseName + ")" : "";
        const hostName = t.lord ? t.lord.username : "Unknown Lord";

        document.getElementById("detail-title").textContent = t.tournament_date;
        document.getElementById("detail-host").textContent = "Hosted by Lord " + hostName + houseLabel;
        document.getElementById("detail-count").textContent = t.participants_count + " / " + t.max_participants;

        const infoBanner = document.getElementById("detail-info-banner");
        if (infoBanner) {
            infoBanner.classList.remove("hidden");
            infoBanner.innerHTML =
                "<strong>Starts:</strong> " + formatLocalDate(t.start_date) +
                " &nbsp;|&nbsp; <strong>Ends:</strong> " + formatLocalDate(t.end_date) +
                (t.is_started ? " &nbsp;|&nbsp; <strong>Status:</strong> Tournament has started (registration closed)" : "");
        }

        const actionArea = document.getElementById("detail-action-area");
        const isKnight = currentUser && currentUser.role.toLowerCase() === "knight";
        const isFull = t.participants_count >= t.max_participants;

        if (actionArea) {
            if (t.is_joined) {
                actionArea.innerHTML = '<span class="role-badge">Registered</span>';
            } else if (isKnight && !t.is_started && !isFull) {
                actionArea.innerHTML =
                    '<form onsubmit="joinTournament(event, ' + t.id + ')" style="display:flex; gap:0.5rem; flex-wrap:wrap;">' +
                    '<select id="join-discipline" class="filter-select" required>' +
                    '<option value="" disabled selected>Select discipline...</option>' +
                    '<option value="joust">Joust</option>' +
                    '<option value="melee">Melee</option>' +
                    '<option value="archery">Archery</option>' +
                    '</select>' +
                    '<button type="submit" id="btn-join-tournament" class="btn-primary" style="margin-top:0;">Join Tournament</button>' +
                    '</form>';
            } else if (t.is_started) {
                actionArea.innerHTML = '<span class="muted">Registration Closed</span>';
            } else if (isFull) {
                actionArea.innerHTML = '<span class="muted">Tournament Full</span>';
            } else {
                actionArea.innerHTML = "";
            }
        }

        if (t.participants.length === 0) {
            participantsGrid.innerHTML = '<p class="muted">No knights have entered this tournament yet.</p>';
            return;
        }

        participantsGrid.innerHTML = t.participants.map(p => {
            const pHouse = p.house_name;
            const pBanner = getHouseBannerClass(pHouse);
            const pHouseLabel = p.is_white_knight
                ? "White Knight (Kingsguard)"
                : (pHouse ? "House " + pHouse : "Free Banner");
            const initials = getInitials(p.username);

            const avatarHtml = p.photo_url
                ? '<img src="' + p.photo_url + '" alt="" class="crest-monogram" style="object-fit: cover; padding: 0;" onerror="this.outerHTML=\'<div class=\\\'crest-monogram\\\'>' + initials + '</div>\'">'
                : '<div class="crest-monogram">' + initials + '</div>';

            return (
                '<div class="knight-card">' +
                '<div class="card-crest-bg ' + pBanner + '">' +
                avatarHtml +
                '<span class="card-role-tag">' + (p.is_white_knight ? "white knight" : "knight") + '</span>' +
                '</div>' +
                '<div class="card-body">' +
                '<div class="card-house">' + pHouseLabel + '</div>' +
                '<div class="card-name">' + p.username + '</div>' +
                '<div>Discipline: <b>' + (p.discipline || '') + '</b></div>' +
                '<div>Weapon: <b>' + (p.weapon || 'None equipped') + '</b></div>' +
                '<div>Armor: <b>' + (p.armor || 'None equipped') + '</b></div>' +
                '<div class="muted" style="font-size: 0.8rem;">Joined: ' + formatLocalDate(p.joined_at) + '</div>' +
                '</div>' +
                '</div>'
            );
        }).join("");
        const isFinished = t.duels && t.duels.length > 0;
        const duelControls = document.getElementById("duel-controls");
        if (me.id === t.lord.id && !isFinished && t.participants_count >= 2) {
            duelControls.innerHTML =
                '<button type="button" class="btn-primary" onclick="runTournamentRounds(' + t.id + ')">Start Tournament</button>';
        } else {
            duelControls.innerHTML = "";
        }

        const duelsList = document.getElementById("tournament-duels-list");
        if (isFinished) {
            const champion = t.duels[t.duels.length - 1].winner;
            const cardsHtml = t.duels.map((d, idx) => {
                const cGear = formatGearLabel(d.challenger_weapon ?? d.weapon, d.challenger_armor ?? d.armor);
                const oGear = formatGearLabel(d.opponent_weapon, d.opponent_armor);
                return renderTournamentMatchCard("Match " + (idx + 1), d.challenger, cGear, d.opponent, oGear, d.discipline, d.winner);
            }).join("");

            duelsList.innerHTML =
                '<p style="margin-bottom: 0.75rem; color: var(--gold);"><b>Champion: ' + champion + '</b></p>' +
                '<div style="display: flex; flex-direction: column; gap: 0.6rem;">' + cardsHtml + '</div>';
        } else {
            duelsList.innerHTML = '<p class="muted">Tournament has not started yet.</p>';
        }

    } catch (err) {
        showAlert(err.message, true);
        document.getElementById("detail-title").textContent = "Tournament Unavailable";
    }
}

async function joinTournament(e, tournamentId) {
    e.preventDefault();
    const btn = document.getElementById("btn-join-tournament");
    if (btn) btn.disabled = true;

    const discipline = document.getElementById("join-discipline").value;

    try {
        const res = await apiFetch("/tournaments/" + tournamentId + "/join", {
            method: "POST",
            body: JSON.stringify({ discipline })
        });
        showAlert(res.message || "You have entered the tournament!");
        await loadTournamentDetail();
    } catch (err) {
        showAlert(err.message, true);
        if (btn) btn.disabled = false;
    }
}

async function runTournamentRounds(tournamentId) {
    try {
        const res = await apiFetch("/tournaments/" + tournamentId + "/run", { method: "POST" });
        const listHtml = res.matches.map(m => {
            if (m.bye) {
                return '<div style="background: rgba(255, 255, 255, 0.02); border: 1px dashed rgba(212, 175, 55, 0.3); border-radius: 8px; padding: 0.55rem 0.9rem; font-size: 0.88rem;"><b>' + m.bye + '</b> passes to the next round automatically (bye)</div>';
            }
            const k1Gear = formatGearLabel(m.knight1_weapon ?? m.weapon, m.knight1_armor ?? m.armor);
            const k2Gear = formatGearLabel(m.knight2_weapon, m.knight2_armor);
            return renderTournamentMatchCard("Match " + m.match, m.knight1, k1Gear, m.knight2, k2Gear, m.discipline, m.winner);
        }).join("");

        showAlert("Tournament winner: " + res.winner + "!");
        document.getElementById("duel-controls").innerHTML = "";
        document.getElementById("tournament-duels-list").innerHTML =
            '<p style="margin-bottom: 0.75rem; color: var(--gold); font-size: 1.1rem;"><b>Champion: ' + res.winner + '</b></p>' +
            '<div style="display: flex; flex-direction: column; gap: 0.6rem;">' + listHtml + '</div>';
    } catch (err) {
        showAlert(err.message, true);
    }
}

document.addEventListener("DOMContentLoaded", async () => {
    if (window.coreInitPromise) await window.coreInitPromise;
    await loadTournamentsList();
    await loadTournamentDetail();
});