import { describe, it, expect, beforeEach, vi } from "vitest";
import { loadScripts } from "./helper.js";

describe("profile.js", () => {
  beforeEach(() => {
    document.body.innerHTML = `
      <div id="alert-box" class="hidden"></div>
      <div id="prof-banner"></div>
      <div id="prof-monogram"></div>
      <h2 id="prof-username"></h2>
      <span id="prof-role"></span>
      <span id="prof-house"></span>
      <p id="prof-motto"></p>
      <div class="profile-stats">
        <span id="stat-str"></span><div id="bar-str"></div>
        <span id="stat-def"></span><div id="bar-def"></div>
        <span id="stat-end"></span><div id="bar-end"></div>
      </div>
      <div id="duels-section"></div>
      <div id="tournaments-history-section"></div>
      <div id="gossip-section">
        <span id="gossip-status-pill"></span>
        <p id="gossip-desc"></p>
        <div id="gossip-key-controls" class="hidden"></div>
        <input id="gossip-key-input" />
        <span id="gossip-next-time"></span>
      </div>
      <span id="prof-record"></span>
      <span id="prof-tourn-record"></span>
      <div id="prof-duels"></div>
      <div id="prof-tournament-duels"></div>
      <div id="edit-profile-modal" class="hidden">
        <input id="edit-username" />
        <label id="edit-house-label"><select id="edit-house"></select></label>
        <input id="edit-current-password" />
        <input id="edit-new-password" />
        <input id="edit-photo" type="file" />
        <img id="edit-photo-preview-img" />
        <span id="edit-photo-file-name"></span>
        <div id="edit-photo-placeholder"></div>
        <div id="edit-photo-preview-wrap" class="hidden"></div>
        <button id="btn-save-profile"></button>
      </div>
      <button id="btn-update-key"></button>
    `;
    delete window.location;
    window.location = { href: "", search: "" };

    const mePayload = {
      id: 1,
      username: "brienne",
      role: "Knight",
      house_id: 5,
      is_white_knight: false,
      photo_url: null,
      stats: { strength: 16, defense: 14, endurance: 12 },
      gossip_key: "abc12345",
      gossip_target_id: null,
      next_key: null,
      duels: [
        { result: "Win", opponent: "Jaime", discipline: "melee", weapon: "Longsword", armor: "Plate" }
      ]
    };

    globalThis.fetch = vi.fn((url) => {
      if (url === "/api/roles") return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve([]) });
      if (url === "/api/houses") {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: () => Promise.resolve([{ id: 5, name: "Tarth", motto: "Sapphire Isle" }])
        });
      }
      if (url === "/api/me") return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(mePayload) });
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ message: "Updated" }) });
    });
  });

  it("loads knight profile stats, gossip status, and duel record", async () => {
    const ctx = loadScripts(["core.js", "profile.js"]);
    await ctx.window.coreInitPromise;
    await ctx.loadProfile();

    expect(document.getElementById("prof-username").textContent).toBe("brienne");
    expect(document.getElementById("prof-house").textContent).toBe("House Tarth");
    expect(document.getElementById("stat-str").textContent).toBe("16");
    expect(document.getElementById("bar-str").style.width).toBe("80%");
    expect(document.getElementById("gossip-status-pill").textContent).toBe("Key Active");
    expect(document.getElementById("prof-record").textContent).toBe("1W / 0L");
    expect(document.getElementById("prof-duels").innerHTML).toContain("Jaime");
  });

  it("opens edit modal, validates username, and saves changes", async () => {
    const ctx = loadScripts(["core.js", "profile.js"]);
    await ctx.window.coreInitPromise;
    await ctx.loadProfile();

    ctx.openEditProfileModal();
    expect(document.getElementById("edit-profile-modal").classList.contains("hidden")).toBe(false);
    expect(document.getElementById("edit-house-label").classList.contains("hidden")).toBe(true);

    document.getElementById("edit-username").value = "bad";
    await ctx.saveProfileChanges({ preventDefault: vi.fn() });
    expect(document.getElementById("alert-box").textContent).toContain("between 5 and 20");

    document.getElementById("edit-username").value = "brienne_tarth";
    await ctx.saveProfileChanges({ preventDefault: vi.fn() });
    expect(document.getElementById("edit-profile-modal").classList.contains("hidden")).toBe(true);
  });

  it("updates gossip key via API", async () => {
    const ctx = loadScripts(["core.js", "profile.js"]);
    await ctx.window.coreInitPromise;
    await ctx.loadProfile();

    globalThis.fetch.mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: () => Promise.resolve({ message: "Gossip key updated" })
    });
    await ctx.updateGossipKey();
    expect(document.getElementById("alert-box").textContent).toBe("Gossip key updated");
  });
});