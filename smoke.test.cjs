const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");

test("assinatura estática e sem animação", () => {
  const s = fs.readFileSync(path.join(__dirname, "..", "src", "Signature.tsx"), "utf8");
  assert.ok(!s.includes("Focusable") && !s.includes("onActivate") && !s.includes("showModal"));
});
