const ROMAN_TIERS = { 1: "I", 2: "II", 3: "III" };

const CATEGORY_THEME = {
    weapon: {
        label: "Weapon",
        icon: "⚔️",
        gradient: "linear-gradient(135deg, #3b1c1c 0%, #5e2727 100%)",
    },
    armor: {
        label: "Armor",
        icon: "🛡️",
        gradient: "linear-gradient(135deg, #1b2838 0%, #2c425c 100%)",
    },
};

let shopState = {
    is_knight: false,
    gold: 0,
    equipped_weapon: null,
    equipped_armor: null,
    items: [],
};
let activeCategory = "all";

function setShopFilter(category) {
    activeCategory = category;
    ["all", "weapon", "armor"].forEach((tab) => {
        document.getElementById(`tab-${tab}`)?.classList.toggle("active", tab === category);
    });
    renderShopGrid();
}

function updateShopHeader() {
    const setText = (id, value) => {
        const el = document.getElementById(id);
        if (el) el.textContent = value;
    };

    setText("shop-gold-amount", shopState.gold);
    setText("equipped-weapon-name", shopState.equipped_weapon || "None");
    setText("equipped-armor-name", shopState.equipped_armor || "None");

    if (window.currentUser) {
        setText("shop-role-badge", window.currentUser.role);
    }

    const banner = document.getElementById("shop-non-knight-banner");
    if (banner) {
        banner.classList.toggle("hidden", shopState.is_knight);
    }
    document.getElementById("shop-equipped-summary")?.classList.toggle("hidden", !shopState.is_knight);
}

function renderActionButtons(item) {
    if (!shopState.is_knight) {
        return `
            <button type="button" class="btn-secondary" disabled style="width: 100%; opacity: 0.5; cursor: not-allowed;">
                Knights Only (${item.base_price}g)
            </button>`;
    }

    if (!item.owned) {
        const canAfford = shopState.gold >= item.base_price;
        return `
            <button type="button"
                class="btn-primary"
                style="width: 100%; margin-top: 0; ${canAfford ? "" : "opacity: 0.45; cursor: not-allowed;"}"
                ${canAfford ? "" : "disabled"}
                onclick="postShopAction('/shop/buy', '${item.item_key}')">
                Buy (${item.base_price} Gold)
            </button>`;
    }

    const isMaxTier = item.tier >= item.max_tier;
    const canUpgrade = !isMaxTier && shopState.gold >= item.upgrade_cost;
    const nextRoman = ROMAN_TIERS[item.tier + 1] || item.tier + 1;
    const upgradeText = isMaxTier
        ? "Max Tier (III)"
        : `Upgrade → Tier ${nextRoman} (${item.upgrade_cost}g)`;

    const equipBtn = item.is_equipped
        ? `<button type="button" class="btn-secondary" disabled style="flex: 1; border-color: var(--gold); color: var(--gold); cursor: default;">✓ Equipped</button>`
        : `<button type="button" class="btn-secondary" style="flex: 1;" onclick="postShopAction('/shop/equip', '${item.item_key}')">Equip</button>`;

    return `
        <div style="display: flex; gap: 0.5rem; flex-wrap: wrap;">
            <button type="button"
                class="btn-primary"
                style="flex: 2; margin-top: 0; font-size: 0.88rem; ${canUpgrade ? "" : "opacity: 0.45; cursor: not-allowed;"}"
                ${canUpgrade ? "" : "disabled"}
                onclick="postShopAction('/shop/upgrade', '${item.item_key}')">
                ${upgradeText}
            </button>
            ${equipBtn}
        </div>`;
}

function renderItemCard(item) {
    const theme = CATEGORY_THEME[item.category] || CATEGORY_THEME.weapon;
    const romanTier = ROMAN_TIERS[item.tier] || item.tier;
    const activeBonus = item.owned ? item.stat_bonus * item.tier : item.stat_bonus;
    const statLabel = item.stat_field.charAt(0).toUpperCase() + item.stat_field.slice(1);

    let statusTag = item.category.toUpperCase();
    if (item.owned) {
        statusTag = `${item.is_equipped ? "EQUIPPED" : "OWNED"} • TIER ${romanTier}`;
    }

    const tierInfo = item.owned ? `Tier ${item.tier}/${item.max_tier}` : `+${item.stat_bonus}/tier`;
    const goldBorder = item.is_equipped ? "border-color: var(--gold);" : "";
    const goldTagStyle = item.is_equipped ? "border-color: var(--gold); color: var(--gold);" : "";

    return `
        <div class="knight-card" style="${goldBorder}">
            <div class="card-crest-bg" style="background: ${theme.gradient};">
                <div class="crest-monogram">${theme.icon}</div>
                <span class="card-role-tag" style="${goldTagStyle}">${statusTag}</span>
            </div>
            <div class="card-body">
                <span class="card-house">${theme.label}</span>
                <h3 class="card-name">${item.name}</h3>
                <p class="muted" style="font-size: 0.88rem; margin-bottom: 0.5rem;">${item.description}</p>
                <div class="card-stats">
                    <div class="stats-visible" style="margin-bottom: 0.75rem;">
                        <span>Bonus: <strong style="color: var(--gold);">+${activeBonus} ${statLabel}</strong></span>
                        <span>${tierInfo}</span>
                    </div>
                    ${renderActionButtons(item)}
                </div>
            </div>
        </div>`;
}

function renderShopGrid() {
    const grid = document.getElementById("shop-grid");
    if (!grid) return;

    const visibleItems = activeCategory === "all"
        ? shopState.items
        : shopState.items.filter((item) => item.category === activeCategory);

    if (!visibleItems.length) {
        grid.innerHTML = "<p class='muted'>No items available in this category.</p>";
        return;
    }

    grid.innerHTML = visibleItems.map(renderItemCard).join("");
}

async function loadShop() {
    try {
        shopState = await apiFetch("/shop");
        updateShopHeader();
        renderShopGrid();
    } catch (err) {
        showAlert(err.message, true);
    }
}

async function postShopAction(endpoint, itemKey) {
    try {
        const res = await apiFetch(endpoint, {
            method: "POST",
            body: JSON.stringify({ item_key: itemKey }),
        });
        showAlert(res.message || "Success!");
        await loadShop();
    } catch (err) {
        showAlert(err.message, true);
    }
}

document.addEventListener("DOMContentLoaded", async () => {
    if (window.coreInitPromise) await window.coreInitPromise;
    await loadShop();
});