const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");

test("fluxo guiado tem textos nos 3 idiomas e rota registrada", () => {
  const i18n = fs.readFileSync(path.join(__dirname, "..", "src", "i18n.ts"), "utf8");
  for (const k of ["guide_open", "g_s1", "g_s4", "g_run", "g_t_ok"]) {
    assert.strictEqual(i18n.split(`${k}:`).length - 1, 3, k);
  }
  const idx = fs.readFileSync(path.join(__dirname, "..", "src", "index.tsx"), "utf8");
  assert.ok(idx.includes("ROUTE_GUIDE") && idx.includes("GuidePage"));
});
