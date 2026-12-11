let editSelectedPhotoFile = null;
let editRemoveExistingPhoto = false;
const DEFAULT_IMG = "/static/assets/image.png";

function formatGearLabel(weapon, armor) {
    const clean = [weapon, armor].filter(v => v && v !== "None equipped");
    return clean.length ? clean.join(" • ") : "None equipped";
}

function renderMatchCard(d, showTournament) {
    const isWin = d.result === "Win";
    const badgeBg = isWin ? "rgba(46, 204, 113, 0.16)" : "rgba(231, 76, 60, 0.16)";
    const badgeColor = isWin ? "#2ecc71" : "#ff7675";
    const borderColor = isWin ? "rgba(46, 204, 113, 0.35)" : "rgba(231, 76, 60, 0.35)";

    const myGear = formatGearLabel(d.my_weapon ?? d.weapon, d.my_armor ?? d.armor);
    const oppGear = formatGearLabel(d.opponent_weapon, d.opponent_armor);

    const tourneyBadge = showTournament && d.tournament_name
        ? `<span style="font-size: 0.78rem; color: #d4af37; background: rgba(212, 175, 55, 0.12); border: 1px solid rgba(212, 175, 55, 0.35); padding: 0.15rem 0.5rem; border-radius: 999px;">${d.tournament_name}</span>`
        : "";

    return `
        <div style="background: rgba(255, 255, 255, 0.025); border: 1px solid ${borderColor}; border-radius: 8px; padding: 0.75rem 0.9rem;">
            <div style="display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; flex-wrap: wrap; margin-bottom: 0.45rem;">
                <div style="display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap;">
                    <span style="background: ${badgeBg}; color: ${badgeColor}; font-weight: 700; font-size: 0.78rem; padding: 0.15rem 0.55rem; border-radius: 4px; text-transform: uppercase;">
                        ${d.result}
                    </span>
                    <span>vs <strong>${d.opponent}</strong></span>
                    <span class="muted" style="font-size: 0.85rem;">(${d.discipline})</span>
                </div>
                ${tourneyBadge}
            </div>
            <div style="font-size: 0.84rem; color: var(--text-muted); display: flex; flex-direction: column; gap: 0.2rem;">
                <div><strong style="color: var(--text-main);">You:</strong> ${myGear}</div>
                <div><strong style="color: var(--text-main);">${d.opponent}:</strong> ${oppGear}</div>
            </div>
        </div>
    `;
}

