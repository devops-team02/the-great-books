import { describe, it, expect, beforeEach, vi } from "vitest";
import { loadScripts } from "./helper.js";

const SAMPLE_SHOP = {
    is_knight: true,
    gold: 250,
    equipped_weapon: "Longclaw",
    equipped_armor: null,
    items: [
        {
            item_key: "sword_1",
            name: "Longclaw",
            category: "weapon",
            description: "Valyrian steel",
            base_price: 200,
            upgrade_cost: 150,
            stat_field: "strength",
            stat_bonus: 3,
            owned: true,
            tier: 1,
            max_tier: 3,
            is_equipped: true,
        },
        {
            item_key: "plate_1",
            name: "Kingsguard Plate",
            category: "armor",
            description: "Heavy steel",
            base_price: 300,
            upgrade_cost: 200,
            stat_field: "defense",
            stat_bonus: 4,
            owned: false,
            tier: 0,
            max_tier: 3,
            is_equipped: false,
        },
    ],
};

describe("shop.js", () => {
    beforeEach(() => {
        document.body.innerHTML = `
      <div id="alert-box" class="hidden"></div>
      <span id="shop-gold-amount"></span>
      <span id="equipped-weapon-name"></span>
      <span id="equipped-armor-name"></span>
      <span id="shop-role-badge"></span>
      <div id="shop-non-knight-banner"></div>
      <div id="shop-equipped-summary" class="hidden"></div>
      <button id="tab-all" class="active"></button>
      <button id="tab-weapon"></button>
      <button id="tab-armor"></button>
      <div id="shop-grid"></div>
    `;
        globalThis.fetch = vi.fn(() =>
            Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(SAMPLE_SHOP) })
        );
    });

    it("loads shop state, updates header, and filters items by category", async () => {
        const ctx = loadScripts(["core.js", "shop.js"]);
        await ctx.window.coreInitPromise;

        await ctx.loadShop();

        expect(document.getElementById("shop-gold-amount").textContent).toBe("250");
        expect(document.getElementById("equipped-weapon-name").textContent).toBe("Longclaw");
        expect(document.getElementById("equipped-armor-name").textContent).toBe("None");
        expect(document.getElementById("shop-non-knight-banner").classList.contains("hidden")).toBe(true);
        expect(document.getElementById("shop-grid").innerHTML).toContain("Upgrade → Tier II (150g)");
        expect(document.getElementById("shop-grid").innerHTML).toContain("Buy (300 Gold)");

        ctx.setShopFilter("armor");
        expect(document.getElementById("tab-armor").classList.contains("active")).toBe(true);
        expect(document.getElementById("shop-grid").innerHTML).not.toContain("Longclaw");
        expect(document.getElementById("shop-grid").innerHTML).toContain("Kingsguard Plate");
    });

    it("executes shop actions and handles non-knight view", async () => {
        const ctx = loadScripts(["core.js", "shop.js"]);
        await ctx.window.coreInitPromise;

        globalThis.fetch
            .mockResolvedValueOnce({
                ok: true,
                status: 200,
                json: () => Promise.resolve({ message: "Upgraded!" }),
            })
            .mockResolvedValueOnce({
                ok: true,
                status: 200,
                json: () => Promise.resolve({ ...SAMPLE_SHOP, is_knight: false }),
            });

        await ctx.postShopAction("/shop/upgrade", "sword_1");
        expect(document.getElementById("alert-box").textContent).toContain("Upgraded!");
        expect(document.getElementById("shop-grid").innerHTML).toContain("Knights Only");
    });
});