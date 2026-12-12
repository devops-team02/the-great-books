import { describe, it, expect, beforeEach, vi } from "vitest";
import { loadScripts } from "./helper.js";

describe("houses.js", () => {
    beforeEach(() => {
        document.body.innerHTML = `
      <div id="alert-box" class="hidden"></div>
      <span id="houses-count"></span>
      <button id="create-house-button" class="hidden"></button>
      <div id="houses-grid"></div>
      <div id="edit-house-modal" class="hidden">
        <form id="create-house-form">
          <input id="create-house-name" />
          <input id="create-house-motto" />
        </form>
      </div>
    `;
        document.getElementById("edit-house-modal").scrollIntoView = vi.fn();
        delete window.location;
        window.location = { href: "", reload: vi.fn() };

        globalThis.fetch = vi.fn((url, opts) => {
            if (url.endsWith("/api/me")) {
                return Promise.resolve({
                    ok: true,
                    status: 200,
                    json: () => Promise.resolve({ id: 1, role: "Noble", house_id: null, approvals: [] }),
                });
            }
            if (url.endsWith("/api/houses") && (!opts || opts.method !== "POST")) {
                return Promise.resolve({
                    ok: true,
                    status: 200,
                    json: () => Promise.resolve([
                        { id: 1, name: "Stark", motto: "Winter Is Coming", approved: true, owner_id: 2 },
                        { id: 2, name: "Bolton", motto: "Our Blades Are Sharp", approved: false, owner_id: 3 },
                    ]),
                });
            }
            if (url.endsWith("/api/houses") && opts?.method === "POST") {
                return Promise.resolve({
                    ok: true,
                    status: 201,
                    json: () => Promise.resolve({
                        message: "Created!",
                        house: { id: 5, name: "Martell", motto: "Unbowed Unbent", approved: false, owner_id: 1 },
                    }),
                });
            }
            return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ message: "Success" }) });
        });
    });

    it("renders houses list with join and approve actions", async () => {
        const ctx = loadScripts(["core.js", "houses.js"]);
        await ctx.window.coreInitPromise;

        ctx.renderHousesPage();

        expect(document.getElementById("houses-count").textContent).toBe("2 Great Houses");
        expect(document.getElementById("create-house-button").classList.contains("hidden")).toBe(false);
        const gridHtml = document.getElementById("houses-grid").innerHTML;
        expect(gridHtml).toContain("House Stark");
        expect(gridHtml).toContain("Send join request");
        expect(gridHtml).toContain("Approve house ownership");
    });

    it("validates and creates a new house", async () => {
        const ctx = loadScripts(["core.js", "houses.js"]);
        await ctx.window.coreInitPromise;

        ctx.openCreateHouseForm();
        expect(document.getElementById("edit-house-modal").classList.contains("hidden")).toBe(false);

        document.getElementById("create-house-name").value = "abc";
        document.getElementById("create-house-motto").value = "Valid Motto";
        await ctx.handleCreateHouse({ preventDefault: vi.fn() });
        expect(document.getElementById("alert-box").textContent).toContain("between 5 and 20");

        document.getElementById("create-house-name").value = "Martell";
        document.getElementById("create-house-motto").value = "Unbowed Unbent";
        await ctx.handleCreateHouse({ preventDefault: vi.fn() });

        expect(document.getElementById("houses-grid").innerHTML).toContain("House Martell");
        expect(document.getElementById("edit-house-modal").classList.contains("hidden")).toBe(true);
    });

    it("sends join request, approves house, and navigates to book filter", async () => {
        const ctx = loadScripts(["core.js", "houses.js"]);
        await ctx.window.coreInitPromise;

        ctx.filterHouseInBook("knights", 4);
        expect(window.location.href).toBe("/knights?house=4");

        await ctx.sendJoinRequest(3);
        expect(globalThis.fetch).toHaveBeenCalledWith("/api/houses/3/request", expect.objectContaining({ method: "POST" }));

        await ctx.sendApproval(4);
        expect(globalThis.fetch).toHaveBeenCalledWith("/api/houses/4/approval", expect.objectContaining({ method: "POST" }));
    });
});