async function loadProfile() {
    const profUsername = document.getElementById("prof-username");
    if (!profUsername) return;

    if (!currentUser) {
        window.location.href = "/login";
        return;
    }
    try {
        const me = await apiFetch("/me");
        currentUser = me;

        const houseObj = housesMap[me.house_id];
        const houseName = houseObj ? houseObj.name : null;

        const profBanner = document.getElementById("prof-banner");
        if (profBanner) {
            profBanner.className = "profile-banner";
            profBanner.style.cssText = getHouseBannerStyle(me.house_id);
        }

        const profMonogram = document.getElementById("prof-monogram");
        if (profMonogram) {
            if (me.photo_url) {
                profMonogram.innerHTML = `<img src="/${me.photo_url}" alt="${me.username}" class="monogram-avatar">`;
            } else {
                profMonogram.textContent = getInitials(me.username);
            }
        }
        profUsername.textContent = me.username;
        const profRole = document.getElementById("prof-role");
        if (profRole) profRole.textContent = me.is_white_knight ? "White Knight (Kingsguard)" : me.role;

        const roleLower = (me.role || "").toLowerCase();
        const isKnight = roleLower === "knight";
        const isNoble = roleLower === "noble";
        const isCommonfolk = roleLower === "commonfolk";

        const profHouse = document.getElementById("prof-house");
        if (profHouse) {
            if (me.is_white_knight) {
                profHouse.textContent = "Kingsguard (Sworn to no Great House)";
            } else if (houseName) {
                profHouse.textContent = "House " + houseName;
            } else if (isNoble) {
                profHouse.textContent = "Unaligned Noble";
            } else if (isKnight) {
                profHouse.textContent = "Free Rider";
            } else {
                profHouse.textContent = "Commonfolk";
            }
        }

        const profMotto = document.getElementById("prof-motto");
        if (profMotto) {
            if (isCommonfolk) {
                profMotto.classList.add("hidden");
            } else {
                profMotto.classList.remove("hidden");
                profMotto.textContent = houseName && houseObj.motto;
            }
        }

        const statsSection = document.querySelector(".profile-stats");
        if (statsSection) {
            statsSection.classList.toggle("hidden", !isKnight);
        }

        if (isKnight) {
            const str = me.stats.strength || 0;
            const def = me.stats.defense || 0;
            const end = me.stats.endurance || 0;

            const statStr = document.getElementById("stat-str");
            if (statStr) statStr.textContent = str;
            const statDef = document.getElementById("stat-def");
            if (statDef) statDef.textContent = def;
            const statEnd = document.getElementById("stat-end");
            if (statEnd) statEnd.textContent = end;

            const barStr = document.getElementById("bar-str");
            if (barStr) barStr.style.width = Math.min(100, str * 5) + "%";
            const barDef = document.getElementById("bar-def");
            if (barDef) barDef.style.width = Math.min(100, def * 5) + "%";
            const barEnd = document.getElementById("bar-end");
            if (barEnd) barEnd.style.width = Math.min(100, end * 5) + "%";
        }

        const duelsSection = document.getElementById("duels-section");
        if (duelsSection) {
            duelsSection.classList.toggle("hidden", !isKnight);
        }

        const tournHistorySection = document.getElementById("tournaments-history-section");
        if (tournHistorySection) {
            tournHistorySection.classList.toggle("hidden", !isKnight);
        }

        const gossipSection = document.getElementById("gossip-section");
        if (gossipSection) {
            gossipSection.classList.toggle("hidden", !isKnight);
        }

        const pill = document.getElementById("gossip-status-pill");
        const desc = document.getElementById("gossip-desc");
        const controls = document.getElementById("gossip-key-controls");
        const keyInput = document.getElementById("gossip-key-input");
        const nextTimeEl = document.getElementById("gossip-next-time");

        if (isKnight && pill && desc) {
            if (controls) controls.classList.remove("hidden");
            if (keyInput) keyInput.value = me.gossip_key || "";

            if (!me.gossip_key) {
                pill.textContent = "No Key Yet";
                desc.textContent = "Click 'Update Key' to generate your first daily Gossip key.";
            } else if (me.gossip_target_id) {
                pill.textContent = "Used Today";
                desc.textContent = "You have already used today's key to reveal a rival knight's stats.";
            } else {
                pill.textContent = "Key Active";
                desc.textContent = "Copy your key and use it in the Book of Knights to reveal 1 rival knight's stats.";
            }

            if (nextTimeEl) {
                if (me.next_key) {
                    const nextDate = new Date(me.next_key + "Z");
                    nextTimeEl.textContent = "Next key update available after: " + nextDate.toLocaleString();
                } else {
                    nextTimeEl.textContent = "Key update is available now.";
                }
            }
        }

        const allDuels = me.duels || [];
        const regularDuels = allDuels.filter(d => !d.tournament_id);
        const tournamentDuels = allDuels.filter(d => d.tournament_id);

        const regWins = regularDuels.filter(d => d.result === "Win").length;
        const regLosses = regularDuels.filter(d => d.result !== "Win").length;
        document.getElementById("prof-record").textContent = `${regWins}W / ${regLosses}L`;

        const tournWins = tournamentDuels.filter(d => d.result === "Win").length;
        const tournLosses = tournamentDuels.filter(d => d.result !== "Win").length;
        const tournRecordEl = document.getElementById("prof-tourn-record");
        if (tournRecordEl) {
            tournRecordEl.textContent = `${tournWins}W / ${tournLosses}L`;
        }

        const duelsBox = document.getElementById("prof-duels");
        duelsBox.innerHTML = regularDuels.length
            ? regularDuels.slice().reverse().map(d => renderMatchCard(d, false)).join("")
            : "<p class='muted'>No 1v1 duels yet.</p>";

        const tournDuelsBox = document.getElementById("prof-tournament-duels");
        if (tournDuelsBox) {
            tournDuelsBox.innerHTML = tournamentDuels.length
                ? tournamentDuels.slice().reverse().map(d => renderMatchCard(d, true)).join("")
                : "<p class='muted'>No tournament matches yet.</p>";
        }
    } catch (err) {
        showAlert(err.message, true);
    }
}

