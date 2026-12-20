export const CSS_ALL = `
/* ---- variáveis e superfícies ---- */
.px-glass-scope, .px-page, .px-modal, .px-qam {
  --px-h: 44px; --px-r: 14px; --px-line: rgba(255,255,255,.12);
  --px-s1: #1b1d24; --px-s2: #13151a; --px-foc: #4b6bff; }
.px-qam { --px-h: 34px; width: 100%; max-width: 100%; box-sizing: border-box;
  overflow-x: hidden; padding: 0 2px; }
.px-qam *, .px-qam *::before, .px-qam *::after { box-sizing: border-box; min-width: 0; }
.px-panel { background: linear-gradient(180deg, var(--px-s1), var(--px-s2)); border: 1px solid var(--px-line);
  border-radius: 14px; padding: 14px; box-shadow: 0 6px 16px rgba(0,0,0,.38), inset 0 1px 0 rgba(255,255,255,.05); }
.px-title { font-size: 16px; font-weight: 700; margin-right: 8px; }
.px-label { font-size: 12px; font-weight: 800; letter-spacing: 1.2px; text-transform: uppercase; opacity: .8; margin-bottom: 6px; }
.px-hint { padding: 6px 14px 12px; opacity: .7; font-size: 13px; }

/* ---- layout ---- */
.px-row { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
.px-col { display: flex; flex-direction: column; gap: 10px; min-width: 0; }
.px-grid2 { display: grid; grid-template-columns: minmax(0, 5fr) minmax(0, 7fr); gap: 10px; align-items: start; }
.px-btnrow { display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); gap: 8px; width: 100%; align-items: stretch; }
.px-btnrow.g2 { grid-auto-flow: row; grid-template-columns: repeat(2, minmax(0, 1fr)); }
.px-btnrow.g3 { grid-auto-flow: row; grid-template-columns: repeat(3, minmax(0, 1fr)); }
.px-full { margin-top: 40px; height: calc(100vh - 80px); box-sizing: border-box; padding: 4px 16px; display: flex;
  flex-direction: column; gap: 8px; overflow: hidden; background: #12141f; }
.px-scroll { height: calc(100vh - 190px); overflow-y: auto; padding: 4px 16px 36px; box-sizing: border-box; }
.px-edit { flex: 1; min-height: 0; display: flex; gap: 12px; padding-bottom: 18px; box-sizing: border-box; }
.px-edit-l { flex: 0 0 58%; min-width: 0; }
.px-edit-r { flex: 1; min-width: 0; overflow-y: auto; display: flex; flex-direction: column; gap: 8px; padding: 2px 4px 8px 0; }
.px-shot { position: relative; width: 100%; aspect-ratio: 16 / 10; border-radius: 8px; overflow: hidden; background: #000; }
.px-shot img { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
.px-full .px-edit .px-own { height: var(--px-h) !important; min-height: var(--px-h) !important; padding: 0 8px !important; font-size: 14px !important; }
.px-modal { width: 100%; box-sizing: border-box; padding: 4px 6px; display: flex; flex-direction: column; gap: 10px; }
.px-modal-actions { display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); gap: 8px; margin-top: 6px; }

/* ---- botão padrão (GButton): fundo escuro, borda em degradê, altura fixa ---- */
.px-own { transition: box-shadow 140ms ease, border-color 140ms ease, background-color 140ms ease; }
.px-btnrow .px-own, .px-modal-actions .px-own, .px-qam .px-own, .px-modal .px-own:not(.px-opt) {
  height: var(--px-h) !important; min-height: var(--px-h) !important; padding: 0 10px !important; margin: 0 !important;
  box-sizing: border-box !important; display: flex !important; align-items: center !important; justify-content: center !important;
  gap: 6px; line-height: 1.1 !important; white-space: nowrap; overflow: hidden; width: auto !important; min-width: 0 !important;
  border-radius: var(--px-r) !important; flex: none !important; }
.px-qam .px-own { margin: 6px 0 !important; width: 100% !important; }
.px-own svg { font-size: 13px; opacity: .85; flex: none; }
.px-full .px-own { width: auto !important; min-width: 0 !important; height: auto !important; min-height: 30px; margin: 0 !important;
  padding: 2px 12px !important; font-size: 12px !important; }
.px-modal .px-own.px-opt { min-height: var(--px-h); height: auto; padding: 8px 14px; white-space: normal;
  justify-content: flex-start; text-align: left; border-radius: var(--px-r); }
.px-glow { background: linear-gradient(#171a33, #171a33) padding-box, linear-gradient(90deg, #4b6bff, #b45cff) border-box !important;
  border: 2px solid transparent !important; border-radius: 14px !important; color: #fff !important;
  box-shadow: 0 0 10px rgba(110,100,255,.22) !important; }
.px-glow.px-on { background: linear-gradient(135deg, #2f3f98, #5f3aa8) padding-box, linear-gradient(90deg, #7f9bff, #d08cff) border-box !important; }
.px-glow.gpfocus, .px-glow:focus-visible {
  border-color: transparent !important; box-shadow: 0 0 0 2px rgba(255,255,255,.85), 0 0 14px 2px rgba(120,110,255,.55) !important; }

/* ---- foco de cards e itens focáveis (D-pad) ---- */
.px-focusable.gpfocus, .px-focusable:focus-visible, .px-panel.gpfocus {
  border-color: var(--px-foc) !important; outline: none !important;
  box-shadow: 0 0 0 2px var(--px-foc), 0 0 10px 1px rgba(75,107,255,.35), inset 0 0 0 1px rgba(255,255,255,.12) !important; }

/* ---- vidro nos controles nativos do Steam (melhor esforço) ---- */
.px-glass-scope .DialogButton:not(.px-own), .px-glass-scope .DialogDropDown {
  border-radius: 16px !important; border: 1px solid rgba(255,255,255,.28) !important;
  background: linear-gradient(135deg, rgba(255,255,255,.18), rgba(255,255,255,.05)) !important;
  backdrop-filter: blur(14px) saturate(140%); box-shadow: 0 2px 6px rgba(0,0,0,.35) !important; }
.px-glass-scope [class*="gamepaddialog_Field_"], .px-glass-scope [class*="gamepaddialog_FieldChildren"] {
  background: transparent !important; box-shadow: none !important; }
/* 0.8.7 — enquadramento no QAM: o Field/SliderField/DropdownItem do Steam tem
   padding e larguras mínimas próprias que empurravam o painel para fora da
   janela do QAM (foto do teste da 0.8.6: conteúdo cortado na esquerda).
   Dentro do painel, o Field ocupa só a largura disponível e pode encolher. */
.px-qam [class*="gamepaddialog_Field_"] { width: 100% !important; max-width: 100% !important;
  margin: 0 !important; padding: 6px 0 !important; }
.px-qam [class*="gamepaddialog_FieldChildren"] { flex: 1 1 auto !important; min-width: 0 !important;
  max-width: 100% !important; }
.px-qam [class*="gamepaddialog_FieldLabel"], .px-qam [class*="gamepaddialog_Label"] {
  min-width: 0 !important; overflow-wrap: anywhere; }
.px-qam .DialogDropDown { width: 100% !important; max-width: 100% !important; min-width: 0 !important; }

/* ---- tradução sobre a tela congelada ---- */
.px-ovl { position: fixed; inset: 0; z-index: 5; background: #000; }
.px-ovl-msg { position: absolute; left: 0; right: 0; top: 45%; text-align: center; color: #fff; font-size: 16px; padding: 0 24px; }
.px-ovl-bar { position: fixed; right: 16px; bottom: 14px; display: flex; gap: 8px; z-index: 20; }
.px-ovl-bar .px-own { width: auto !important; height: 38px !important; min-height: 38px !important; padding: 0 16px !important;
  font-size: 14px !important; margin: 0 !important; }

/* ---- assinatura: só texto, sem animação e sem foco ---- */
.px-sign { text-align: center; opacity: .35; font-size: 11px; letter-spacing: 1px; padding: 14px 0 4px; pointer-events: none; }
.px-sign-fixed { position: fixed; left: 0; right: 0; bottom: 6px; text-align: center; opacity: .3; font-size: 11px;
  letter-spacing: 1px; pointer-events: none; z-index: 1; }

/* ---- painel único do QAM (0.8.6, foto de referência; enquadrado na 0.8.7) ---- */
.px-qam-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 8px; padding: 2px 2px 10px; flex-wrap: wrap; }
.px-qam-name { font-size: 17px; font-weight: 800; line-height: 1.15; }
.px-qam-ver { font-size: 11px; opacity: .65; }
.px-qam-badge { font-size: 11px; opacity: .85; white-space: nowrap; padding-top: 3px; }
.px-qam-badge b { background: rgba(255,255,255,.16); border: 1px solid rgba(255,255,255,.25);
  border-radius: 5px; padding: 1px 6px; font-weight: 700; }
.px-qam-sec { font-size: 12px; font-weight: 800; letter-spacing: 1.2px; text-transform: uppercase;
  opacity: .85; margin: 16px 2px 8px; }
.px-qam-card { background: linear-gradient(180deg, var(--px-s1), var(--px-s2)); border: 1px solid var(--px-line);
  border-radius: 14px; padding: 12px; margin: 8px 0; width: 100%; max-width: 100%; }
.px-qam-card-title { font-size: 15px; font-weight: 700; margin-bottom: 6px; }
.px-qam-labels { display: flex; justify-content: space-between; gap: 6px; flex-wrap: wrap;
  font-size: 11.5px; opacity: .75; margin-top: -2px; }
.px-qam-power { display: flex !important; align-items: center; gap: 12px; width: 100% !important;
  text-align: left !important; justify-content: flex-start !important; height: auto !important;
  min-height: 56px !important; padding: 10px 14px !important; white-space: normal !important; }
.px-pill { flex: none; border-radius: 999px; padding: 5px 12px 5px 8px; font-size: 12.5px; font-weight: 800;
  color: #fff; display: inline-flex; align-items: center; gap: 6px; }
.px-pill::before { content: ""; width: 9px; height: 9px; border-radius: 50%; background: #fff; }
.px-pill-on { background: linear-gradient(90deg, #1d9e57, #27c46b); }
.px-pill-off { background: linear-gradient(90deg, #b02a30, #d23b42); }
.px-qam-power-main { font-size: 15.5px; font-weight: 700; line-height: 1.2; }
.px-qam-power-sub { font-size: 12px; opacity: .7; line-height: 1.25; }
.px-qam-seg { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 8px; width: 100%; }
.px-qam-seg .px-own { height: auto !important; min-height: 52px !important; flex-direction: column;
  gap: 1px !important; padding: 8px 6px !important; white-space: normal !important; }
.px-qam-seg-main { font-size: 15px; font-weight: 700; }
.px-qam-seg-sub { font-size: 11.5px; opacity: .75; }
.px-qam-color { display: flex; align-items: center; gap: 8px; margin: 10px 0 2px; flex-wrap: wrap; }
.px-qam-color .px-own { width: auto !important; flex: 1 1 0; }
.px-qam-lang { margin: 2px 0; }
.px-qam-lang-hint { font-size: 11.5px; opacity: .75; padding: 2px 2px 0; line-height: 1.35; }
.px-dot { width: 13px; height: 13px; border-radius: 50%; flex: none; border: 1px solid rgba(255,255,255,.4); }
.px-qam-msg { font-size: 13px; padding: 8px 2px 0; }

@media (prefers-reduced-motion: reduce) { .px-own { transition: none; } }
`;
