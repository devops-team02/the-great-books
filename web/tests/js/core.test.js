import { describe, it, expect, beforeEach, vi } from "vitest";
import { loadScripts } from "./helper.js";

function mockJsonResponse(data, ok = true, status = 200) {
  return Promise.resolve({
    ok,
    status,
    json: () => Promise.resolve(data)
  });
}

describe("core.js", () => {
  beforeEach(() => {
    document.body.innerHTML = `
      <div id="alert-box" class="hidden"></div>
      <select id="reg-role"></select>
      <select id="filter-knights"></select>
      <select id="filter-lords"></select>
      <div id="nav-inbox-wrapper" class="hidden"></div>
      <a id="nav-profile" class="hidden"></a>
      <a id="nav-logout" class="hidden"></a>
      <a id="nav-auth"></a>
      <a id="nav-house" class="hidden"></a>
      <span id="user-badge-knights"></span>
      <div id="inbox-popup" class="hidden"></div>
      <div id="inbox-list"></div>
    `;
    delete window.location;
    window.location = { href: "", search: "" };
    globalThis.fetch = vi.fn((url) => {
      if (url === "/api/roles") return mockJsonResponse([{ id: 1, role_name: "knight" }]);
      if (url === "/api/houses") return mockJsonResponse([{ id: 10, name: "Stark", motto: "Winter Is Coming" }]);
      if (url === "/api/me") return mockJsonResponse({ error: "Unauthorized" }, false, 401);
      return mockJsonResponse({});
    });
  });

  it("formats initials and house banner styles", async () => {
    const ctx = loadScripts(["core.js"]);
    await ctx.window.coreInitPromise;

    expect(ctx.getInitials("")).toBe("?");
    expect(ctx.getInitials("ned")).toBe("NE");
    expect(ctx.getInitials("Eddard Stark")).toBe("ES");
    expect(ctx.getHouseBannerStyle(null)).toContain("#1f242d");
    expect(ctx.getHouseBannerStyle(10)).toContain("hsl(");
  });

  it("apiFetch sends JSON or FormData and throws on error", async () => {
    const ctx = loadScripts(["core.js"]);
    await ctx.window.coreInitPromise;

    globalThis.fetch.mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: () => Promise.resolve({ ok: true })
    });
    const res = await ctx.apiFetch("/test", { method: "POST", body: JSON.stringify({ a: 1 }) });
    expect(res).toEqual({ ok: true });
    expect(globalThis.fetch.mock.calls.at(-1)[1].headers["Content-Type"]).toBe("application/json");

    globalThis.fetch.mockResolvedValueOnce({
      ok: false,
      status: 400,
      json: () => Promise.resolve({ error: "Bad input" })
    });
    await expect(ctx.apiFetch("/fail")).rejects.toThrow("Bad input");
  });

  it("populates dictionaries and updates navigation UI for logged-in user", async () => {
    const ctx = loadScripts(["core.js"]);
    await ctx.window.coreInitPromise;

    expect(document.getElementById("reg-role").innerHTML).toContain("KNIGHT");
    expect(document.getElementById("filter-knights").innerHTML).toContain("House Stark");

    ctx.updateNavUI({ username: "jon", role: "Knight", house_id: 10 });
    expect(document.getElementById("nav-profile").classList.contains("hidden")).toBe(false);
    expect(document.getElementById("nav-auth").classList.contains("hidden")).toBe(true);
    expect(document.getElementById("nav-house").classList.contains("hidden")).toBe(false);
    expect(document.getElementById("user-badge-knights").textContent).toBe("jon • Knight (House Stark)");
  });

  it("formats notifications and toggles/clears inbox popup", async () => {
    const ctx = loadScripts(["core.js"]);
    await ctx.window.coreInitPromise;

    expect(ctx.formatNotif({ type: "duel_invite", payload: { challenger: "Jaime", discipline: "melee" } }))
      .toContain("Jaime invited you");
    expect(ctx.formatNotif({ type: "duel_result", payload: { won: false, opponent: "Gregor", discipline: "joust" } }))
      .toContain("You lost duel");

    globalThis.fetch.mockImplementationOnce(() =>
      mockJsonResponse([{ type: "tournament_result", payload: { tournament: "Tourney", reward: "100g (Champion)" } }])
    );
    await ctx.toggleInboxPopup({ stopPropagation: vi.fn() });
    expect(document.getElementById("inbox-popup").classList.contains("hidden")).toBe(false);
    expect(document.getElementById("inbox-list").textContent).toContain("You won Tourney");

    globalThis.fetch.mockImplementationOnce(() => mockJsonResponse({}));
    await ctx.clearInbox();
    expect(document.getElementById("inbox-list").textContent).toContain("No notifications.");
  });
});