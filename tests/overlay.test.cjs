const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const src = (f) => fs.readFileSync(path.join(__dirname, "..", "src", f), "utf8");

test("atalho tem um único ponto de disparo com debounce e fallback ligado no index", () => {
  const s = src("shortcut.ts");
  assert.strictEqual(s.split("lastFire = now").length - 1, 1);
  const idx = src("index.tsx");
  assert.ok(idx.includes("shortcut_fired") && idx.includes("fire()") && idx.includes("runAction"));
  assert.ok(idx.includes("addGlobalComponent") && idx.includes("removeGlobalComponent"));
});

test("overlay Fase A não captura toque e não faz polling", () => {
  const s = src("OverlayLayer.tsx");
  assert.ok(s.includes('pointerEvents: "none"'));
  assert.ok(!s.includes("setInterval"));
  assert.ok(s.includes("overlay_state"));
});

test("textos novos existem nos 3 idiomas", () => {
  const i18n = src("i18n.ts");
  for (const k of ["sc_act_auto", "sc_turned_on", "sc_alt_record", "sc_alt_clear", "ovl_sec", "ovl_enable",
    "ovl_phase_off", "ovl_phase_ui", "ovl_phase_A", "ovl_phase_B", "ovl_phase_a_warn", "mg_sec", "mg_check", "mg_found", "mg_none", "mg_dir"]) {
    assert.strictEqual(i18n.split(`${k}:`).length - 1, 3, k);
  }
});

test("0.8.4: sem botão de ligar/desligar o overlay; configurar pausa as boxes", () => {
  const auto = src("AutoPage.tsx");
  assert.ok(!auto.includes("setOverlay") && !auto.includes("ovl_enable"));
  assert.ok(auto.includes("ovl_phase_a_warn"));
  for (const f of ["RegionsPage.tsx", "GuidePage.tsx"]) {
    assert.ok(src(f).includes("useConfiguringPause"), f);
  }
  assert.ok(src("ui.tsx").includes("setOverlayConfiguring"));
  assert.ok(src("OverlayLayer.tsx").includes("configuring"));
});

test("0.8.5: OverlayLayer pede composição Notification e avisa o backend", () => {
  const s = src("OverlayLayer.tsx");
  assert.ok(s.includes("AddMinimumCompositionStateRequest"));
  assert.ok(s.includes("RemoveMinimumCompositionStateRequest"));
  assert.ok(s.includes("COMPOSITION_NOTIFICATION = 1"));
  assert.ok(s.includes("CompositionRequest"));
  assert.ok(s.includes("setOverlayComposition"));
  assert.ok(src("api.ts").includes("set_overlay_composition"));
  // Sem boxes/configurando não segura composição: retorna antes de renderizar.
  assert.ok(s.includes("v.configuring") && s.includes("v.items.length === 0"));
});
