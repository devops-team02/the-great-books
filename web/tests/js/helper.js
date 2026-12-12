import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

const EXPORTS_BY_FILE = {
  "core.js": [
    "showAlert",
    "apiFetch",
    "getInitials",
    "getHouseBannerStyle",
    "populateRoleSelects",
    "populateHouseSelects",
    "updateNavUI",
    "formatNotif",
    "toggleInboxPopup",
    "clearInbox"
  ],
  "auth.js": [
    "switchAuthTab",
    "handleLogin",
    "handleRegister",
    "processSelectedPhoto",
    "clearSelectedPhoto"
  ],
  "profile.js": [
    "loadProfile",
    "openEditProfileModal",
    "saveProfileChanges",
    "updateGossipKey"
  ],
  "books.js": [
    "formatGearLabel",
    "loadRealmRoster",
    "renderBook",
    "loadRecentDuels",
    "submitGossip",
    "challengeKnight"
  ],
  "house.js": [
    "loadHouse",
    "switchHouseTab",
    "openBanModal",
    "confirmBanMember",
    "openKickModal",
    "confirmKickMember",
    "openEditHouseModal",
    "saveHouseChanges",
    "handleApplicationAction",
    "leaveHouse",
    "confirmLeaveHouse",
    "openDeleteHouseModal",
    "confirmDeleteHouse"
  ],
  "houses.js": [
    "renderHousesPage",
    "openCreateHouseForm",
    "handleCreateHouse",
    "filterHouseInBook",
    "sendJoinRequest",
    "sendApproval"
  ],
  "knight_setup.js": [
    "submitKnightSetup"
  ],
  "shop.js": [
    "loadShop",
    "setShopFilter",
    "postShopAction"
  ],
  "tournaments.js": [
    "formatGearLabel",
    "openCreateTournamentModal",
    "closeCreateTournamentModal",
    "loadTournamentsList",
    "handleCreateTournament",
    "loadTournamentDetail",
    "joinTournament",
    "runTournamentRounds"
  ]
};

export function loadScripts(files) {
  const ctx = {
    window,
    document,
    console,
    setTimeout,
    clearTimeout,
    URLSearchParams,
    FormData,
    File,
    Blob,
    FileReader,
    navigator,
    Event,
    fetch: (...args) => globalThis.fetch(...args)
  };
  ctx.globalThis = ctx;
  ctx.self = ctx;

  const vmContext = vm.createContext(ctx);

  for (const file of files) {
    const fullPath = path.resolve(process.cwd(), "app/static", file);
    const rawCode = fs.readFileSync(fullPath, "utf-8");
    const names = EXPORTS_BY_FILE[file] || [];
    const bindSnippet = names
      .map((n) => `if (typeof ${n} !== "undefined") globalThis.${n} = ${n};`)
      .join("\n");

    const script = new vm.Script(`${rawCode}\n${bindSnippet}`, {
      filename: fullPath
    });
    script.runInContext(vmContext);
  }

  return vmContext;
}