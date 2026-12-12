import { describe, it, expect, beforeEach, vi } from "vitest";
import { loadScripts } from "./helper.js";

describe("house.js", () => {
    beforeEach(() => {
        document.body.innerHTML = `
      <div id="alert-box" class="hidden"></div>
      <h1 id="house-name"></h1>
      <p id="house-motto"></p>
      <button id="btn-leave-house"></button>
      <button id="btn-delete-house" class="hidden"></button>
      <span id="members-count"></span>
      <div id="house-members-list"></div>
      <p id="no-members-msg" class="hidden"></p>
      <button id="tab-btn-members" class="active"></button>
      <button id="tab-btn-applications"></button>
      <div id="tab-members"></div>
      <div id="tab-applications" class="hidden"></div>
      <span id="applications-count"></span>
      <div id="house-applications-list"></div>
      <p id="no-applications-msg" class="hidden"></p>
      <div id="ban-modal" class="hidden"><span id="ban-target-name"></span><button id="btn-confirm-ban"></button></div>
      <div id="kick-modal" class="hidden"><span id="kick-target-name"></span><button id="btn-confirm-kick"></button></div>
      <div id="leave-house-modal" class="hidden"><span id="leave-house-target-name"></span><button id="btn-confirm-leave"></button></div>
      <div id="delete-house-modal" class="hidden"><span id="delete-house-target-name"></span><button id="btn-confirm-delete"></button></div>
      <div id="edit-house-modal" class="hidden">
        <input id="edit-name" />
        <input id="edit-motto" />
        <button id="btn-save-house"></button>
      </div>
    `;
        delete window.location;
        window.location = { href: "" };

        globalThis.fetch = vi.fn((url) => {
            if (url.endsWith("/api/me")) {
                return Promise.resolve({
                    ok: true,
                    status: 200,
                    json: () => Promise.resolve({ id: 1, username: "ned", role: "Noble", house_id: 10 }),
                });
            }
            if (url.endsWith("/api/house")) {
                return Promise.resolve({
                    ok: true,
                    status: 200,
                    json: () => Promise.resolve({ id: 10, name: "Stark", motto: "Winter Is Coming", owner_id: 1 }),
                });
            }
            if (url.endsWith("/api/houses/10/members")) {
                return Promise.resolve({
                    ok: true,
                    status: 200,
                    json: () => Promise.resolve([
                        { id: 1, username: "ned", role: "Noble" },
                        { id: 2, username: "jon", role: "Knight", stats: { strength: 12, defense: 10, endurance: 11 } },
                    ]),
                });
            }
            if (url.endsWith("/api/houses/10/requests")) {
                return Promise.resolve({
                    ok: true,
                    status: 200,
                    json: () => Promise.resolve([
                        { id: 5, username: "arya", role: "Knight", stats: { strength: 9, defense: 8, endurance: 14 } },
                    ]),
                });
            }
            return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ message: "OK" }) });
        });
    });

    it("loads house, members, and applications for noble owner", async () => {
        const ctx = loadScripts(["core.js", "house.js"]);
        await ctx.window.coreInitPromise;
        await ctx.loadHouse();

        expect(document.getElementById("house-name").textContent).toBe("House Stark");
        expect(document.getElementById("members-count").textContent).toBe("2");
        expect(document.getElementById("applications-count").textContent).toBe("1");
        expect(document.getElementById("btn-leave-house").classList.contains("hidden")).toBe(true);
        expect(document.getElementById("btn-delete-house").classList.contains("hidden")).toBe(false);
    });

    it("switches tabs, manages ban/kick modals, edits house, and handles applications", async () => {
        const ctx = loadScripts(["core.js", "house.js"]);
        await ctx.window.coreInitPromise;
        await ctx.loadHouse();

        ctx.switchHouseTab("applications");
        expect(document.getElementById("tab-members").classList.contains("hidden")).toBe(true);
        expect(document.getElementById("tab-applications").classList.contains("hidden")).toBe(false);

        ctx.openBanModal(2, "jon");
        expect(document.getElementById("ban-modal").classList.contains("hidden")).toBe(false);
        await ctx.confirmBanMember();
        expect(globalThis.fetch).toHaveBeenCalledWith("/api/nightwatch/2", expect.any(Object));

        ctx.openKickModal(3, "robb");
        await ctx.confirmKickMember();
        expect(globalThis.fetch).toHaveBeenCalledWith("/api/houses/10/kick/3", expect.any(Object));

        ctx.openEditHouseModal();
        document.getElementById("edit-name").value = "abc";
        await ctx.saveHouseChanges({ preventDefault: vi.fn() });
        expect(document.getElementById("alert-box").textContent).toContain("between 5 and 20");

        document.getElementById("edit-name").value = "Targaryen";
        document.getElementById("edit-motto").value = "Fire and Blood";
        await ctx.saveHouseChanges({ preventDefault: vi.fn() });
        expect(globalThis.fetch).toHaveBeenCalledWith("/api/houses/10", expect.objectContaining({ method: "PATCH" }));

        await ctx.handleApplicationAction(5, "accept");
        await ctx.handleApplicationAction(5, "reject");
        await ctx.handleApplicationAction(5, "imposter");
        expect(globalThis.fetch).toHaveBeenCalledWith("/api/requests/5/imposter", expect.any(Object));
    });

    it("handles leaving and deleting house with redirect", async () => {
        vi.useFakeTimers();
        const ctx = loadScripts(["core.js", "house.js"]);
        await ctx.window.coreInitPromise;
        await ctx.loadHouse();

        ctx.leaveHouse();
        expect(document.getElementById("leave-house-modal").classList.contains("hidden")).toBe(false);
        await ctx.confirmLeaveHouse();
        vi.runAllTimers();
        expect(window.location.href).toBe("/houses");

        window.location.href = "";
        ctx.openDeleteHouseModal();
        ctx.confirmDeleteHouse();
        await Promise.resolve();
        vi.runAllTimers();
        expect(globalThis.fetch).toHaveBeenCalledWith("/api/house", expect.objectContaining({ method: "DELETE" }));
        vi.useRealTimers();
    });
});