function handleEditPhotoDragOver(e) {
    e.preventDefault();
    const zone = document.getElementById("edit-photo-dropzone");
    if (zone) {
        zone.style.borderColor = "#d4af37";
        zone.style.background = "rgba(212, 175, 55, 0.08)";
    }
}

function handleEditPhotoDragLeave(e) {
    e.preventDefault();
    const zone = document.getElementById("edit-photo-dropzone");
    if (zone) {
        zone.style.borderColor = "rgba(212, 175, 55, 0.45)";
        zone.style.background = "rgba(255, 255, 255, 0.02)";
    }
}

function handleEditPhotoDrop(e) {
    e.preventDefault();
    handleEditPhotoDragLeave(e);
    const files = e.dataTransfer?.files;
    if (files && files.length > 0) {
        processEditSelectedPhoto(files[0]);
    }
}

function handleEditPhotoSelect(e) {
    const file = e.target.files?.[0];
    if (file) {
        processEditSelectedPhoto(file);
    }
}

function processEditSelectedPhoto(file) {
    const allowedTypes = ["image/jpeg", "image/png", "image/webp"];
    if (!allowedTypes.includes(file.type)) {
        showAlert("Invalid format. Please choose PNG, JPG, or WEBP.", true);
        return;
    }
    if (file.size > 5 * 1024 * 1024) {
        showAlert("Image is too large. Maximum size is 5 MB.", true);
        return;
    }

    editSelectedPhotoFile = file;
    editRemoveExistingPhoto = false;

    const reader = new FileReader();
    reader.onload = (ev) => {
        const previewImg = document.getElementById("edit-photo-preview-img");
        const fileNameEl = document.getElementById("edit-photo-file-name");
        const placeholder = document.getElementById("edit-photo-placeholder");
        const previewWrap = document.getElementById("edit-photo-preview-wrap");

        if (previewImg) previewImg.src = ev.target.result;
        if (fileNameEl) fileNameEl.textContent = file.name;
        if (placeholder) {
            placeholder.classList.add("hidden");
            placeholder.style.display = "none";
        }
        if (previewWrap) {
            previewWrap.classList.remove("hidden");
            previewWrap.style.display = "flex";
        }
    };
    reader.readAsDataURL(file);
}

function clearEditSelectedPhoto(e) {
    if (e) e.stopPropagation();
    editSelectedPhotoFile = null;
    editRemoveExistingPhoto = true;

    const input = document.getElementById("edit-photo");
    const previewImg = document.getElementById("edit-photo-preview-img");
    const fileNameEl = document.getElementById("edit-photo-file-name");
    const placeholder = document.getElementById("edit-photo-placeholder");
    const previewWrap = document.getElementById("edit-photo-preview-wrap");

    if (input) input.value = "";
    if (previewImg) previewImg.src = DEFAULT_IMG;
    if (fileNameEl) fileNameEl.textContent = "Default portrait";
    if (placeholder) {
        placeholder.classList.add("hidden");
        placeholder.style.display = "none";
    }
    if (previewWrap) {
        previewWrap.classList.remove("hidden");
        previewWrap.style.display = "flex";
    }
}

