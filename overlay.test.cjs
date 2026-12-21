const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const src = (f) => fs.readFileSync(path.join(__dirname, "..", "src", f), "utf8");

test("0.9.0: atalho grava exatamente 2 botões e deduplica no backend", () => {
  const s = src("shortcut.ts");
  for (const k of ["RegisterForControllerInputMessages", "RegisterForControllerStateChanges",
    "CAPTURE_GRACE_MS", "buttons.length === 2", "buttons.length > 2", "reason: \"timeout\"",
    "reason: \"cancel\"", "comboActive", "RESUME_GAP_MS", "buttonName", "SUPPORTED_BUTTONS"]) {
    assert.ok(s.includes(k), k);
  }
  assert.ok(s.includes("return; // gravando nunca dispara o atalho"));
  const idx = src("index.tsx");
  assert.ok(idx.includes("applyShortcutState") && idx.includes("startInput") && idx.includes("runAction"));
  assert.ok(!idx.includes("shortcut_fired"));
  assert.ok(idx.includes("addGlobalComponent") && idx.includes("removeGlobalComponent"));
  const api = src("api.ts");
  for (const k of ["get_shortcut", "set_shortcut", "clear_shortcut", "set_shortcut_enabled",
    "set_shortcut_recording", "shortcut_toggle"]) assert.ok(api.includes(k), k);
  const actions = src("actions.ts");
  assert.ok(actions.includes("shortcutToggle") && actions.includes("deduped"));
  const page = src("ShortcutPage.tsx");
  for (const k of ["captureButtons", "setShortcutRecording", "sc_coverage_warn", "sc_cancel",
    "sc_waiting_count", "ToggleField"]) assert.ok(page.includes(k), k);
  const i18n = src("i18n.ts");
  for (const k of ["sc_current_combo", "sc_record_other", "sc_cancel", "sc_count",
    "sc_waiting_count", "sc_enabled", "sc_coverage_ok", "sc_coverage_warn", "qam_shortcut_record"]) {
    assert.strictEqual((i18n.match(new RegExp(`\\b${k}:`, "g")) || []).length, 3, k);
  }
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
    assert.strictEqual((i18n.match(new RegExp(`\\b${k}:`, "g")) || []).length, 3, k);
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

test("0.8.6: painel único do QAM igual à referência, sem itens técnicos", () => {
  const q = src("QamPanel.tsx");
  for (const k of ["qam_active", "qam_on", "qam_off", "mode_manual", "mode_auto", "capture_time",
    "capture_less", "capture_more", "box_opacity", "box_size", "box_color", "box_margin",
    "api_open", "adjust_areas"]) {
    assert.ok(q.includes(`t("${k}"`) || q.includes(`t("${k}",`), k);
  }
  assert.ok(q.includes("ROUTE_SHORTCUT") && q.includes("comboText")); // badge clicável do atalho
  assert.ok(!q.includes("<b>LB</b>") && !q.includes("<b>R3</b>")); // sem combinação fixa
  assert.ok(q.includes("px-pill-on") && q.includes("px-pill-off")); // verde/vermelho
  assert.ok(!q.includes("ROUTE_AUTO") && !q.includes("ROUTE_CAPTURE") && !q.includes("adv_menu"));
  assert.ok(q.includes("useQamPause")); // boxes ocultas com o painel aberto
});

test("0.8.6: UI aberta oculta as boxes; estilo vem do backend", () => {
  const s = src("OverlayLayer.tsx");
  assert.ok(s.includes("v.qam_open"));
  assert.ok(s.includes("DEFAULT_BOX_STYLE") && s.includes("st.opacity") && s.includes("st.text_color"));
  assert.ok(src("api.ts").includes("set_overlay_qam"));
  assert.ok(src("ui.tsx").includes("useQamPause"));
  for (const f of ["MainPage.tsx", "AutoPage.tsx", "CapturePage.tsx", "ShortcutPage.tsx"]) {
    assert.ok(src(f).includes("useQamPause"), f);
  }
});

test("0.8.6: textos do painel existem nos 3 idiomas", () => {
  const i18n = src("i18n.ts");
  for (const k of ["qam_shortcut", "qam_active", "qam_on", "qam_off", "mode_sec", "mode_manual",
    "mode_auto", "capture_time", "capture_less", "capture_mid", "capture_more", "adjust_areas",
    "box_sec", "box_opacity", "box_size", "box_color", "color_white", "color_yellow",
    "box_margin", "cfg_sec", "api_open", "api_sub", "qam_hint_boxes"]) {
    assert.strictEqual((i18n.match(new RegExp(`\\b${k}:`, "g")) || []).length, 3, k);
  }
});

test("0.8.7: painel enquadrado, idioma do jogo com download, sem assinatura no fim", () => {
  const q = src("QamPanel.tsx");
  assert.ok(q.includes("DropdownItem") && q.includes("ocr_language"));
  assert.ok(q.includes("ocrStatus") && q.includes("ocrInstallFamily"));
  assert.ok(q.includes('t("lang_sec")') && q.includes('t("lang_download"'));
  assert.ok(!q.includes("Signature")); // assinatura só no topo (versão/autor)
  assert.ok(q.includes("resetGuideToPhoto") && q.includes("ROUTE_GUIDE")); // manual começa pelo print
  assert.ok(!q.includes("ROUTE_REGIONS")); // não cai direto no editor
  const css = src("styles.ts");
  assert.ok(css.includes("overflow-x: hidden") && css.includes("box-sizing: border-box"));
  assert.ok(css.includes("minmax(0, 1fr)")); // grade do modo não vaza
  assert.ok(!css.includes(".px-qam [class*=\"gamepaddialog_Field_\"]")); // 0.8.8: sem override de Field no QAM
  const i18n = src("i18n.ts");
  for (const k of ["lang_sec", "lang_game", "lang_hint", "lang_download", "lang_downloading",
    "lang_download_err", "lang_ready"]) {
    assert.strictEqual((i18n.match(new RegExp(`\\b${k}:`, "g")) || []).length, 3, k);
  }
});

test("0.8.8: painel nativo do Decky, sem larguras que vazam", () => {
  const q = src("QamPanel.tsx");
  for (const c of ["PanelSection", "PanelSectionRow", "ButtonItem", "SliderField", "DropdownItem", "Field"]) {
    assert.ok(q.includes(c), c);
  }
  assert.ok(!q.includes("px-glass-scope")); // sem CSS global lutando com o Steam
  assert.ok(q.includes("toggleWant")); // reconcilia com autoStatus sem piscar
  const css = src("styles.ts");
  assert.ok(!css.includes(".px-qam .px-own { margin")); // botão do painel não força 100%
  assert.ok(css.includes("grid-template-columns: minmax(0, 1fr) minmax(0, 1fr)")); // cores/modo lado a lado
});

test("0.8.9: sair do jogo desativa; linha de status no painel", () => {
  const gw = src("gamewatch.ts");
  assert.ok(gw.includes("RegisterForAppLifetimeNotifications")); // sinal do Steam
  assert.ok(gw.includes("MainRunningApp")); // reserva sem polling agressivo
  assert.ok(gw.includes("seenMain")); // fechar ferramenta não desativa
  assert.ok(gw.includes("4000")); // conferência espaçada
  const idx = src("index.tsx");
  assert.ok(idx.includes("startGameExitWatch") && idx.includes("gameExited"));
  assert.ok(idx.includes("stopGameWatch()")); // limpa ao desmontar
  assert.ok(src("api.ts").includes('"game_exited"'));
  const q = src("QamPanel.tsx");
  assert.ok(q.includes('t("qam_status"')); // fase · leituras · boxes
  assert.ok(q.includes("helper_error")); // erro visível na foto do painel
  const i18n = src("i18n.ts");
  assert.strictEqual((i18n.match(/\bqam_status:/g) || []).length, 3);
});

test("0.8.9.1: Ligando…/Desligando… travado até confirmar", () => {
  const q = src("QamPanel.tsx");
  assert.ok(q.includes('t("qam_starting")') && q.includes('t("qam_stopping")'));
  assert.ok(q.includes("disabled={!!transition}")); // botão travado na transição
  assert.ok(q.includes("px-pill-wait")); // pill âmbar
  assert.ok(q.includes("15000")); // timeout reverte sem travar
  const i18n = src("i18n.ts");
  for (const k of ["qam_starting", "qam_stopping", "qam_wait"]) {
    assert.strictEqual((i18n.match(new RegExp(`\\b${k}:`, "g")) || []).length, 3, k);
  }
  assert.ok(src("styles.ts").includes(".px-pill-wait"));
  assert.ok(src("types.ts").includes("transition?"));
});

test("0.8.9.2: limitador de largura e quebra nas boxes React", () => {
  const s = src("OverlayLayer.tsx");
  assert.ok(s.includes("PARA_WIDTH_FACTOR = 1.15")); // parágrafo perto da largura original
  assert.ok(s.includes("LABEL_WIDTH_FACTOR = 1.45")); // rótulo curto com folga
  assert.ok(s.includes("vw * 0.92")); // teto de 92% da tela
  assert.ok(s.includes("multiline")); // âncora superior esquerda em várias linhas
  assert.ok(s.includes('textAlign: multiline ? "left" : "center"'));
  assert.ok(!s.includes("estTextW + 2 * margin));")); // não cresce p/ caber numa linha
});


test("0.8.10: fonte React calibrada pela letra original, painel como teto", () => {
  const s = src("OverlayLayer.tsx");
  assert.ok(s.includes("panelFont")); // tamanho do painel vira teto
  assert.ok(s.includes("minFont")); // mínimo legível
  assert.ok(s.includes("layout.glyph_h")); // tamanho original da letra
  assert.ok(s.includes("GLYPH_TO_FONT = 1.32")); // mesma fórmula do helper
  assert.ok(s.includes("layout.line_gap")); // espaçamento original
  assert.ok(s.includes("font * 0.92")); // reduz antes de crescer
  assert.ok(src("types.ts").includes("interface BoxLayout"));
});
