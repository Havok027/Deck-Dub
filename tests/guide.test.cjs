const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");

test("fluxo guiado tem textos nos 3 idiomas e rota registrada", () => {
  const i18n = fs.readFileSync(path.join(__dirname, "..", "src", "i18n.ts"), "utf8");
  for (const k of ["guide_open", "g_s1", "g_s5", "g_run", "g_t_ok", "auto_open", "auto_on", "auto_found_none", "err_no_auto_regions",
    "rg_find", "rg_found_dup", "rg_grp_pos", "rg_grp_when", "rg_grp_lang", "rg_jump", "rg_j1", "rg_j2", "rg_j3", "rg_jump_hint",
    "rg_when_auto", "rg_interval_hint", "rg_lang_hint", "rg_found_replaced", "auto_boxes", "warn_fullscreen_disabled",
    "scr_btn", "scr_last", "scr_close_menu", "scr_working", "scr_ready", "scr_empty", "ovl_hide", "ovl_show", "ovl_close", "ovl_none", "ovl_nopic",
    "sc_open", "sc_title", "sc_hint", "sc_record", "sc_clear", "sc_saved", "err_no_regions", "err_busy"]) {
    assert.strictEqual(i18n.split(`${k}:`).length - 1, 3, k);
  }
  const idx = fs.readFileSync(path.join(__dirname, "..", "src", "index.tsx"), "utf8");
  assert.ok(idx.includes("ROUTE_GUIDE") && idx.includes("GuidePage"));
  assert.ok(idx.includes("ROUTE_AUTO") && idx.includes("AutoPage"));
});

test("editor tem os grupos e o botão único de achar textos, sem unir áreas", () => {
  const src = fs.readFileSync(path.join(__dirname, "..", "src", "RegionsPage.tsx"), "utf8");
  for (const k of ["rg_grp_pos", "rg_grp_when", "rg_grp_lang", "rg_find", "rg_jump", "rg_interval_hint"]) {
    assert.ok(src.includes(`"${k}"`), k);
  }
  assert.ok(!src.includes("rg_join") && !src.includes("unionBox"));
  assert.ok(!src.includes("rg_detect_sub") && !src.includes("rg_step"));
  const guide = fs.readFileSync(path.join(__dirname, "..", "src", "GuidePage.tsx"), "utf8");
  assert.ok(guide.includes("fromFinds") && src.includes("fromFinds"));
  assert.ok(!guide.includes("newFinds(regions") && !src.includes("newFinds(regions"));
});

test("rotas e atalho opcional registrados; painel único sem itens técnicos (0.8.6)", () => {
  const read = (f) => fs.readFileSync(path.join(__dirname, "..", "src", f), "utf8");
  const idx = read("index.tsx");
  for (const r of ["ROUTE_OVERLAY", "ROUTE_SHORTCUT", "screen_done", "startInput", "stopInput"]) assert.ok(idx.includes(r), r);
  const qam = read("QamPanel.tsx");
  assert.ok(qam.includes("qam_active") && qam.includes("api_open")); // painel único da referência
  assert.ok(!qam.includes("scr_btn") && !qam.includes("scr_last")); // sem tradução avulsa no menu
  assert.ok(!qam.includes("auto_open") && !qam.includes("sc_open")); // técnico fora do fluxo principal
  const sc = read("shortcut.ts");
  assert.ok(sc.includes("try") && sc.includes("RegisterForControllerInputMessages") && sc.includes("RegisterForControllerStateChanges"));
  const ov = read("OverlayPage.tsx");
  assert.ok(ov.includes("getScreenResult") && ov.includes("onCancel"));
});

test("0.8.6: modo manual é o de regiões fixas do painel; sem tradução avulsa", () => {
  const read = (f) => fs.readFileSync(path.join(__dirname, "..", "src", f), "utf8");
  assert.ok(read("QamPanel.tsx").includes('"manual"')); // Manual (Legendas fixas) da referência
  for (const f of ["GuidePage.tsx", "RegionsPage.tsx", "AutoPage.tsx", "ShortcutPage.tsx", "areas.ts", "actions.ts"]) {
    const s = read(f);
    assert.ok(!s.includes("rg_manual") && !s.includes("auto_now"), f);
  }
  assert.ok(read("areas.ts").includes('mode: "auto"'));
  assert.ok(read("AutoPage.tsx").includes("auto_boxes") && read("AutoPage.tsx").includes("ovl_phase_a_warn"));
});

test("0.8.7: manual com print primeiro; editor sem print tem saída; região nova herda idioma", () => {
  const read = (f) => fs.readFileSync(path.join(__dirname, "..", "src", f), "utf8");
  const guide = read("GuidePage.tsx");
  assert.ok(guide.includes("resetGuideToPhoto") && guide.includes("lastStep = 1"));
  assert.ok(guide.includes("captureNow(5)")); // tirar o print com contagem
  assert.ok(guide.includes("ocr_language")); // região nova no idioma do painel
  const regions = read("RegionsPage.tsx");
  assert.ok(regions.includes("captureNow(5)") && regions.includes("ROUTE_GUIDE"));
  assert.ok(regions.includes("capture_done")); // print novo aparece no editor
  assert.ok(regions.includes("lang: ocrLang"));
});

test("0.8.8: falha do print com detalhe no guia/editor, tentar de novo sempre", () => {
  const read = (f) => fs.readFileSync(path.join(__dirname, "..", "src", f), "utf8");
  for (const f of ["GuidePage.tsx", "RegionsPage.tsx"]) {
    const s = read(f);
    assert.ok(s.includes("cap_fail") && s.includes("cap_detail"), f);
    assert.ok(s.includes("cap_retry"), f);
    assert.ok(s.includes("cap_busy_retry"), f);
    assert.ok(!s.includes("disabled={busy} onClick={() => void onShoot()}"), f);
  }
  const guide = read("GuidePage.tsx");
  assert.ok(!guide.includes("disabled={busy} onClick={() => (step === 0")); // voltar sempre disponível
  const i18n = read("i18n.ts");
  for (const k of ["cap_busy_retry", "cap_retry", "cap_detail"]) {
    assert.strictEqual((i18n.match(new RegExp(`\\b${k}:`, "g")) || []).length, 3, k);
  }
});