function openEditProfileModal() {
    if (!currentUser) return;
    editSelectedPhotoFile = null;
    editRemoveExistingPhoto = false;

    const modal = document.getElementById("edit-profile-modal");
    const usernameInput = document.getElementById("edit-username");
    const houseSelect = document.getElementById("edit-house");
    const curPassInput = document.getElementById("edit-current-password");
    const newPassInput = document.getElementById("edit-new-password");
    const photoInput = document.getElementById("edit-photo");
    const previewImg = document.getElementById("edit-photo-preview-img");
    const fileNameEl = document.getElementById("edit-photo-file-name");
    const placeholder = document.getElementById("edit-photo-placeholder");
    const previewWrap = document.getElementById("edit-photo-preview-wrap");
    const houseLabel = document.getElementById("edit-house-label");
    if (houseLabel) {
        if (currentUser && currentUser.role && currentUser.role.toLowerCase() === "noble") {
            houseLabel.classList.remove("hidden");
        } else {
            houseLabel.classList.add("hidden");
        }
    }

    if (usernameInput) usernameInput.value = currentUser.username || "";
    if (curPassInput) curPassInput.value = "";
    if (newPassInput) newPassInput.value = "";
    if (photoInput) photoInput.value = "";

    if (currentUser.photo_url) {
        if (previewImg) {
            previewImg.onerror = () => { previewImg.src = DEFAULT_IMG; };
            previewImg.src = `${currentUser.photo_url}`;
        }
        if (fileNameEl) fileNameEl.textContent = "Current portrait";
    } else {
        if (previewImg) previewImg.src = DEFAULT_IMG;
        if (fileNameEl) fileNameEl.textContent = "Default portrait";
    }
    if (placeholder) {
        placeholder.classList.add("hidden");
        placeholder.style.display = "none";
    }
    if (previewWrap) {
        previewWrap.classList.remove("hidden");
        previewWrap.style.display = "flex";
    }

    if (houseSelect) {
        houseSelect.innerHTML = '<option value="">None (Unaligned Noble)</option>';
        Object.values(housesMap).forEach(h => {
            const opt = document.createElement("option");
            opt.value = h.id;
            opt.textContent = "House " + h.name;
            houseSelect.appendChild(opt);
        });
        houseSelect.value = currentUser.house_id ? String(currentUser.house_id) : "";
    }

    if (modal) modal.classList.remove("hidden");
}

function closeEditProfileModal() {
    const modal = document.getElementById("edit-profile-modal");
    if (modal) modal.classList.add("hidden");
}

function handleModalBackdropClick(e) {
    if (e.target && e.target.id === "edit-profile-modal") {
        closeEditProfileModal();
    }
}

async function saveProfileChanges(e) {
    e.preventDefault();
    const btn = document.getElementById("btn-save-profile");
    if (btn) btn.disabled = true;

    const username = document.getElementById("edit-username").value.trim();
    const houseRaw = document.getElementById("edit-house").value;
    const current_password = document.getElementById("edit-current-password").value;
    const new_password = document.getElementById("edit-new-password").value;

    const formData = new FormData();
    formData.append("username", username);

    const isLord = currentUser && currentUser.role && currentUser.role.toLowerCase() === "noble";
    if (isLord) {
        formData.append("house_id", houseRaw);
    }

    if (editSelectedPhotoFile) {
        formData.append("photo", editSelectedPhotoFile);
    } else if (editRemoveExistingPhoto) {
        formData.append("remove_photo", "1");
    }
    if (new_password) {
        formData.append("current_password", current_password);
        formData.append("new_password", new_password);
    }

    try {
        if (username.length < 5 || username.length > 20) {
            showAlert("Username must be between 5 and 20 characters long.", true);
            return;
        }
        if (new_password && (new_password.length < 8 || new_password.length > 20)) {
            showAlert("New password must be between 8 and 20 characters long.", true);
            return;
        }
        const res = await apiFetch("/me", {
            method: "PATCH",
            body: formData
        });
        showAlert(res.message || "Profile updated");
        closeEditProfileModal();
        await loadProfile();
        updateNavUI(currentUser);
    } catch (err) {
        showAlert(err.message, true);
    } finally {
        if (btn) btn.disabled = false;
    }
}

async function updateGossipKey() {
    const btn = document.getElementById("btn-update-key");
    if (btn) btn.disabled = true;

    try {
        const res = await apiFetch("/me/gossip-key", { method: "POST" });
        showAlert(res.message || "Gossip key updated");
        await loadProfile();
    } catch (err) {
        showAlert(err.message, true);
    } finally {
        if (btn) btn.disabled = false;
    }
}

function copyGossipKey() {
    const keyInput = document.getElementById("gossip-key-input");
    if (!keyInput || !keyInput.value) {
        return showAlert("Generate a gossip key first.", true);
    }

    if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(keyInput.value)
            .then(() => showAlert("Gossip key copied to clipboard!"))
            .catch(() => fallbackCopy(keyInput));
    } else {
        fallbackCopy(keyInput);
    }
}

function fallbackCopy(inputEl) {
    inputEl.select();
    inputEl.setSelectionRange(0, 99999);
    try {
        document.execCommand("copy");
        showAlert("Gossip key copied to clipboard!");
    } catch (_) {
        showAlert("Could not copy key. Please copy it manually.", true);
    }
}

document.addEventListener("DOMContentLoaded", async () => {
    if (window.coreInitPromise) await window.coreInitPromise;
    await loadProfile();
});