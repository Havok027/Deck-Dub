const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");

test("fluxo guiado tem textos nos 3 idiomas e rota registrada", () => {
  const i18n = fs.readFileSync(path.join(__dirname, "..", "src", "i18n.ts"), "utf8");
  for (const k of ["guide_open", "g_s1", "g_s4", "g_s5", "g_run", "g_t_ok", "auto_open", "auto_on", "auto_found_none", "err_no_auto_regions",
    "rg_find", "rg_found_dup", "rg_grp_pos", "rg_grp_when", "rg_grp_lang", "rg_jump", "rg_j1", "rg_j2", "rg_j3", "rg_jump_hint",
    "rg_when_manual", "rg_when_auto", "rg_interval_hint", "rg_lang_hint", "rg_full_hint",
    "rg_join", "rg_join_all", "rg_join_cancel", "rg_joined", "rg_join_hint", "rg_found_replaced",
    "scr_btn", "scr_last", "scr_close_menu", "scr_working", "scr_ready", "scr_empty", "ovl_hide", "ovl_show", "ovl_close", "ovl_none", "ovl_nopic",
    "sc_open", "sc_title", "sc_hint", "sc_record", "sc_clear", "sc_saved", "err_no_regions", "err_busy"]) {
    assert.strictEqual(i18n.split(`${k}:`).length - 1, 3, k);
  }
  const idx = fs.readFileSync(path.join(__dirname, "..", "src", "index.tsx"), "utf8");
  assert.ok(idx.includes("ROUTE_GUIDE") && idx.includes("GuidePage"));
  assert.ok(idx.includes("ROUTE_AUTO") && idx.includes("AutoPage"));
});

test("editor tem os grupos e o botão único de achar textos", () => {
  const src = fs.readFileSync(path.join(__dirname, "..", "src", "RegionsPage.tsx"), "utf8");
  for (const k of ["rg_grp_pos", "rg_grp_when", "rg_grp_lang", "rg_find", "rg_jump", "rg_interval_hint", "rg_join", "rg_join_all"]) {
    assert.ok(src.includes(`"${k}"`), k);
  }
  assert.ok(!src.includes("rg_detect_sub") && !src.includes("rg_step"));
  const guide = fs.readFileSync(path.join(__dirname, "..", "src", "GuidePage.tsx"), "utf8");
  assert.ok(guide.includes("fromFinds") && src.includes("fromFinds"));
  assert.ok(!guide.includes("newFinds(regions") && !src.includes("newFinds(regions"));
});

test("0.8.0: rotas, atalho opcional e tradução na tela", () => {
  const read = (f) => fs.readFileSync(path.join(__dirname, "..", "src", f), "utf8");
  const idx = read("index.tsx");
  for (const r of ["ROUTE_OVERLAY", "ROUTE_SHORTCUT", "screen_done", "startInput", "stopInput"]) assert.ok(idx.includes(r), r);
  const qam = read("QamPanel.tsx");
  assert.ok(qam.includes("scr_btn") && qam.includes("scr_last") && qam.includes("sc_open"));
  const sc = read("shortcut.ts");
  assert.ok(sc.includes("try") && sc.includes("RegisterForControllerStateChanges"));
  const ov = read("OverlayPage.tsx");
  assert.ok(ov.includes("getScreenResult") && ov.includes("onCancel"));
});
