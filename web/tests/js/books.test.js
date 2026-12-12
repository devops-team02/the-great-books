import { describe, it, expect, beforeEach, vi } from "vitest";
import { loadScripts } from "./helper.js";

describe("books.js", () => {
  beforeEach(() => {
    document.body.innerHTML = `
      <div id="alert-box" class="hidden"></div>
      <div id="notice-knights" class="hidden"></div>
      <div id="notice-lords" class="hidden"></div>
      <input id="search-knights" value="" />
      <select id="filter-knights"><option value="all" selected>All</option></select>
      <div id="grid-knights"></div>
      <div id="grid-lords"></div>
      <div id="knights-duels-list"></div>
    `;
    delete window.location;
    window.location = { href: "", search: "" };

    globalThis.fetch = vi.fn((url, opts = {}) => {
      if (url === "/api/roles") return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve([]) });
      if (url === "/api/houses") {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: () => Promise.resolve([{ id: 1, name: "Stark", motto: "Winter Is Coming" }])
        });
      }
      if (url === "/api/me") {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: () => Promise.resolve({
            id: 10,
            username: "viewer",
            role: "Knight",
            house_id: 1,
            is_white_knight: false,
            gossip_target_id: null,
            inventory: [{ category: "weapon", name: "Longsword" }]
          })
        });
      }
      if (url === "/api/knights") {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: () => Promise.resolve([
            { id: 10, username: "viewer", role: "Knight", house_id: 1, stats: { strength: 10, defense: 10, endurance: 10 } },
            { id: 20, username: "rival", role: "Knight", house_id: 2, stats: { strength: 15, defense: 12, endurance: 11 } }
          ])
        });
      }
      if (url === "/api/lords") {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: () => Promise.resolve([
            { id: 30, username: "eddard", role: "Noble", house_id: 1 }
          ])
        });
      }
      if (url === "/api/houses/1/members") return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve([]) });
      if (url === "/api/duels" && opts.method === "POST") {
        return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ message: "Success" }) });
      }
      if (url === "/api/duels") {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: () => Promise.resolve([
            { challenger: "viewer", opponent: "rival", discipline: "joust", winner: "viewer", weapon: "Lance", armor: "Plate" }
          ])
        });
      }
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ message: "Success" }) });
    });
  });

  it("formats gear labels cleanly", async () => {
    const ctx = loadScripts(["core.js", "books.js"]);
    await ctx.window.coreInitPromise;

    expect(ctx.formatGearLabel("None equipped", null)).toBe("None equipped");
    expect(ctx.formatGearLabel("Sword", "Shield")).toBe("Sword • Shield");
  });

  it("renders roster cards with same-house stats and hidden rival stats", async () => {
    const ctx = loadScripts(["core.js", "books.js"]);
    await ctx.window.coreInitPromise;
    await ctx.loadRealmRoster();

    const knightsHtml = document.getElementById("grid-knights").innerHTML;
    expect(knightsHtml).toContain("viewer");
    expect(knightsHtml).toContain("STR: <b>10</b>");
    expect(knightsHtml).toContain("rival");
    expect(knightsHtml).toContain("Stats hidden");
    expect(document.getElementById("grid-lords").innerHTML).toContain("eddard");
  });

  it("filters knights by search query", async () => {
    const ctx = loadScripts(["core.js", "books.js"]);
    await ctx.window.coreInitPromise;
    await ctx.loadRealmRoster();

    document.getElementById("search-knights").value = "rival";
    ctx.renderBook("knight");

    const knightsHtml = document.getElementById("grid-knights").innerHTML;
    expect(knightsHtml).toContain("rival");
    expect(knightsHtml).not.toContain("viewer");
  });

  it("submits gossip key, challenges knight, and loads recent duels", async () => {
    const ctx = loadScripts(["core.js", "books.js"]);
    await ctx.window.coreInitPromise;
    await ctx.loadRealmRoster();
    await ctx.loadRecentDuels();

    expect(document.getElementById("knights-duels-list").innerHTML).toContain("Winner: <b>viewer</b>");

    await ctx.submitGossip(20);
    expect(document.getElementById("alert-box").textContent).toContain("Please paste your Gossip key");

    document.getElementById("gossip-input-20").value = "secretkey";
    await ctx.submitGossip(20);
    expect(document.getElementById("alert-box").textContent).toBe("Success");

    await ctx.challengeKnight(20);
    expect(document.getElementById("alert-box").textContent).toBe("Success");
  });
});