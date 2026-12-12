import { describe, it, expect, beforeEach, vi } from "vitest";
import { loadScripts } from "./helper.js";

describe("knight_setup.js", () => {
    beforeEach(() => {
        document.body.innerHTML = `
      <div id="alert-box" class="hidden"></div>
      <input type="checkbox" id="reg-white-knight" />
      <input id="knight-str" value="10" />
      <input id="knight-def" value="12" />
      <input id="knight-end" value="8" />
    `;
        delete window.location;
        window.location = { href: "" };
        globalThis.fetch = vi.fn(() =>
            Promise.resolve({
                ok: true,
                status: 200,
                json: () => Promise.resolve({ id: 2, role: "Knight" }),
            })
        );
    });

    it("validates stat range before submitting", async () => {
        const ctx = loadScripts(["core.js", "knight_setup.js"]);
        await ctx.window.coreInitPromise;

        globalThis.fetch.mockClear();
        document.getElementById("knight-str").value = "25";

        await ctx.submitKnightSetup({ preventDefault: vi.fn() });
        expect(globalThis.fetch).not.toHaveBeenCalled();
        expect(document.getElementById("alert-box").textContent).toContain("between 0 and 20");
    });

    it("submits valid FormData and handles success and error responses", async () => {
        vi.useFakeTimers();
        const ctx = loadScripts(["core.js", "knight_setup.js"]);
        await ctx.window.coreInitPromise;

        document.getElementById("reg-white-knight").checked = true;
        globalThis.fetch.mockResolvedValueOnce({
            ok: true,
            status: 200,
            json: () => Promise.resolve({ status: "ok" }),
        });

        await ctx.submitKnightSetup({ preventDefault: vi.fn() });
        vi.runAllTimers();
        expect(window.location.href).toBe("/profile");

        globalThis.fetch.mockResolvedValueOnce({
            ok: false,
            status: 400,
            json: () => Promise.resolve({ error: "Already configured" }),
        });

        await ctx.submitKnightSetup({ preventDefault: vi.fn() });
        expect(document.getElementById("alert-box").textContent).toContain("Already configured");
        vi.useRealTimers();
    });
});