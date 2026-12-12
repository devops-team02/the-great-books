import { describe, it, expect, beforeEach, vi } from "vitest";
import { loadScripts } from "./helper.js";

describe("auth.js", () => {
  beforeEach(() => {
    document.body.innerHTML = `
      <div id="alert-box" class="hidden"></div>
      <button id="tab-login" class="active"></button>
      <button id="tab-register"></button>
      <form id="login-form">
        <input id="login-username" value="jonsnow" />
        <input id="login-password" value="Password123" />
        <input id="login-remember-me" type="checkbox" checked />
      </form>
      <form id="register-form" class="hidden">
        <input id="reg-username" value="aryastark" />
        <input id="reg-password" value="Password123" />
        <select id="reg-role"><option value="1" selected>Knight</option></select>
        <input id="reg-photo" type="file" />
      </form>
      <div id="photo-dropzone"></div>
      <img id="photo-preview-img" />
      <span id="photo-file-name"></span>
      <div id="photo-placeholder"></div>
      <div id="photo-preview-wrap" class="hidden"></div>
    `;
    delete window.location;
    window.location = { href: "", search: "" };
    globalThis.fetch = vi.fn(() =>
      Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve([]) })
    );
  });

  it("switches between login and register tabs", async () => {
    const ctx = loadScripts(["core.js", "auth.js"]);
    await ctx.window.coreInitPromise;

    ctx.switchAuthTab("register");
    expect(document.getElementById("tab-register").classList.contains("active")).toBe(true);
    expect(document.getElementById("login-form").classList.contains("hidden")).toBe(true);
    expect(document.getElementById("register-form").classList.contains("hidden")).toBe(false);
  });

  it("handles successful login and nightwatch redirect on error", async () => {
    vi.useFakeTimers();
    const ctx = loadScripts(["core.js", "auth.js"]);
    await ctx.window.coreInitPromise;

    globalThis.fetch
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: () => Promise.resolve({ user: { username: "jonsnow", role: "Knight" } })
      })
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: () => Promise.resolve({ id: 1, username: "jonsnow", role: "Knight", house_id: null })
      });

    await ctx.handleLogin({ preventDefault: vi.fn() });
    vi.runAllTimers();
    expect(window.location.href).toBe("/knights");

    globalThis.fetch.mockResolvedValueOnce({
      ok: false,
      status: 403,
      json: () => Promise.resolve({ error: "Banished to Nightwatch" })
    });
    await ctx.handleLogin({ preventDefault: vi.fn() });
    expect(window.location.href).toBe("/nightwatch");
    vi.useRealTimers();
  });

  it("validates registration inputs and submits valid FormData", async () => {
    const ctx = loadScripts(["core.js", "auth.js"]);
    await ctx.window.coreInitPromise;

    document.getElementById("reg-username").value = "abc";
    await ctx.handleRegister({ preventDefault: vi.fn() });
    expect(document.getElementById("alert-box").textContent).toContain("between 5 and 20");

    document.getElementById("reg-username").value = "aryastark";
    document.getElementById("reg-password").value = "Password123";
    globalThis.fetch
      .mockResolvedValueOnce({
        ok: true,
        status: 201,
        json: () => Promise.resolve({ user: { id: 2, username: "aryastark", role: "Knight" } })
      })
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: () => Promise.resolve({ id: 2, username: "aryastark", role: "Knight", house_id: null })
      });

    await ctx.handleRegister({ preventDefault: vi.fn() });
    expect(window.location.href).toBe("/knight-setup");
  });

  it("validates and clears selected photo file", async () => {
    const ctx = loadScripts(["core.js", "auth.js"]);
    await ctx.window.coreInitPromise;

    const badFile = new File(["data"], "doc.pdf", { type: "application/pdf" });
    ctx.processSelectedPhoto(badFile);
    expect(document.getElementById("alert-box").textContent).toContain("Invalid format");

    const goodFile = new File(["img"], "avatar.png", { type: "image/png" });
    ctx.processSelectedPhoto(goodFile);
    ctx.clearSelectedPhoto({ stopPropagation: vi.fn() });
    expect(document.getElementById("photo-preview-wrap").classList.contains("hidden")).toBe(true);
    expect(document.getElementById("photo-placeholder").classList.contains("hidden")).toBe(false);
  });
});