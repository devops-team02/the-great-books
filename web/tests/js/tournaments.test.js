import { describe, it, expect, beforeEach, vi } from "vitest";
import { loadScripts } from "./helper.js";

describe("tournaments.js", () => {
    let mockUser = { id: 1, role: "Noble" };

    beforeEach(() => {
        mockUser = { id: 1, role: "Noble" };
        document.body.innerHTML = `
      <div id="alert-box" class="hidden"></div>
      <button id="btn-open-create-tournament" class="hidden"></button>
      <div id="tournaments-grid"></div>
      <div id="create-tournament-modal" class="hidden">
        <form id="create-tournament-form">
          <input id="tourn-date-label" />
          <input id="tourn-max-participants" value="4" />
          <input id="tourn-start-date" />
          <input id="tourn-end-date" />
          <button id="btn-submit-tournament"></button>
        </form>
      </div>
      <h1 id="detail-title"></h1>
      <p id="detail-host"></p>
      <span id="detail-count"></span>
      <div id="detail-info-banner" class="hidden"></div>
      <div id="detail-action-area"></div>
      <div id="participants-grid"></div>
      <div id="duel-controls"></div>
      <div id="tournament-duels-list"></div>
    `;

        globalThis.fetch = vi.fn((url, opts) => {
            const method = (opts?.method || "GET").toUpperCase();

            if (url.endsWith("/api/roles") || url.endsWith("/api/houses")) {
                return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve([]) });
            }
            if (url.endsWith("/api/me")) {
                return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(mockUser) });
            }
            if (url.endsWith("/api/tournaments") && method === "GET") {
                return Promise.resolve({
                    ok: true,
                    status: 200,
                    json: () => Promise.resolve([
                        {
                            id: 12,
                            tournament_date: "Tourney at Harrenhal",
                            lord: { username: "robert", house_name: "Baratheon" },
                            participants_count: 2,
                            max_participants: 8,
                            start_date: "2026-12-20T10:00:00Z",
                            end_date: "2026-12-22T18:00:00Z",
                            is_started: false,
                            is_ended: false,
                        },
                    ]),
                });
            }
            if (url.includes("/api/tournaments/") && url.endsWith("/run")) {
                return Promise.resolve({
                    ok: true,
                    status: 200,
                    json: () => Promise.resolve({
                        winner: "jaime",
                        matches: [
                            { match: 1, knight1: "jaime", knight2: "loras", discipline: "joust", winner: "jaime" },
                            { bye: "jaime" },
                        ],
                    }),
                });
            }
            if (url.includes("/api/tournaments/") && !url.endsWith("/join") && method === "GET") {
                return Promise.resolve({
                    ok: true,
                    status: 200,
                    json: () => Promise.resolve({
                        id: 12,
                        tournament_date: "Hand Tourney",
                        lord: { id: 2, username: "ned", house_name: "Stark" },
                        participants_count: 2,
                        max_participants: 4,
                        start_date: "2026-12-20T10:00:00Z",
                        end_date: "2026-12-22T18:00:00Z",
                        is_started: false,
                        is_joined: false,
                        participants: [
                            { username: "jaime", house_name: "Lannister", discipline: "joust", weapon: "Sword", armor: "Plate", joined_at: "2026-12-19T12:00:00Z" },
                            { username: "loras", house_name: "Tyrell", discipline: "joust", weapon: "Lance", armor: "Mail", joined_at: "2026-12-19T12:05:00Z" },
                        ],
                        duels: [],
                    }),
                });
            }
            return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ message: "OK" }) });
        });
    });

    it("loads tournaments list and creates a new tournament for noble", async () => {
        const ctx = loadScripts(["core.js", "tournaments.js"]);
        await ctx.window.coreInitPromise;

        await ctx.loadTournamentsList();
        expect(document.getElementById("btn-open-create-tournament").classList.contains("hidden")).toBe(false);
        expect(document.getElementById("tournaments-grid").innerHTML).toContain("Tourney at Harrenhal");

        ctx.openCreateTournamentModal();
        document.getElementById("tourn-date-label").value = "Grand Melee";
        document.getElementById("tourn-start-date").value = "2026-12-25T10:00";
        document.getElementById("tourn-end-date").value = "2026-12-26T18:00";

        await ctx.handleCreateTournament({ preventDefault: vi.fn() });
        expect(globalThis.fetch).toHaveBeenCalledWith("/api/tournaments", expect.objectContaining({ method: "POST" }));
        expect(document.getElementById("create-tournament-modal").classList.contains("hidden")).toBe(true);
    });

    it("loads tournament detail, joins tournament, and runs rounds", async () => {
        mockUser = { id: 2, role: "Knight" };
        const ctx = loadScripts(["core.js", "tournaments.js"]);
        await ctx.window.coreInitPromise;

        await ctx.loadTournamentDetail();
        expect(document.getElementById("detail-title").textContent).toBe("Hand Tourney");
        expect(document.getElementById("detail-action-area").innerHTML).toContain("Join Tournament");
        expect(document.getElementById("duel-controls").innerHTML).toContain("Start Tournament");

        document.getElementById("join-discipline").value = "joust";
        await ctx.joinTournament({ preventDefault: vi.fn() }, 12);
        expect(globalThis.fetch).toHaveBeenCalledWith("/api/tournaments/12/join", expect.objectContaining({ method: "POST" }));

        await ctx.runTournamentRounds(12);
        expect(document.getElementById("tournament-duels-list").innerHTML).toContain("Champion: jaime");
    });
});