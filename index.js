const manifest = {"name":"Deck-Dub"};
const API_VERSION = 3;
const internalAPIConnection = window.__DECKY_SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED_deckyLoaderAPIInit;
if (!internalAPIConnection) {
    throw new Error('[@decky/api]: Failed to connect to the loader as as the loader API was not initialized. This is likely a bug in Decky Loader.');
}
let api;
try {
    api = internalAPIConnection.connect(API_VERSION, manifest.name);
}
catch {
    api = internalAPIConnection.connect(1, manifest.name);
    console.warn(`[@decky/api] Requested API version ${API_VERSION} but the running loader only supports version 1. Some features may not work.`);
}
if (api._version != API_VERSION) {
    console.warn(`[@decky/api] Requested API version ${API_VERSION} but the running loader only supports version ${api._version}. Some features may not work.`);
}
const callable = api.callable;
const addEventListener = api.addEventListener;
const removeEventListener = api.removeEventListener;
const routerHook = api.routerHook;
const toaster = api.toaster;
const definePlugin = (fn) => {
    return (...args) => {
        return fn(...args);
    };
};

var DefaultContext = {
  color: undefined,
  size: undefined,
  className: undefined,
  style: undefined,
  attr: undefined
};
var IconContext = SP_REACT.createContext && /*#__PURE__*/SP_REACT.createContext(DefaultContext);

var _excluded = ["attr", "size", "title"];
function _objectWithoutProperties(e, t) { if (null == e) return {}; var o, r, i = _objectWithoutPropertiesLoose(e, t); if (Object.getOwnPropertySymbols) { var n = Object.getOwnPropertySymbols(e); for (r = 0; r < n.length; r++) o = n[r], -1 === t.indexOf(o) && {}.propertyIsEnumerable.call(e, o) && (i[o] = e[o]); } return i; }
function _objectWithoutPropertiesLoose(r, e) { if (null == r) return {}; var t = {}; for (var n in r) if ({}.hasOwnProperty.call(r, n)) { if (-1 !== e.indexOf(n)) continue; t[n] = r[n]; } return t; }
function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
function ownKeys(e, r) { var t = Object.keys(e); if (Object.getOwnPropertySymbols) { var o = Object.getOwnPropertySymbols(e); r && (o = o.filter(function (r) { return Object.getOwnPropertyDescriptor(e, r).enumerable; })), t.push.apply(t, o); } return t; }
function _objectSpread(e) { for (var r = 1; r < arguments.length; r++) { var t = null != arguments[r] ? arguments[r] : {}; r % 2 ? ownKeys(Object(t), true).forEach(function (r) { _defineProperty(e, r, t[r]); }) : Object.getOwnPropertyDescriptors ? Object.defineProperties(e, Object.getOwnPropertyDescriptors(t)) : ownKeys(Object(t)).forEach(function (r) { Object.defineProperty(e, r, Object.getOwnPropertyDescriptor(t, r)); }); } return e; }
function _defineProperty(e, r, t) { return (r = _toPropertyKey(r)) in e ? Object.defineProperty(e, r, { value: t, enumerable: true, configurable: true, writable: true }) : e[r] = t, e; }
function _toPropertyKey(t) { var i = _toPrimitive(t, "string"); return "symbol" == typeof i ? i : i + ""; }
function _toPrimitive(t, r) { if ("object" != typeof t || !t) return t; var e = t[Symbol.toPrimitive]; if (void 0 !== e) { var i = e.call(t, r); if ("object" != typeof i) return i; throw new TypeError("@@toPrimitive must return a primitive value."); } return ("string" === r ? String : Number)(t); }
function Tree2Element(tree) {
  return tree && tree.map((node, i) => /*#__PURE__*/SP_REACT.createElement(node.tag, _objectSpread({
    key: i
  }, node.attr), Tree2Element(node.child)));
}
function GenIcon(data) {
  return props => /*#__PURE__*/SP_REACT.createElement(IconBase, _extends({
    attr: _objectSpread({}, data.attr)
  }, props), Tree2Element(data.child));
}
function IconBase(props) {
  var elem = conf => {
    var attr = props.attr,
      size = props.size,
      title = props.title,
      svgProps = _objectWithoutProperties(props, _excluded);
    var computedSize = size || conf.size || "1em";
    var className;
    if (conf.className) className = conf.className;
    if (props.className) className = (className ? className + " " : "") + props.className;
    return /*#__PURE__*/SP_REACT.createElement("svg", _extends({
      stroke: "currentColor",
      fill: "currentColor",
      strokeWidth: "0"
    }, conf.attr, attr, svgProps, {
      className: className,
      style: _objectSpread(_objectSpread({
        color: props.color || conf.color
      }, conf.style), props.style),
      height: computedSize,
      width: computedSize,
      xmlns: "http://www.w3.org/2000/svg"
    }), title && /*#__PURE__*/SP_REACT.createElement("title", null, title), props.children);
  };
  return IconContext !== undefined ? /*#__PURE__*/SP_REACT.createElement(IconContext.Consumer, null, conf => elem(conf)) : elem(DefaultContext);
}

// THIS FILE IS AUTO GENERATED
function FaLanguage (props) {
  return GenIcon({"attr":{"viewBox":"0 0 640 512"},"child":[{"tag":"path","attr":{"d":"M152.1 236.2c-3.5-12.1-7.8-33.2-7.8-33.2h-.5s-4.3 21.1-7.8 33.2l-11.1 37.5H163zM616 96H336v320h280c13.3 0 24-10.7 24-24V120c0-13.3-10.7-24-24-24zm-24 120c0 6.6-5.4 12-12 12h-11.4c-6.9 23.6-21.7 47.4-42.7 69.9 8.4 6.4 17.1 12.5 26.1 18 5.5 3.4 7.3 10.5 4.1 16.2l-7.9 13.9c-3.4 5.9-10.9 7.8-16.7 4.3-12.6-7.8-24.5-16.1-35.4-24.9-10.9 8.7-22.7 17.1-35.4 24.9-5.8 3.5-13.3 1.6-16.7-4.3l-7.9-13.9c-3.2-5.6-1.4-12.8 4.2-16.2 9.3-5.7 18-11.7 26.1-18-7.9-8.4-14.9-17-21-25.7-4-5.7-2.2-13.6 3.7-17.1l6.5-3.9 7.3-4.3c5.4-3.2 12.4-1.7 16 3.4 5 7 10.8 14 17.4 20.9 13.5-14.2 23.8-28.9 30-43.2H412c-6.6 0-12-5.4-12-12v-16c0-6.6 5.4-12 12-12h64v-16c0-6.6 5.4-12 12-12h16c6.6 0 12 5.4 12 12v16h64c6.6 0 12 5.4 12 12zM0 120v272c0 13.3 10.7 24 24 24h280V96H24c-13.3 0-24 10.7-24 24zm58.9 216.1L116.4 167c1.7-4.9 6.2-8.1 11.4-8.1h32.5c5.1 0 9.7 3.3 11.4 8.1l57.5 169.1c2.6 7.8-3.1 15.9-11.4 15.9h-22.9a12 12 0 0 1-11.5-8.6l-9.4-31.9h-60.2l-9.1 31.8c-1.5 5.1-6.2 8.7-11.5 8.7H70.3c-8.2 0-14-8.1-11.4-15.9z"},"child":[]}]})(props);
}function FaKey (props) {
  return GenIcon({"attr":{"viewBox":"0 0 512 512"},"child":[{"tag":"path","attr":{"d":"M512 176.001C512 273.203 433.202 352 336 352c-11.22 0-22.19-1.062-32.827-3.069l-24.012 27.014A23.999 23.999 0 0 1 261.223 384H224v40c0 13.255-10.745 24-24 24h-40v40c0 13.255-10.745 24-24 24H24c-13.255 0-24-10.745-24-24v-78.059c0-6.365 2.529-12.47 7.029-16.971l161.802-161.802C163.108 213.814 160 195.271 160 176 160 78.798 238.797.001 335.999 0 433.488-.001 512 78.511 512 176.001zM336 128c0 26.51 21.49 48 48 48s48-21.49 48-48-21.49-48-48-48-48 21.49-48 48z"},"child":[]}]})(props);
}

const ping = callable("ping");
const getSettings = callable("get_settings");
const getModels = callable("get_models");
const saveSettings = callable("set_settings");
const translateText = callable("translate");
const testTranslation = callable("test_translation");
const diagnoseCapture = callable("diagnose_capture");
const captureNow = callable("capture_now");
const getLastCapture = callable("get_last_capture");
const ocrStatus = callable("ocr_status");
const ocrInstall = callable("ocr_install");
const ocrRead = callable("ocr_read");
const ocrDetectRegions = callable("ocr_detect_regions");
const ocrDetectLang = callable("ocr_detect_lang");
const ocrInstallFamily = callable("ocr_install_family");
const getRegions = callable("get_regions");
const saveRegions = callable("save_regions");
const ocrRemove = callable("ocr_remove");
const autoStart = callable("auto_start");
const autoStop = callable("auto_stop");
const gameExited = callable("game_exited");
const autoStatus = callable("auto_status");
callable("translate_region_now");
callable("screen_translate");
const getScreenResult = callable("get_screen_result");
const getShortcut = callable("get_shortcut");
const setShortcut = callable("set_shortcut");
const clearShortcut = callable("clear_shortcut");
const setShortcutEnabled = callable("set_shortcut_enabled");
const setShortcutRecording = callable("set_shortcut_recording");
const shortcutToggle = callable("shortcut_toggle");
const getOverlay = callable("get_overlay");
callable("set_overlay");
const setOverlayConfiguring = callable("set_overlay_configuring");
const setOverlayQam = callable("set_overlay_qam");
const setOverlayComposition = callable("set_overlay_composition");
const mangoStatus = callable("mango_status");

const PT = {
    app: "Deck-Dub", open: "Abrir página", close: "Fechar", back: "Voltar", sign: "by Havok027",
    lang_label: "Idioma de destino", lang_value: "Português (Brasil)",
    sec_gemini: "Gemini (principal)", sec_or: "OpenRouter (cotas extras, opcional)", sec_google: "Último recurso",
    howto: "1) Toque em Obter chave e entre com sua conta Google. 2) Crie a chave e toque em copiar. 3) Volte aqui e toque em Colar.",
    howto_or: "Crie uma conta grátis, gere uma chave, copie e toque em Colar. Dá cota extra em modelos gratuitos.",
    api_key: "Chave de API do Gemini", or_key: "Chave de API do OpenRouter", api_key_ph: "Cole a chave aqui",
    key_saved: "Chave salva (…{hint}). Digite outra para trocar.", key_none: "Nenhuma chave salva.",
    get_key: "Obter chave", paste: "Colar e salvar", remove_key: "Remover chave", key_removed: "Chave removida",
    paste_fail: "Não consegui ler a área de transferência. Digite a chave no campo.",
    paste_bad: "O texto copiado não parece uma chave.", pasted: "Chave salva",
    model: "Modelo do Gemini", model_auto: "Automático (do mais inteligente ao mais leve)",
    model_desc: "Se a cota de um modelo acabar, o próximo da lista assume sozinho.",
    fallback: "Usar Google grátis se tudo falhar",
    save: "Salvar", saved: "Configurações salvas", test: "Testar", testing: "Testando...",
    test_ok: "Funcionou em {ms} ms ({service})", test_fail: "Falhou: {error}",
    err_no_key: "informe uma chave", err_invalid_key: "chave inválida", err_quota: "limite de uso atingido em todos os modelos",
    err_network: "sem conexão com a internet", err_timeout: "tempo esgotado", err_ssl: "falha no certificado de segurança", err_model: "modelo não encontrado",
    err_bad_request: "pedido recusado pelo serviço", err_server: "serviço indisponível", err_empty: "resposta vazia",
    err_empty_text: "texto vazio", err_key_format: "formato de chave inválido", err_unknown: "erro desconhecido",
    ocr_lang: "Idioma do texto", rg_open: "Áreas de texto", rg_title: "Áreas de texto",
    rg_game: "Jogo: {name}", rg_default: "Padrão (nenhum jogo aberto)", rg_region: "Área {n}",
    rg_add: "Adicionar", rg_del: "Excluir", rg_detect_sub: "Detectar legenda", rg_test: "Testar área",
    rg_detect_lang: "Detectar idioma", rg_save: "Salvar", rg_saved: "Áreas salvas", rg_none: "Nenhuma área. Toque em +.",
    rg_need_capture: "Sem foto da tela ainda. Tire a foto (volte ao jogo e espere) ou siga o guia.", rg_need_ocr: "Use \"Configurar este jogo\" no menu rápido para instalar o leitor de texto.",
    rg_x: "Posição horizontal (%)", rg_y: "Posição vertical (%)", rg_w: "Largura (%)", rg_h: "Altura (%)",
    rg_lang: "Idioma do texto", rg_auto: "Automático", rg_interval: "Verificar a cada (s)", rg_enabled: "Ler esta área",
    rg_cost: "Custo estimado: {total} de {budget}", rg_download: "Baixar modelo ({mb} MB)", rg_downloading: "Baixando modelo...",
    rg_found: "{n} áreas de texto encontradas e marcadas", rg_found_none: "Nenhum texto encontrado. Deixe o texto aparecer na tela, tire outra foto e tente de novo.",
    rg_lang_best: "Idioma detectado: {lang}", rg_lang_none: "Não consegui reconhecer o idioma nesta região.", rg_max: "Limite de regiões atingido.",
    rg_lines: "{n} linhas em {ms} ms", rg_nolines: "Nenhum texto encontrado.", rg_move: "Mover", rg_size: "Tamanho", rg_step: "Passo: {n}%", rg_adv: "Avançado", rg_adv_hide: "Ocultar avançado", rg_unsaved: "Há alterações sem salvar.",
    warn_max_regions: "Limite de regiões: as extras foram removidas.",
    warn_budget: "Custo acima do teto: a verificação das regiões mais caras foi espaçada.",
    err_lang_missing: "modelo deste idioma não instalado", err_few_langs: "instale ao menos 2 idiomas para detectar", err_models_failed: "falha ao baixar os modelos (veja o log)",
    ocr_title: "Leitor de texto", ocr_st_none: "Não instalado", ocr_st_installing: "Instalando: {step}", ocr_st_ready: "Pronto para ler texto", ocr_st_error: "Erro: {error}",
    ocr_install: "Instalar leitor de texto", ocr_read: "Ler texto da captura", ocr_remove: "Remover OCR",
    ocr_hint: "A instalação baixa algumas centenas de MB e pode levar alguns minutos. Mantenha o aparelho ligado e conectado.",
    ocr_lines: "{n} linhas em {ms} ms", ocr_nolines: "Nenhum texto encontrado.", ocr_reading: "Lendo...",
    step_python: "verificando o Python", step_pip: "preparando o pip", step_packages: "baixando e instalando pacotes", step_opencv: "ajustando o OpenCV", step_models: "baixando modelos e testando",
    err_no_python: "Python do sistema não encontrado", err_no_space: "pouco espaço em disco", err_pip_failed: "não consegui preparar o pip",
    err_install_failed: "falha ao instalar os pacotes (veja o log)", err_selftest_failed: "instalou, mas o OCR não iniciou (veja o log)",
    err_not_ready: "OCR não instalado", err_no_capture: "faça uma captura primeiro", err_ocr_failed: "falha ao ler o texto",
    cap_open: "Teste de captura", cap_title: "Teste de captura", cap_5: "Capturar em 5 s", cap_10: "Capturar em 10 s", cap_refresh: "Atualizar",
    cap_started: "Volte ao jogo. A foto sai em {s} s e um aviso aparece.", cap_busy: "Já existe uma captura em andamento.", cap_busy_retry: "Captura em andamento; tente de novo em {s} s.", cap_retry: "Tentar tirar a foto de novo", cap_detail: "Detalhe: {detail}",
    cap_diag: "Diagnóstico", cap_last: "Última captura", cap_none: "Nenhuma captura ainda.",
    cap_ok: "Capturou {w}x{h} em {ms} ms ({method})", cap_fail: "Falhou: {error}", toast_ok: "Foto do jogo capturada", toast_fail: "Falha ao capturar a tela",
    err_no_gst: "GStreamer não encontrado", err_no_node: "fluxo do Gamescope não encontrado (só existe no modo Jogo)", err_gst_failed: "não foi possível capturar o quadro",
    guide_open: "Configurar este jogo",
    guide_title: "Configurar este jogo",
    adv_menu: "Avançado",
    set_open: "Chaves e modelo",
    g_step: "Passo {n} de 4 · {name}",
    g_s1: "Preparar",
    g_s2: "Foto da tela",
    g_s3: "Textos",
    g_next: "Avançar",
    g_prev: "Voltar passo",
    g_done: "Concluir",
    g_s1_hint: "O leitor de texto roda só no aparelho. Instale uma vez.",
    g_reader_ok: "Leitor de texto pronto",
    g_reader_no: "Leitor de texto não instalado",
    g_cap_ok: "Captura de tela pronta",
    g_cap_no: "Captura de tela indisponível (só funciona no modo Jogo)",
    g_s2_hint: "Abra o jogo com a legenda visível. Toque em Tirar foto, volte ao jogo e espere o aviso.",
    g_shoot: "Tirar foto em 5 s",
    g_refresh: "Atualizar foto",
    g_no_photo: "Ainda sem foto.",
    g_photo_ok: "Foto pronta.",
    g_s3_hint: "Toque em Achar textos: cada escrita vira uma box rente ao texto, lida e traduzida separadamente no automático. Ajuste depois se precisar.",
    g_suggest: "Achar textos na tela",
    g_default_area: "Usar parte de baixo",
    g_adjust: "Ajustar posição",
    g_area_saved: "Área salva.",
    g_area_none: "Nenhuma área marcada ainda.",
    g_run: "Testar tudo",
    g_running: "Testando...",
    g_t_photo: "Foto",
    g_t_read: "Texto lido",
    g_t_tr: "Tradução",
    g_t_ok: "Pronto! Este jogo está configurado.",
    g_t_fail: "Algo falhou. Volte ao passo indicado e tente de novo.",
    g_t_nolines: "nenhum texto encontrado na área (ajuste a posição)",
    auto_open: "Tradução automática",
    auto_title: "Tradução automática",
    auto_on: "Ligar",
    auto_off: "Desligar",
    auto_running: "Ligada",
    auto_stopped: "Desligada",
    auto_paused_battery: "pausada: bateria baixa",
    auto_stats: "Leituras: {ocr} · Traduções: {tr} · Do cache: {cache}",
    auto_saved: "Chamadas evitadas: {n} (sem mudança, sem texto, repetidas ou do cache)",
    auto_orig: "Original",
    auto_tr: "Tradução",
    auto_waiting: "aguardando",
    auto_st_idle: "sem mudança",
    auto_st_changing: "mudando",
    auto_st_read: "lido",
    auto_st_no_text: "sem texto",
    auto_next: "próxima verificação em {s} s",
    auto_found_none: "Nenhum texto encontrado. Nada foi enviado para tradução.",
    auto_cached: "do cache",
    auto_hint: "Cada região é capturada e cada box é traduzida separadamente, rente à escrita. O texto só vai para tradução quando o leitor encontra palavras.",
    auto_battery: "Bateria {pct}%",
    auto_none: "Nenhuma área marcada. Use \"Configurar este jogo\".",
    g_open_auto: "Abrir tradução automática",
    g_s5: "Testar",
    g_s5_hint: "Um toque lê as boxes da área e traduz cada uma separadamente.",
    err_no_auto_regions: "nenhuma região ativada (use Configurar este jogo)",
    err_no_size: "tamanho da tela desconhecido",
    err_rate: "limite de traduções por minuto",
    rg_find: "Achar textos na tela",
    rg_finding: "Procurando...",
    rg_found_dup: "Os textos encontrados já estavam marcados.",
    rg_grp_pos: "Posição e tamanho",
    rg_grp_when: "Quando ler",
    rg_grp_lang: "Idioma do texto",
    rg_jump: "Salto das setas",
    rg_j1: "Fino",
    rg_j2: "Médio",
    rg_j3: "Grande",
    rg_jump_hint: "Cada toque nas setas muda {n}% da tela. Use Fino para ajustes pequenos.",
    rg_when_auto: "Automático: lê sozinho quando o texto muda, box a box. Com a cena parada, a verificação se espaça sozinha.",
    rg_interval_hint: "Menor reage mais rápido, mas gasta mais bateria.",
    rg_lang_hint: "Idioma em que o texto do jogo está escrito.",
    rg_found_replaced: "{n} áreas de texto encontradas. As anteriores foram substituídas.",
    scr_btn: "Traduzir tela agora",
    scr_last: "Ver última tradução",
    scr_close_menu: "Feche o menu: a foto sai em {s} s",
    scr_working: "Traduzindo a tela...",
    scr_ready: "Tradução pronta: {n} textos. Toque para abrir.",
    scr_empty: "Nenhum texto encontrado nas áreas marcadas.",
    ovl_hide: "Ver original",
    ovl_show: "Ver tradução",
    ovl_close: "Fechar",
    ovl_none: "Ainda não há tradução. Use \"Traduzir tela agora\" no menu rápido.",
    ovl_nopic: "Não consegui mostrar a imagem da tela. Estas são as traduções:",
    sc_open: "Atalho de botão",
    sc_title: "Atalho de botão",
    sc_hint: "Grave exatamente 2 botões juntos (por exemplo LB + RB) e solte. Durante o jogo, a combinação liga/desliga o tradutor.",
    sc_api_ok: "O Steam envia os botões ao plugin.",
    sc_unsupported: "Este aparelho não envia os botões ao plugin. Use o menu rápido.",
    sc_none: "Nenhum atalho gravado.",
    sc_current: "Atalho gravado: {n} botões.",
    sc_live: "Botões agora: {m} (eventos: {n})",
    sc_fired: "Atalho acionado {n}x.",
    sc_record: "Gravar atalho",
    sc_waiting: "Segure os botões e solte...",
    sc_clear: "Limpar atalho",
    sc_recording: "Segure a combinação e solte tudo.",
    sc_timeout: "Tempo esgotado. Tente de novo.",
    sc_saved: "Atalho salvo ({n} botões).",
    sc_many: "Atalho salvo com {n} botões. Prefira 2 ou 3.",
    sc_cleared: "Atalho removido.",
    err_no_regions: "nenhuma área de texto marcada (use Configurar este jogo)",
    err_busy: "já está traduzindo",
    err_no_screen: "ainda não há tradução",
    sc_act_auto: "O atalho liga/desliga a tradução automática.",
    sc_turned_on: "Tradução automática ligada",
    sc_turned_off: "Tradução automática desligada",
    sc_alt_hint: "Se o Steam não entregar os botões, grave um atalho alternativo: o plugin lê direto do aparelho.",
    sc_alt_record: "Gravar alternativo",
    sc_alt_clear: "Limpar alternativo",
    sc_alt_wait: "Aperte e solte os botões...",
    sc_alt_saved: "Alternativo salvo ({n} botões).",
    sc_alt_none: "Nenhum atalho alternativo.",
    sc_alt_have: "Alternativo gravado: {n} botões.",
    sc_current_combo: "Combinação atual: {combo}",
    sc_saved_combo: "Atalho salvo: {combo}.",
    sc_record_other: "Gravar outra combinação",
    sc_cancel: "Cancelar gravação",
    sc_count: "Aperte exatamente 2 botões juntos. Tente de novo.",
    sc_waiting_count: "Aperte os 2 botões juntos e solte… ({n}s)",
    sc_enabled: "Atalho ativado",
    sc_enabled_sub: "A combinação liga/desliga o tradutor.",
    sc_coverage_ok: "Leitura em jogo ativa para esta combinação.",
    sc_coverage_search: "Procurando o controle para leitura em jogo…",
    sc_coverage_warn: "Esta combinação não é lida em jogo (ex.: L3/R3). Grave outra para usar durante o jogo.",
    qam_shortcut_record: "Gravar atalho",
    ovl_sec: "Tela por cima do jogo",
    ovl_enable: "Mostrar tradução por cima do jogo",
    ovl_phase_off: "Aguardando a tradução automática",
    ovl_phase_ui: "Camada do Steam por cima do jogo (sem QAM)",
    ovl_phase_A: "Fase A (sem composição do Steam — só com o menu aberto)",
    ovl_phase_B: "Fase B (camada do sistema — por cima do jogo)",
    ovl_hint: "Sempre ligada com a tradução automática: as boxes aparecem por cima do jogo, sem abrir o menu rápido.",
    mg_sec: "MangoHud (sem gastar tokens)",
    mg_check: "Verificar",
    mg_found: "Log: {file} (há {s} s)",
    mg_stats: "FPS {fps} · CPU {cpu}% · GPU {gpu}%",
    mg_none: "Nenhum log recente do MangoHud. Nas opções de inicialização do jogo, use:",
    mg_dir: "Crie a pasta antes com: mkdir -p /tmp/MangoHud",
    auto_boxes: "{n} box(es)",
    ovl_phase_a_warn: "Atenção: o Steam não expôs a composição e a camada do sistema falhou ({e}); assim a tradução só aparece com o menu rápido (QAM) aberto. Tentando de novo.",
    warn_fullscreen_disabled: "Região de tela cheia desativada: use Achar textos para criar boxes rentes às escritas.",
    qam_shortcut: "Atalho", qam_active: "Tradutor Ativo", qam_on: "LIGADO", qam_off: "DESLIGADO", qam_starting: "LIGANDO…", qam_stopping: "DESLIGANDO…", qam_wait: "Aguarde concluir…",
    qam_press_off: "Pressione para desligar", qam_press_on: "Pressione para ligar",
    mode_sec: "Modo de tradução", mode_manual: "Manual", mode_manual_sub: "(Legendas fixas)",
    mode_auto: "Automático", mode_auto_sub: "(Legendas ao vivo)", mode_auto_card: "Modo Automático",
    capture_time: "Tempo de captura: {s} s", capture_less: "Menos atraso", capture_mid: "Equilibrado",
    capture_more: "Mais bateria", capture_balanced: "{s} s (Equilibrado)",
    adjust_areas: "Ajustar áreas", adjust_areas_sub: "Regiões fixas de leitura",
    box_sec: "Ajuste das legendas", box_opacity: "Opacidade do fundo: {n}%",
    box_opacity_hint: "Fundo escuro para leitura", box_size: "Tamanho do texto: {n}px",
    box_small: "Pequeno", box_medium: "Médio", box_large: "Grande",
    box_color: "Cor do texto:", color_white: "Branco", color_yellow: "Amarelo",
    box_margin: "Margem da caixa: {n}px", cfg_sec: "Configuração",
    api_open: "Configurar Chave API", api_sub: "Gemini / OpenRouter",
    lang_sec: "Idioma do jogo", lang_game: "Idioma do texto",
    lang_hint: "Vale para o automático e para áreas novas do manual. Modelo não baixado precisa baixar uma vez.",
    lang_download: "Baixar modelo ({mb} MB)", lang_downloading: "Baixando modelo...",
    lang_download_err: "Falha ao baixar o modelo. Veja a conexão e tente de novo.",
    lang_ready: "Modelo pronto neste aparelho.",
    qam_hint_boxes: "As legendas aparecem sobre o jogo ao fechar o menu rápido. Ao sair do jogo, o tradutor desativa sozinho.",
    qam_status: "{phase} · Leituras {reads} · Boxes {boxes}",
};
const EN = {
    app: "Deck-Dub", open: "Open page", close: "Close", back: "Back", sign: "by Havok027",
    lang_label: "Target language", lang_value: "Portuguese (Brazil)",
    sec_gemini: "Gemini (main)", sec_or: "OpenRouter (extra quota, optional)", sec_google: "Last resort",
    howto: "1) Tap Get key and sign in with your Google account. 2) Create the key and tap copy. 3) Come back and tap Paste.",
    howto_or: "Create a free account, generate a key, copy it and tap Paste. Gives extra quota on free models.",
    api_key: "Gemini API key", or_key: "OpenRouter API key", api_key_ph: "Paste the key here",
    key_saved: "Key saved (…{hint}). Type another to replace it.", key_none: "No key saved.",
    get_key: "Get key", paste: "Paste and save", remove_key: "Remove key", key_removed: "Key removed",
    paste_fail: "Could not read the clipboard. Type the key in the field.",
    paste_bad: "The copied text does not look like a key.", pasted: "Key saved",
    model: "Gemini model", model_auto: "Automatic (smartest to lightest)",
    model_desc: "If a model runs out of quota, the next one on the list takes over.",
    fallback: "Use free Google if everything fails",
    save: "Save", saved: "Settings saved", test: "Test", testing: "Testing...",
    test_ok: "Worked in {ms} ms ({service})", test_fail: "Failed: {error}",
    err_no_key: "enter a key", err_invalid_key: "invalid key", err_quota: "usage limit reached on all models",
    err_network: "no internet connection", err_timeout: "timed out", err_ssl: "security certificate failure", err_model: "model not found",
    err_bad_request: "request rejected by the service", err_server: "service unavailable", err_empty: "empty response",
    err_empty_text: "empty text", err_key_format: "invalid key format", err_unknown: "unknown error",
    ocr_lang: "Text language", rg_open: "Text areas", rg_title: "Text areas",
    rg_game: "Game: {name}", rg_default: "Default (no game open)", rg_region: "Area {n}",
    rg_add: "Add", rg_del: "Delete", rg_detect_sub: "Detect subtitle", rg_test: "Test area",
    rg_detect_lang: "Detect language", rg_save: "Save", rg_saved: "Areas saved", rg_none: "No areas. Tap +.",
    rg_need_capture: "No screen photo yet. Take the photo (go back to the game and wait) or follow the guide.", rg_need_ocr: "Use \"Set up this game\" in the quick menu to install the text reader.",
    rg_x: "Horizontal position (%)", rg_y: "Vertical position (%)", rg_w: "Width (%)", rg_h: "Height (%)",
    rg_lang: "Text language", rg_auto: "Automatic", rg_interval: "Check every (s)", rg_enabled: "Read this area",
    rg_cost: "Estimated cost: {total} of {budget}", rg_download: "Download model ({mb} MB)", rg_downloading: "Downloading model...",
    rg_found: "{n} text areas found and marked", rg_found_none: "No text found. Let the text appear on screen, take another photo and try again.",
    rg_lang_best: "Detected language: {lang}", rg_lang_none: "Could not recognize the language in this region.", rg_max: "Region limit reached.",
    rg_lines: "{n} lines in {ms} ms", rg_nolines: "No text found.", rg_move: "Move", rg_size: "Size", rg_step: "Step: {n}%", rg_adv: "Advanced", rg_adv_hide: "Hide advanced", rg_unsaved: "There are unsaved changes.",
    warn_max_regions: "Region limit: extra ones were removed.",
    warn_budget: "Cost above the cap: checking of the costliest regions was spaced out.",
    err_lang_missing: "model for this language is not installed", err_few_langs: "install at least 2 languages to detect", err_models_failed: "failed to download the models (see the log)",
    ocr_title: "Text reader", ocr_st_none: "Not installed", ocr_st_installing: "Installing: {step}", ocr_st_ready: "Ready to read text", ocr_st_error: "Error: {error}",
    ocr_install: "Install text reader", ocr_read: "Read text from capture", ocr_remove: "Remove OCR",
    ocr_hint: "The install downloads a few hundred MB and may take several minutes. Keep the device on and connected.",
    ocr_lines: "{n} lines in {ms} ms", ocr_nolines: "No text found.", ocr_reading: "Reading...",
    step_python: "checking Python", step_pip: "preparing pip", step_packages: "downloading and installing packages", step_opencv: "adjusting OpenCV", step_models: "downloading models and testing",
    err_no_python: "system Python not found", err_no_space: "low disk space", err_pip_failed: "could not prepare pip",
    err_install_failed: "package install failed (see the log)", err_selftest_failed: "installed, but OCR did not start (see the log)",
    err_not_ready: "OCR not installed", err_no_capture: "capture first", err_ocr_failed: "failed to read the text",
    cap_open: "Capture test", cap_title: "Capture test", cap_5: "Capture in 5 s", cap_10: "Capture in 10 s", cap_refresh: "Refresh",
    cap_started: "Go back to the game. The picture is taken in {s} s and a notice appears.", cap_busy: "A capture is already running.", cap_busy_retry: "Capture running; try again in {s} s.", cap_retry: "Try taking the photo again", cap_detail: "Detail: {detail}",
    cap_diag: "Diagnostics", cap_last: "Last capture", cap_none: "No capture yet.",
    cap_ok: "Captured {w}x{h} in {ms} ms ({method})", cap_fail: "Failed: {error}", toast_ok: "Game picture captured", toast_fail: "Screen capture failed",
    err_no_gst: "GStreamer not found", err_no_node: "Gamescope stream not found (only exists in Game Mode)", err_gst_failed: "could not capture the frame",
    guide_open: "Set up this game",
    guide_title: "Set up this game",
    adv_menu: "Advanced",
    set_open: "Keys and model",
    g_step: "Step {n} of 4 · {name}",
    g_s1: "Prepare",
    g_s2: "Screen photo",
    g_s3: "Texts",
    g_next: "Next",
    g_prev: "Previous",
    g_done: "Finish",
    g_s1_hint: "The text reader runs only on the device. Install it once.",
    g_reader_ok: "Text reader ready",
    g_reader_no: "Text reader not installed",
    g_cap_ok: "Screen capture ready",
    g_cap_no: "Screen capture unavailable (only works in Game Mode)",
    g_s2_hint: "Open the game with the subtitle visible. Tap Take photo, go back to the game and wait for the notice.",
    g_shoot: "Take photo in 5 s",
    g_refresh: "Refresh photo",
    g_no_photo: "No photo yet.",
    g_photo_ok: "Photo ready.",
    g_s3_hint: "Tap Find text: each piece of writing becomes a box tight around the text, read and translated separately in automatic mode. Adjust afterwards if needed.",
    g_suggest: "Find text on screen",
    g_default_area: "Use bottom of screen",
    g_adjust: "Adjust position",
    g_area_saved: "Area saved.",
    g_area_none: "No area marked yet.",
    g_run: "Test everything",
    g_running: "Testing...",
    g_t_photo: "Photo",
    g_t_read: "Text read",
    g_t_tr: "Translation",
    g_t_ok: "Done! This game is set up.",
    g_t_fail: "Something failed. Go back to the indicated step and try again.",
    g_t_nolines: "no text found in the area (adjust the position)",
    auto_open: "Automatic translation",
    auto_title: "Automatic translation",
    auto_on: "Turn on",
    auto_off: "Turn off",
    auto_running: "On",
    auto_stopped: "Off",
    auto_paused_battery: "paused: low battery",
    auto_stats: "Reads: {ocr} · Translations: {tr} · From cache: {cache}",
    auto_saved: "Calls avoided: {n} (no change, no text, repeated or cached)",
    auto_orig: "Original",
    auto_tr: "Translation",
    auto_waiting: "waiting",
    auto_st_idle: "no change",
    auto_st_changing: "changing",
    auto_st_read: "read",
    auto_st_no_text: "no text",
    auto_next: "next check in {s} s",
    auto_found_none: "No text found. Nothing was sent for translation.",
    auto_cached: "from cache",
    auto_hint: "Each region is captured and each box is translated separately, tight around the writing. Text is only sent for translation when the reader finds words.",
    auto_battery: "Battery {pct}%",
    auto_none: "No area marked. Use \"Set up this game\".",
    g_open_auto: "Open automatic translation",
    g_s5: "Test",
    g_s5_hint: "One tap reads the area boxes and translates each one separately.",
    err_no_auto_regions: "no enabled region (use Set up this game)",
    err_no_size: "screen size unknown",
    err_rate: "translations per minute limit",
    rg_find: "Find text on screen",
    rg_finding: "Searching...",
    rg_found_dup: "The texts found were already marked.",
    rg_grp_pos: "Position and size",
    rg_grp_when: "When to read",
    rg_grp_lang: "Text language",
    rg_jump: "Arrow jump",
    rg_j1: "Fine",
    rg_j2: "Medium",
    rg_j3: "Large",
    rg_jump_hint: "Each arrow tap changes {n}% of the screen. Use Fine for small adjustments.",
    rg_when_auto: "Automatic: reads by itself when the text changes, box by box. While the scene is still, checking spaces out by itself.",
    rg_interval_hint: "Lower reacts faster but uses more battery.",
    rg_lang_hint: "Language the game text is written in.",
    rg_found_replaced: "{n} text areas found. The previous ones were replaced.",
    scr_btn: "Translate screen now",
    scr_last: "View last translation",
    scr_close_menu: "Close the menu: the photo is taken in {s} s",
    scr_working: "Translating the screen...",
    scr_ready: "Translation ready: {n} texts. Tap to open.",
    scr_empty: "No text found in the marked areas.",
    ovl_hide: "Show original",
    ovl_show: "Show translation",
    ovl_close: "Close",
    ovl_none: "No translation yet. Use \"Translate screen now\" in the quick menu.",
    ovl_nopic: "Could not show the screen image. Here are the translations:",
    sc_open: "Button shortcut",
    sc_title: "Button shortcut",
    sc_hint: "Record exactly 2 buttons together (for example LB + RB), then release them. In game, the combination toggles the translator.",
    sc_api_ok: "Steam sends the buttons to the plugin.",
    sc_unsupported: "This device does not send buttons to the plugin. Use the quick menu.",
    sc_none: "No shortcut recorded.",
    sc_current: "Recorded shortcut: {n} buttons.",
    sc_live: "Buttons now: {m} (events: {n})",
    sc_fired: "Shortcut triggered {n}x.",
    sc_record: "Record shortcut",
    sc_waiting: "Hold the buttons and release...",
    sc_clear: "Clear shortcut",
    sc_recording: "Hold the combination and release everything.",
    sc_timeout: "Timed out. Try again.",
    sc_saved: "Shortcut saved ({n} buttons).",
    sc_many: "Shortcut saved with {n} buttons. Prefer 2 or 3.",
    sc_cleared: "Shortcut removed.",
    err_no_regions: "no text area marked (use Set up this game)",
    err_busy: "already translating",
    err_no_screen: "no translation yet",
    sc_act_auto: "The shortcut toggles automatic translation.",
    sc_turned_on: "Automatic translation on",
    sc_turned_off: "Automatic translation off",
    sc_alt_hint: "If Steam does not deliver the buttons, record an alternative shortcut: the plugin reads it straight from the device.",
    sc_alt_record: "Record alternative",
    sc_alt_clear: "Clear alternative",
    sc_alt_wait: "Press and release the buttons...",
    sc_alt_saved: "Alternative saved ({n} buttons).",
    sc_alt_none: "No alternative shortcut.",
    sc_alt_have: "Alternative recorded: {n} buttons.",
    sc_current_combo: "Current combination: {combo}",
    sc_saved_combo: "Shortcut saved: {combo}.",
    sc_record_other: "Record another combination",
    sc_cancel: "Cancel recording",
    sc_count: "Press exactly 2 buttons together. Try again.",
    sc_waiting_count: "Press the 2 buttons together and release… ({n}s)",
    sc_enabled: "Shortcut enabled",
    sc_enabled_sub: "The combination toggles the translator.",
    sc_coverage_ok: "In-game reading is active for this combination.",
    sc_coverage_search: "Looking for the controller for in-game reading…",
    sc_coverage_warn: "This combination is not read in game (e.g. L3/R3). Record another one for in-game use.",
    qam_shortcut_record: "Record shortcut",
    ovl_sec: "Overlay on the game",
    ovl_enable: "Show translation over the game",
    ovl_phase_off: "Waiting for automatic translation",
    ovl_phase_ui: "Steam layer over the game (no QAM needed)",
    ovl_phase_A: "Phase A (no Steam composition — only with the menu open)",
    ovl_phase_B: "Phase B (system layer — over the game)",
    ovl_hint: "Always on with automatic translation: the boxes appear over the game, without opening the quick menu.",
    mg_sec: "MangoHud (no tokens used)",
    mg_check: "Check",
    mg_found: "Log: {file} ({s} s ago)",
    mg_stats: "FPS {fps} · CPU {cpu}% · GPU {gpu}%",
    mg_none: "No recent MangoHud log. In the game's launch options, use:",
    mg_dir: "Create the folder first with: mkdir -p /tmp/MangoHud",
    auto_boxes: "{n} box(es)",
    ovl_phase_a_warn: "Warning: Steam did not expose composition and the system layer failed ({e}); like this the translation only appears with the quick menu (QAM) open. Retrying.",
    warn_fullscreen_disabled: "Full-screen region disabled: use Find text to create boxes tight around the writing.",
    qam_shortcut: "Shortcut", qam_active: "Translator Active", qam_on: "ON", qam_off: "OFF", qam_starting: "STARTING…", qam_stopping: "STOPPING…", qam_wait: "Please wait…",
    qam_press_off: "Press to turn off", qam_press_on: "Press to turn on",
    mode_sec: "Translation mode", mode_manual: "Manual", mode_manual_sub: "(Fixed subtitles)",
    mode_auto: "Automatic", mode_auto_sub: "(Live subtitles)", mode_auto_card: "Automatic Mode",
    capture_time: "Capture time: {s} s", capture_less: "Less delay", capture_mid: "Balanced",
    capture_more: "More battery", capture_balanced: "{s} s (Balanced)",
    adjust_areas: "Adjust areas", adjust_areas_sub: "Fixed reading regions",
    box_sec: "Subtitle adjustment", box_opacity: "Background opacity: {n}%",
    box_opacity_hint: "Dark background for reading", box_size: "Text size: {n}px",
    box_small: "Small", box_medium: "Medium", box_large: "Large",
    box_color: "Text color:", color_white: "White", color_yellow: "Yellow",
    box_margin: "Box margin: {n}px", cfg_sec: "Settings",
    api_open: "Configure API Key", api_sub: "Gemini / OpenRouter",
    lang_sec: "Game language", lang_game: "Text language",
    lang_hint: "Applies to automatic mode and to new manual areas. A model that is not downloaded must be downloaded once.",
    lang_download: "Download model ({mb} MB)", lang_downloading: "Downloading model...",
    lang_download_err: "Model download failed. Check the connection and try again.",
    lang_ready: "Model ready on this device.",
    qam_hint_boxes: "Subtitles appear over the game when you close the quick menu. Leaving the game turns the translator off by itself.",
    qam_status: "{phase} · Reads {reads} · Boxes {boxes}",
};
const ES = {
    app: "Deck-Dub", open: "Abrir página", close: "Cerrar", back: "Volver", sign: "by Havok027",
    lang_label: "Idioma de destino", lang_value: "Portugués (Brasil)",
    sec_gemini: "Gemini (principal)", sec_or: "OpenRouter (cuota extra, opcional)", sec_google: "Último recurso",
    howto: "1) Toca Obtener clave e inicia sesión con tu cuenta Google. 2) Crea la clave y toca copiar. 3) Vuelve aquí y toca Pegar.",
    howto_or: "Crea una cuenta gratis, genera una clave, cópiala y toca Pegar. Da cuota extra en modelos gratuitos.",
    api_key: "Clave de API de Gemini", or_key: "Clave de API de OpenRouter", api_key_ph: "Pega la clave aquí",
    key_saved: "Clave guardada (…{hint}). Escribe otra para cambiarla.", key_none: "Ninguna clave guardada.",
    get_key: "Obtener clave", paste: "Pegar y guardar", remove_key: "Quitar clave", key_removed: "Clave quitada",
    paste_fail: "No pude leer el portapapeles. Escribe la clave en el campo.",
    paste_bad: "El texto copiado no parece una clave.", pasted: "Clave guardada",
    model: "Modelo de Gemini", model_auto: "Automático (del más inteligente al más ligero)",
    model_desc: "Si un modelo agota su cuota, el siguiente de la lista toma el relevo.",
    fallback: "Usar Google gratis si todo falla",
    save: "Guardar", saved: "Ajustes guardados", test: "Probar", testing: "Probando...",
    test_ok: "Funcionó en {ms} ms ({service})", test_fail: "Falló: {error}",
    err_no_key: "indica una clave", err_invalid_key: "clave inválida", err_quota: "límite de uso alcanzado en todos los modelos",
    err_network: "sin conexión a internet", err_timeout: "tiempo agotado", err_ssl: "fallo del certificado de seguridad", err_model: "modelo no encontrado",
    err_bad_request: "solicitud rechazada por el servicio", err_server: "servicio no disponible", err_empty: "respuesta vacía",
    err_empty_text: "texto vacío", err_key_format: "formato de clave inválido", err_unknown: "error desconocido",
    ocr_lang: "Idioma del texto", rg_open: "Áreas de texto", rg_title: "Áreas de texto",
    rg_game: "Juego: {name}", rg_default: "Predeterminado (ningún juego abierto)", rg_region: "Área {n}",
    rg_add: "Añadir", rg_del: "Eliminar", rg_detect_sub: "Detectar subtítulo", rg_test: "Probar área",
    rg_detect_lang: "Detectar idioma", rg_save: "Guardar", rg_saved: "Áreas guardadas", rg_none: "Sin áreas. Toca +.",
    rg_need_capture: "Aún sin foto de pantalla. Toma la foto (vuelve al juego y espera) o sigue la guía.", rg_need_ocr: "Usa \"Configurar este juego\" en el menú rápido para instalar el lector de texto.",
    rg_x: "Posición horizontal (%)", rg_y: "Posición vertical (%)", rg_w: "Ancho (%)", rg_h: "Alto (%)",
    rg_lang: "Idioma del texto", rg_auto: "Automático", rg_interval: "Revisar cada (s)", rg_enabled: "Leer esta área",
    rg_cost: "Costo estimado: {total} de {budget}", rg_download: "Descargar modelo ({mb} MB)", rg_downloading: "Descargando modelo...",
    rg_found: "{n} áreas de texto encontradas y marcadas", rg_found_none: "No se encontró texto. Deja que el texto aparezca en pantalla, toma otra foto e inténtalo de nuevo.",
    rg_lang_best: "Idioma detectado: {lang}", rg_lang_none: "No pude reconocer el idioma en esta región.", rg_max: "Límite de regiones alcanzado.",
    rg_lines: "{n} líneas en {ms} ms", rg_nolines: "No se encontró texto.", rg_move: "Mover", rg_size: "Tamaño", rg_step: "Paso: {n}%", rg_adv: "Avanzado", rg_adv_hide: "Ocultar avanzado", rg_unsaved: "Hay cambios sin guardar.",
    warn_max_regions: "Límite de regiones: se quitaron las extras.",
    warn_budget: "Costo por encima del tope: se espacó la revisión de las regiones más caras.",
    err_lang_missing: "el modelo de este idioma no está instalado", err_few_langs: "instala al menos 2 idiomas para detectar", err_models_failed: "error al descargar los modelos (mira el registro)",
    ocr_title: "Lector de texto", ocr_st_none: "No instalado", ocr_st_installing: "Instalando: {step}", ocr_st_ready: "Listo para leer texto", ocr_st_error: "Error: {error}",
    ocr_install: "Instalar lector de texto", ocr_read: "Leer texto de la captura", ocr_remove: "Quitar OCR",
    ocr_hint: "La instalación descarga unos cientos de MB y puede tardar varios minutos. Mantén el equipo encendido y conectado.",
    ocr_lines: "{n} líneas en {ms} ms", ocr_nolines: "No se encontró texto.", ocr_reading: "Leyendo...",
    step_python: "comprobando Python", step_pip: "preparando pip", step_packages: "descargando e instalando paquetes", step_opencv: "ajustando OpenCV", step_models: "descargando modelos y probando",
    err_no_python: "Python del sistema no encontrado", err_no_space: "poco espacio en disco", err_pip_failed: "no pude preparar pip",
    err_install_failed: "falló la instalación de paquetes (mira el registro)", err_selftest_failed: "instaló, pero el OCR no arrancó (mira el registro)",
    err_not_ready: "OCR no instalado", err_no_capture: "haz una captura primero", err_ocr_failed: "error al leer el texto",
    cap_open: "Prueba de captura", cap_title: "Prueba de captura", cap_5: "Capturar en 5 s", cap_10: "Capturar en 10 s", cap_refresh: "Actualizar",
    cap_started: "Vuelve al juego. La foto se toma en {s} s y aparece un aviso.", cap_busy: "Ya hay una captura en curso.", cap_busy_retry: "Captura en curso; inténtalo en {s} s.", cap_retry: "Intentar tomar la foto de nuevo", cap_detail: "Detalle: {detail}",
    cap_diag: "Diagnóstico", cap_last: "Última captura", cap_none: "Aún no hay capturas.",
    cap_ok: "Capturó {w}x{h} en {ms} ms ({method})", cap_fail: "Falló: {error}", toast_ok: "Foto del juego capturada", toast_fail: "Error al capturar la pantalla",
    err_no_gst: "GStreamer no encontrado", err_no_node: "flujo de Gamescope no encontrado (solo existe en modo Juego)", err_gst_failed: "no se pudo capturar el fotograma",
    guide_open: "Configurar este juego",
    guide_title: "Configurar este juego",
    adv_menu: "Avanzado",
    set_open: "Claves y modelo",
    g_step: "Paso {n} de 4 · {name}",
    g_s1: "Preparar",
    g_s2: "Foto de pantalla",
    g_s3: "Textos",
    g_next: "Siguiente",
    g_prev: "Paso anterior",
    g_done: "Terminar",
    g_s1_hint: "El lector de texto funciona solo en el equipo. Instálalo una vez.",
    g_reader_ok: "Lector de texto listo",
    g_reader_no: "Lector de texto no instalado",
    g_cap_ok: "Captura de pantalla lista",
    g_cap_no: "Captura de pantalla no disponible (solo en modo Juego)",
    g_s2_hint: "Abre el juego con el subtítulo visible. Toca Tomar foto, vuelve al juego y espera el aviso.",
    g_shoot: "Tomar foto en 5 s",
    g_refresh: "Actualizar foto",
    g_no_photo: "Aún sin foto.",
    g_photo_ok: "Foto lista.",
    g_s3_hint: "Toca Buscar textos: cada texto se convierte en una caja ajustada a la escritura, leída y traducida por separado en automático. Ajústalas después si hace falta.",
    g_suggest: "Buscar textos en pantalla",
    g_default_area: "Usar parte inferior",
    g_adjust: "Ajustar posición",
    g_area_saved: "Área guardada.",
    g_area_none: "Aún no hay área marcada.",
    g_run: "Probar todo",
    g_running: "Probando...",
    g_t_photo: "Foto",
    g_t_read: "Texto leído",
    g_t_tr: "Traducción",
    g_t_ok: "¡Listo! Este juego está configurado.",
    g_t_fail: "Algo falló. Vuelve al paso indicado e inténtalo de nuevo.",
    g_t_nolines: "no se encontró texto en el área (ajusta la posición)",
    auto_open: "Traducción automática",
    auto_title: "Traducción automática",
    auto_on: "Activar",
    auto_off: "Desactivar",
    auto_running: "Activada",
    auto_stopped: "Desactivada",
    auto_paused_battery: "en pausa: batería baja",
    auto_stats: "Lecturas: {ocr} · Traducciones: {tr} · Del caché: {cache}",
    auto_saved: "Llamadas evitadas: {n} (sin cambio, sin texto, repetidas o del caché)",
    auto_orig: "Original",
    auto_tr: "Traducción",
    auto_waiting: "esperando",
    auto_st_idle: "sin cambio",
    auto_st_changing: "cambiando",
    auto_st_read: "leído",
    auto_st_no_text: "sin texto",
    auto_next: "próxima revisión en {s} s",
    auto_found_none: "No se encontró texto. No se envió nada a traducir.",
    auto_cached: "del caché",
    auto_hint: "Cada región se captura y cada caja se traduce por separado, ajustada a la escritura. El texto solo se traduce cuando el lector encuentra palabras.",
    auto_battery: "Batería {pct}%",
    auto_none: "Ninguna área marcada. Usa \"Configurar este juego\".",
    g_open_auto: "Abrir traducción automática",
    g_s5: "Probar",
    g_s5_hint: "Un toque lee las cajas del área y traduce cada una por separado.",
    err_no_auto_regions: "ninguna región activada (usa Configurar este juego)",
    err_no_size: "tamaño de pantalla desconocido",
    err_rate: "límite de traducciones por minuto",
    rg_find: "Buscar textos en pantalla",
    rg_finding: "Buscando...",
    rg_found_dup: "Los textos encontrados ya estaban marcados.",
    rg_grp_pos: "Posición y tamaño",
    rg_grp_when: "Cuándo leer",
    rg_grp_lang: "Idioma del texto",
    rg_jump: "Salto de las flechas",
    rg_j1: "Fino",
    rg_j2: "Medio",
    rg_j3: "Grande",
    rg_jump_hint: "Cada toque en las flechas cambia {n}% de la pantalla. Usa Fino para ajustes pequeños.",
    rg_when_auto: "Automático: lee solo cuando cambia el texto, caja a caja. Con la escena quieta, la revisión se espacia sola.",
    rg_interval_hint: "Menor reacciona más rápido, pero gasta más batería.",
    rg_lang_hint: "Idioma en que está escrito el texto del juego.",
    rg_found_replaced: "{n} áreas de texto encontradas. Las anteriores fueron reemplazadas.",
    scr_btn: "Traducir pantalla ahora",
    scr_last: "Ver última traducción",
    scr_close_menu: "Cierra el menú: la foto sale en {s} s",
    scr_working: "Traduciendo la pantalla...",
    scr_ready: "Traducción lista: {n} textos. Toca para abrir.",
    scr_empty: "No se encontró texto en las áreas marcadas.",
    ovl_hide: "Ver original",
    ovl_show: "Ver traducción",
    ovl_close: "Cerrar",
    ovl_none: "Aún no hay traducción. Usa \"Traducir pantalla ahora\" en el menú rápido.",
    ovl_nopic: "No pude mostrar la imagen de la pantalla. Estas son las traducciones:",
    sc_open: "Atajo de botón",
    sc_title: "Atajo de botón",
    sc_hint: "Graba exactamente 2 botones a la vez (por ejemplo LB + RB) y suéltalos. En el juego, la combinación activa/desactiva el traductor.",
    sc_api_ok: "Steam envía los botones al plugin.",
    sc_unsupported: "Este dispositivo no envía los botones al plugin. Usa el menú rápido.",
    sc_none: "Ningún atajo grabado.",
    sc_current: "Atajo grabado: {n} botones.",
    sc_live: "Botones ahora: {m} (eventos: {n})",
    sc_fired: "Atajo activado {n}x.",
    sc_record: "Grabar atajo",
    sc_waiting: "Mantén los botones y suelta...",
    sc_clear: "Borrar atajo",
    sc_recording: "Mantén la combinación y suelta todo.",
    sc_timeout: "Tiempo agotado. Inténtalo de nuevo.",
    sc_saved: "Atajo guardado ({n} botones).",
    sc_many: "Atajo guardado con {n} botones. Mejor 2 o 3.",
    sc_cleared: "Atajo eliminado.",
    err_no_regions: "ningún área de texto marcada (usa Configurar este juego)",
    err_busy: "ya está traduciendo",
    err_no_screen: "aún no hay traducción",
    sc_act_auto: "El atajo activa/desactiva la traducción automática.",
    sc_turned_on: "Traducción automática activada",
    sc_turned_off: "Traducción automática desactivada",
    sc_alt_hint: "Si Steam no entrega los botones, graba un atajo alternativo: el plugin lo lee directo del equipo.",
    sc_alt_record: "Grabar alternativo",
    sc_alt_clear: "Borrar alternativo",
    sc_alt_wait: "Pulsa y suelta los botones...",
    sc_alt_saved: "Alternativo guardado ({n} botones).",
    sc_alt_none: "Ningún atajo alternativo.",
    sc_alt_have: "Alternativo grabado: {n} botones.",
    sc_current_combo: "Combinación actual: {combo}",
    sc_saved_combo: "Atajo guardado: {combo}.",
    sc_record_other: "Grabar otra combinación",
    sc_cancel: "Cancelar grabación",
    sc_count: "Pulsa exactamente 2 botones a la vez. Inténtalo de nuevo.",
    sc_waiting_count: "Pulsa los 2 botones a la vez y suéltalos… ({n}s)",
    sc_enabled: "Atajo activado",
    sc_enabled_sub: "La combinación activa/desactiva el traductor.",
    sc_coverage_ok: "Lectura en juego activa para esta combinación.",
    sc_coverage_search: "Buscando el mando para la lectura en juego…",
    sc_coverage_warn: "Esta combinación no se lee en el juego (ej.: L3/R3). Graba otra para usarla durante el juego.",
    qam_shortcut_record: "Grabar atajo",
    ovl_sec: "Capa sobre el juego",
    ovl_enable: "Mostrar traducción sobre el juego",
    ovl_phase_off: "Esperando la traducción automática",
    ovl_phase_ui: "Capa de Steam sobre el juego (sin QAM)",
    ovl_phase_A: "Fase A (sin composición de Steam — solo con el menú abierto)",
    ovl_phase_B: "Fase B (capa del sistema — sobre el juego)",
    ovl_hint: "Siempre activa con la traducción automática: las cajas aparecen sobre el juego, sin abrir el menú rápido.",
    mg_sec: "MangoHud (sin gastar tokens)",
    mg_check: "Verificar",
    mg_found: "Log: {file} (hace {s} s)",
    mg_stats: "FPS {fps} · CPU {cpu}% · GPU {gpu}%",
    mg_none: "Sin log reciente de MangoHud. En las opciones de inicio del juego, usa:",
    mg_dir: "Crea antes la carpeta con: mkdir -p /tmp/MangoHud",
    auto_boxes: "{n} caja(s)",
    ovl_phase_a_warn: "Atención: Steam no expuso la composición y la capa del sistema falló ({e}); así la traducción solo aparece con el menú rápido (QAM) abierto. Reintentando.",
    warn_fullscreen_disabled: "Región de pantalla completa desactivada: usa Buscar textos para crear cajas ajustadas a la escritura.",
    qam_shortcut: "Atajo", qam_active: "Traductor Activo", qam_on: "ACTIVADO", qam_off: "DESACTIVADO", qam_starting: "ACTIVANDO…", qam_stopping: "DESACTIVANDO…", qam_wait: "Espera a que termine…",
    qam_press_off: "Pulsa para desactivar", qam_press_on: "Pulsa para activar",
    mode_sec: "Modo de traducción", mode_manual: "Manual", mode_manual_sub: "(Subtítulos fijos)",
    mode_auto: "Automático", mode_auto_sub: "(Subtítulos en vivo)", mode_auto_card: "Modo Automático",
    capture_time: "Tiempo de captura: {s} s", capture_less: "Menos retraso", capture_mid: "Equilibrado",
    capture_more: "Más batería", capture_balanced: "{s} s (Equilibrado)",
    adjust_areas: "Ajustar áreas", adjust_areas_sub: "Regiones fijas de lectura",
    box_sec: "Ajuste de subtítulos", box_opacity: "Opacidad del fondo: {n}%",
    box_opacity_hint: "Fondo oscuro para leer", box_size: "Tamaño del texto: {n}px",
    box_small: "Pequeño", box_medium: "Medio", box_large: "Grande",
    box_color: "Color del texto:", color_white: "Blanco", color_yellow: "Amarillo",
    box_margin: "Margen de la caja: {n}px", cfg_sec: "Configuración",
    api_open: "Configurar Clave API", api_sub: "Gemini / OpenRouter",
    lang_sec: "Idioma del juego", lang_game: "Idioma del texto",
    lang_hint: "Vale para el automático y para áreas nuevas del manual. Un modelo sin descargar hay que descargarlo una vez.",
    lang_download: "Descargar modelo ({mb} MB)", lang_downloading: "Descargando modelo...",
    lang_download_err: "Falló la descarga del modelo. Revisa la conexión e inténtalo de nuevo.",
    lang_ready: "Modelo listo en este dispositivo.",
    qam_hint_boxes: "Los subtítulos aparecen sobre el juego al cerrar el menú rápido. Al salir del juego, el traductor se desactiva solo.",
    qam_status: "{phase} · Lecturas {reads} · Cajas {boxes}",
};
const TABLES = { pt: PT, en: EN, es: ES };
/** Idioma do cliente Steam; PT como padrão. Trocar por uma configuração salva, se houver. */
const lang = () => {
    const l = (navigator.language || "pt").slice(0, 2).toLowerCase();
    return TABLES[l] ? l : "pt";
};
const t = (key, vars = {}) => {
    let s = TABLES[lang()][key] ?? PT[key] ?? key;
    for (const [k, v] of Object.entries(vars))
        s = s.split(`{${k}}`).join(String(v));
    return s;
};
/** Texto de um código de erro do backend. */
const te = (code) => {
    const key = `err_${code ?? "unknown"}`;
    const s = t(key);
    return s === key ? t("err_unknown") : s;
};

/** Assinatura no fim da tela. Só texto: sem animação, sem toque, sem foco.
 *  className="px-sign-fixed" nas páginas; "px-sign" no fim do menu rápido. */
function Signature({ className = "px-sign-fixed" }) {
    return window.SP_REACT.createElement("div", { className: className }, t("sign"));
}

const CSS_ALL = `
/* ---- variáveis e superfícies ---- */
.px-glass-scope, .px-page, .px-modal, .px-qam {
  --px-h: 44px; --px-r: 14px; --px-line: rgba(255,255,255,.12);
  --px-s1: #1b1d24; --px-s2: #13151a; --px-foc: #4b6bff; }
.px-qam { --px-h: 34px; width: 100%; max-width: 100%; box-sizing: border-box;
  overflow-x: hidden; }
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
.px-btnrow .px-own, .px-modal-actions .px-own, .px-modal .px-own:not(.px-opt) {
  height: var(--px-h) !important; min-height: var(--px-h) !important; padding: 0 10px !important; margin: 0 !important;
  box-sizing: border-box !important; display: flex !important; align-items: center !important; justify-content: center !important;
  gap: 6px; line-height: 1.1 !important; white-space: nowrap; overflow: hidden; width: auto !important; min-width: 0 !important;
  border-radius: var(--px-r) !important; flex: none !important; }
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
/* 0.8.8 — o painel do QAM usa os componentes nativos do Decky, que já
   nascem na largura da janela; nenhum override de Field/Dropdown aqui
   (era essa briga de CSS que cortava a lateral direita na 0.8.7). */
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

/* ---- painel único do QAM (0.8.6 desenho; 0.8.8 componentes nativos) ---- */
.px-qam-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 8px; flex-wrap: wrap; width: 100%; }
.px-qam-name { font-size: 17px; font-weight: 800; line-height: 1.15; }
.px-qam-ver { font-size: 11px; opacity: .65; }
.px-qam-badge-btn { font-size: 11px !important; white-space: nowrap; width: auto !important;
  min-height: 0 !important; height: auto !important; padding: 4px 8px !important; margin: 0 !important;
  border-radius: 999px !important; flex: none; }
.px-pill { flex: none; border-radius: 999px; padding: 5px 12px 5px 8px; font-size: 12.5px; font-weight: 800;
  color: #fff; display: inline-flex; align-items: center; gap: 6px; }
.px-pill::before { content: ""; width: 9px; height: 9px; border-radius: 50%; background: #fff; }
.px-pill-on { background: linear-gradient(90deg, #1d9e57, #27c46b); }
.px-pill-off { background: linear-gradient(90deg, #b02a30, #d23b42); }
.px-pill-wait { background: linear-gradient(90deg, #b07a1d, #d99a2b); }
.px-qam-seg { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 8px; width: 100%; }
.px-qam-seg .px-own { height: auto !important; min-height: 48px !important; flex-direction: column;
  gap: 1px !important; padding: 8px 6px !important; white-space: normal !important; margin: 0 !important;
  width: auto !important; min-width: 0 !important; display: flex !important; align-items: center !important;
  justify-content: center !important; border-radius: var(--px-r) !important; }
.px-qam-seg-main { font-size: 15px; font-weight: 700; }
.px-qam-seg-sub { font-size: 11.5px; opacity: .75; }
.px-dot { width: 13px; height: 13px; border-radius: 50%; flex: none; border: 1px solid rgba(255,255,255,.4); }
.px-qam-msg { font-size: 13px; overflow-wrap: anywhere; }

@media (prefers-reduced-motion: reduce) { .px-own { transition: none; } }
`;

/** Botão padrão: vidro discreto e neutro. */
const BTN = {
    width: "auto", minWidth: 0, padding: "8px 16px", borderRadius: 16, fontWeight: 600, fontSize: 14,
    border: "1px solid rgba(255,255,255,.18)",
    background: "linear-gradient(135deg, rgba(255,255,255,.10), rgba(255,255,255,.03))",
    boxShadow: "0 2px 6px rgba(0,0,0,.35)",
    color: "#fff",
};
/** Botão selecionado/ativo: vidro mais claro, sem brilho. */
const BTN_ON = {
    ...BTN,
    border: "1px solid rgba(255,255,255,.5)",
    background: "linear-gradient(135deg, rgba(255,255,255,.26), rgba(255,255,255,.10))",
    boxShadow: "0 2px 8px rgba(0,0,0,.4)",
};

/** Botão padrão (vidro + foco luminoso). Use no lugar do ButtonItem, que não recebe o estilo de foco. */
function GButton({ children, onClick, disabled, on, autoFocus, style, label, wide, icon, className }) {
    return (window.SP_REACT.createElement(DFL.DialogButton, { className: `px-own px-glow${wide ? " px-opt" : ""}${on ? " px-on" : ""}${className ? ` ${className}` : ""}`, ...(autoFocus ? { autoFocus: true } : {}), disabled: disabled, "aria-label": label, style: { ...(on ? BTN_ON : BTN), opacity: disabled ? 0.5 : 1, ...style }, onClick: onClick },
        icon,
        children));
}
/** Telas de configuração (áreas/guia): pausa e limpa as boxes traduzidas enquanto a tela
 * estiver aberta, para elas não ficarem sobre a prévia; retoma ao sair. O backend conta
 * as telas abertas, então navegar do guia para o editor não retoma no meio do caminho. */
function useConfiguringPause() {
    SP_REACT.useEffect(() => {
        void setOverlayConfiguring(true).catch(() => undefined);
        return () => {
            void setOverlayConfiguring(false).catch(() => undefined);
        };
    }, []);
}
/** UI do plugin na frente (painel do QAM ou página do plugin): as boxes somem e
 * as checagens pausam enquanto estiver aberta; ao fechar, voltam com leitura nova.
 * Sem alwaysRender, o Decky monta o conteúdo ao abrir o QAM e desmonta ao fechar,
 * então montar/desmontar é o sinal de QAM aberto/fechado (0.8.6). */
function useQamPause() {
    SP_REACT.useEffect(() => {
        void setOverlayQam(true).catch(() => undefined);
        return () => {
            void setOverlayQam(false).catch(() => undefined);
        };
    }, []);
}

const ROW$4 = { "flow-children": "horizontal" };
const LABELS = {
    gst: "gst-launch-1.0", pipewiresrc: "pipewiresrc", videoconvert: "videoconvert", pngenc: "pngenc (PNG)",
    jpegenc: "jpegenc (JPEG)", videoscale: "videoscale", videocrop: "videocrop", decodebin: "decodebin", socket: "PipeWire (socket)",
    pwdump: "pw-dump", node: "Gamescope (fluxo)", gamescope: "Gamescope (processo)",
};
function CapturePage() {
    useQamPause(); // boxes ocultas com a UI do plugin aberta (0.8.6)
    const [checks, setChecks] = SP_REACT.useState([]);
    const [info, setInfo] = SP_REACT.useState({ has: false });
    const [busy, setBusy] = SP_REACT.useState(false);
    const [msg, setMsg] = SP_REACT.useState("");
    const [ocr, setOcr] = SP_REACT.useState({ state: "none", step: "", error: "", log: [], python: "", families: [], download: { family: "", running: false, error: "" } });
    const [reading, setReading] = SP_REACT.useState(false);
    const [ocrLang, setOcrLang] = SP_REACT.useState("english");
    const [ocrRes, setOcrRes] = SP_REACT.useState(null);
    const pollOcr = async () => {
        try {
            setOcr(await ocrStatus());
        }
        catch {
            /* mantém o último estado */
        }
    };
    SP_REACT.useEffect(() => {
        void pollOcr();
    }, []);
    // Enquanto instala, atualiza o status e o log a cada 2 s.
    SP_REACT.useEffect(() => {
        if (ocr.state !== "installing")
            return;
        const id = setInterval(() => void pollOcr(), 2000);
        return () => clearInterval(id);
    }, [ocr.state]);
    const onInstall = async () => {
        setOcrRes(null);
        try {
            await ocrInstall();
        }
        catch {
            setMsg(te("unknown"));
        }
        await pollOcr();
    };
    const onRemove = async () => {
        setOcrRes(null);
        try {
            await ocrRemove();
        }
        catch {
            setMsg(te("unknown"));
        }
        await pollOcr();
    };
    const onRead = async () => {
        setReading(true);
        setOcrRes(null);
        try {
            setOcrRes(await ocrRead(ocrLang, null));
        }
        catch {
            setMsg(te("unknown"));
        }
        finally {
            setReading(false);
        }
    };
    const ocrStateText = ocr.state === "installing"
        ? t("ocr_st_installing", { step: t(`step_${ocr.step || "python"}`) })
        : ocr.state === "ready"
            ? t("ocr_st_ready")
            : ocr.state === "error"
                ? t("ocr_st_error", { error: te(ocr.error) })
                : t("ocr_st_none");
    const refresh = async () => {
        setBusy(true);
        try {
            const [c, i] = await Promise.all([diagnoseCapture(), getLastCapture()]);
            setChecks(c);
            setInfo(i);
        }
        catch {
            setMsg(te("unknown"));
        }
        finally {
            setBusy(false);
        }
    };
    SP_REACT.useEffect(() => {
        void refresh();
    }, []);
    const start = async (s) => {
        setMsg("");
        try {
            const r = await captureNow(s);
            setMsg(r.started ? t("cap_started", { s }) : t("cap_busy"));
        }
        catch {
            setMsg(te("unknown"));
        }
    };
    return (window.SP_REACT.createElement(DFL.Focusable, { className: "px-full px-glass-scope", onCancel: () => DFL.Navigation.NavigateBack() },
        window.SP_REACT.createElement("style", null, CSS_ALL),
        window.SP_REACT.createElement("div", { className: "px-row" },
            window.SP_REACT.createElement("b", { className: "px-title" }, t("cap_title"))),
        window.SP_REACT.createElement(DFL.Focusable, { className: "px-btnrow", ...ROW$4 },
            window.SP_REACT.createElement(GButton, { on: true, onClick: () => start(5) }, t("cap_5")),
            window.SP_REACT.createElement(GButton, { onClick: () => start(10) }, t("cap_10")),
            window.SP_REACT.createElement(GButton, { disabled: busy, onClick: () => void refresh() }, t("cap_refresh")),
            window.SP_REACT.createElement(GButton, { onClick: () => DFL.Navigation.NavigateBack() }, t("back"))),
        window.SP_REACT.createElement("div", { className: "px-scroll" },
            msg && window.SP_REACT.createElement("div", { className: "px-hint" }, msg),
            window.SP_REACT.createElement("div", { className: "px-panel px-col" },
                window.SP_REACT.createElement("div", { className: "px-label" }, t("cap_last")),
                !info.has && window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("cap_none")),
                info.has && info.ok && (window.SP_REACT.createElement(window.SP_REACT.Fragment, null,
                    window.SP_REACT.createElement("div", null, t("cap_ok", { w: info.w ?? 0, h: info.h ?? 0, ms: info.ms ?? 0, method: info.method ?? "" })),
                    info.preview ? (window.SP_REACT.createElement("img", { src: info.preview, alt: "", style: { maxWidth: "100%", maxHeight: 240, borderRadius: 8 } })) : null)),
                info.has && !info.ok && (window.SP_REACT.createElement(window.SP_REACT.Fragment, null,
                    window.SP_REACT.createElement("div", null, t("cap_fail", { error: te(info.error) })),
                    info.detail ? window.SP_REACT.createElement("div", { style: { opacity: 0.7 } }, info.detail) : null))),
            window.SP_REACT.createElement("div", { className: "px-panel px-col", style: { marginTop: 10 } },
                window.SP_REACT.createElement("div", { className: "px-label" }, t("ocr_title")),
                window.SP_REACT.createElement("div", null, ocrStateText),
                ocr.state !== "ready" && window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("ocr_hint")),
                ocr.state === "ready" && ocr.families.filter((f) => f.installed).length > 1 && (window.SP_REACT.createElement(DFL.DropdownItem, { label: t("ocr_lang"), rgOptions: ocr.families.filter((f) => f.installed).map((f) => ({ data: f.id, label: f.label })), selectedOption: ocrLang, onChange: (o) => setOcrLang(o.data) })),
                window.SP_REACT.createElement(DFL.Focusable, { className: "px-btnrow", ...ROW$4 },
                    ocr.state !== "ready" && (window.SP_REACT.createElement(GButton, { disabled: ocr.state === "installing", onClick: () => void onInstall() }, t("ocr_install"))),
                    ocr.state === "ready" && (window.SP_REACT.createElement(GButton, { on: true, disabled: reading || !info.ok, onClick: () => void onRead() }, reading ? t("ocr_reading") : t("ocr_read"))),
                    ocr.state !== "installing" && ocr.state !== "none" && (window.SP_REACT.createElement(GButton, { onClick: () => void onRemove() }, t("ocr_remove")))),
                ocr.state !== "ready" && ocr.log.length > 0 && (window.SP_REACT.createElement("div", { style: { fontFamily: "monospace", fontSize: 11, opacity: 0.75, wordBreak: "break-all" } }, ocr.log.map((l, i) => (window.SP_REACT.createElement("div", { key: i }, l))))),
                ocrRes && ocrRes.ok && (window.SP_REACT.createElement(window.SP_REACT.Fragment, null,
                    window.SP_REACT.createElement("div", null, t("ocr_lines", { n: ocrRes.lines?.length ?? 0, ms: ocrRes.ms ?? 0 })),
                    (ocrRes.lines ?? []).slice(0, 25).map((l, i) => (window.SP_REACT.createElement("div", { key: i },
                        l.text,
                        " ",
                        window.SP_REACT.createElement("span", { style: { opacity: 0.5 } },
                            Math.round(l.score * 100),
                            "%")))),
                    (ocrRes.lines ?? []).length === 0 && window.SP_REACT.createElement("div", null, t("ocr_nolines")))),
                ocrRes && !ocrRes.ok && (window.SP_REACT.createElement(window.SP_REACT.Fragment, null,
                    window.SP_REACT.createElement("div", null, t("cap_fail", { error: te(ocrRes.error) })),
                    ocrRes.detail ? window.SP_REACT.createElement("div", { style: { opacity: 0.7 } }, ocrRes.detail) : null))),
            window.SP_REACT.createElement("div", { className: "px-panel px-col", style: { marginTop: 10 } },
                window.SP_REACT.createElement("div", { className: "px-label" }, t("cap_diag")),
                checks.map((c) => (window.SP_REACT.createElement("div", { key: c.id, style: { opacity: c.ok ? 1 : 0.85 } },
                    c.ok ? "✓" : "✗",
                    " ",
                    LABELS[c.id] ?? c.id,
                    c.detail ? window.SP_REACT.createElement("span", { style: { opacity: 0.6 } },
                        " ",
                        c.detail) : null))))),
        window.SP_REACT.createElement(Signature, null)));
}

const ROW$3 = { "flow-children": "horizontal" };
function AutoPage() {
    useQamPause(); // boxes ocultas com a UI do plugin aberta (0.8.6)
    const app = DFL.Router?.MainRunningApp;
    const key = app?.appid ? String(app.appid) : "default";
    const gameName = app?.display_name ?? "";
    const [st, setSt] = SP_REACT.useState(null);
    const [regions, setRegions] = SP_REACT.useState([]);
    const [busy, setBusy] = SP_REACT.useState(false);
    const [msg, setMsg] = SP_REACT.useState("");
    const [ovl, setOvl] = SP_REACT.useState(null);
    const [mg, setMg] = SP_REACT.useState(null);
    const checkMango = () => mangoStatus().then(setMg).catch(() => undefined);
    const refresh = () => {
        void autoStatus().then(setSt).catch(() => undefined);
        void getOverlay().then(setOvl).catch(() => undefined); // fase pode mudar no retry do helper
    };
    SP_REACT.useEffect(() => {
        void refresh();
        getRegions(key).then((p) => setRegions(p.regions)).catch(() => undefined);
        getOverlay().then(setOvl).catch(() => undefined);
        void checkMango();
        const id = setInterval(() => void refresh(), 1500);
        return () => clearInterval(id);
    }, []);
    const running = !!st?.running;
    const toggle = async () => {
        setBusy(true);
        setMsg("");
        try {
            if (running) {
                await autoStop();
            }
            else {
                const r = await autoStart(key, gameName);
                if (!r.ok)
                    setMsg(te(r.error));
            }
            await refresh();
        }
        catch {
            setMsg(te("unknown"));
        }
        finally {
            setBusy(false);
        }
    };
    const tot = st?.totals ?? {};
    const avoided = (tot.idle_cycles ?? 0) + (tot.no_text ?? 0) + (tot.same ?? 0) + (tot.cached ?? 0);
    const stateLabel = (s) => (s ? t(`auto_st_${s}`) : t("auto_waiting"));
    return (window.SP_REACT.createElement(DFL.Focusable, { className: "px-full px-glass-scope", onCancel: () => DFL.Navigation.NavigateBack() },
        window.SP_REACT.createElement("style", null, CSS_ALL),
        window.SP_REACT.createElement("div", { className: "px-row" },
            window.SP_REACT.createElement("b", { className: "px-title" }, t("auto_title")),
            window.SP_REACT.createElement("span", { className: "px-hint", style: { padding: 0 } }, gameName ? t("rg_game", { name: gameName }) : t("rg_default"))),
        window.SP_REACT.createElement("div", { className: "px-scroll" },
            window.SP_REACT.createElement(DFL.Focusable, { className: "px-btnrow", ...ROW$3 },
                window.SP_REACT.createElement(GButton, { on: !running, disabled: busy, onClick: () => void toggle() }, running ? t("auto_off") : t("auto_on")),
                window.SP_REACT.createElement(GButton, { disabled: busy, onClick: () => DFL.Navigation.NavigateBack() }, t("back"))),
            window.SP_REACT.createElement("div", { className: "px-label" },
                running ? t("auto_running") : t("auto_stopped"),
                st?.paused === "battery" ? ` · ${t("auto_paused_battery")}` : "",
                st?.battery ? ` · ${t("auto_battery", { pct: st.battery.pct })}` : ""),
            msg && window.SP_REACT.createElement("div", null, msg),
            window.SP_REACT.createElement("div", null, t("auto_stats", { ocr: tot.ocr ?? 0, tr: tot.translated ?? 0, cache: tot.cached ?? 0 })),
            window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("auto_saved", { n: avoided })),
            regions.length === 0 && window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("auto_none")),
            regions.map((r, i) => {
                const rs = st?.regions.find((x) => x.id === r.id);
                const items = rs?.items ?? [];
                return (window.SP_REACT.createElement("div", { key: r.id, style: { marginTop: 10 } },
                    window.SP_REACT.createElement("div", { className: "px-label", style: { marginBottom: 2 } },
                        t("rg_region", { n: i + 1 }),
                        running && rs ? ` · ${stateLabel(rs.state)} · ${t("auto_next", { s: Math.round(rs.next_in) })}` : "",
                        items.length > 0 ? ` · ${t("auto_boxes", { n: items.length })}` : ""),
                    items.map((it) => (window.SP_REACT.createElement("div", { key: it.id },
                        window.SP_REACT.createElement("div", { style: { opacity: 0.65 } },
                            window.SP_REACT.createElement("b", null,
                                t("auto_orig"),
                                ":"),
                            " ",
                            it.original),
                        window.SP_REACT.createElement("div", null,
                            window.SP_REACT.createElement("b", null,
                                t("auto_tr"),
                                ":"),
                            " ",
                            it.text,
                            it.cached ? ` (${t("auto_cached")})` : "")))),
                    rs?.last_error ? window.SP_REACT.createElement("div", null, te(rs.last_error)) : null));
            }),
            window.SP_REACT.createElement("div", { className: "px-label", style: { marginTop: 14 } }, t("ovl_sec")),
            window.SP_REACT.createElement("div", null, t(`ovl_phase_${ovl?.phase ?? "off"}`)),
            ovl?.phase === "A" ? window.SP_REACT.createElement("div", null, t("ovl_phase_a_warn", { e: `${ovl.helper_error || "?"}${ovl.helper_stage ? ` @${ovl.helper_stage}` : ""}` })) : null,
            window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("ovl_hint")),
            window.SP_REACT.createElement("div", { className: "px-label", style: { marginTop: 14 } }, t("mg_sec")),
            mg?.found ? (window.SP_REACT.createElement(window.SP_REACT.Fragment, null,
                window.SP_REACT.createElement("div", null, t("mg_found", { file: mg.file ?? "", s: mg.age ?? 0 })),
                mg.stats && Object.keys(mg.stats).length > 0 && (window.SP_REACT.createElement("div", null, t("mg_stats", { fps: mg.stats.fps ?? "–", cpu: mg.stats.cpu_load ?? "–", gpu: mg.stats.gpu_load ?? "–" }))))) : (mg && (window.SP_REACT.createElement(window.SP_REACT.Fragment, null,
                window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("mg_none")),
                window.SP_REACT.createElement("div", { style: { fontFamily: "monospace", fontSize: 12, wordBreak: "break-all" } }, mg.command),
                window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("mg_dir"))))),
            window.SP_REACT.createElement(DFL.Focusable, { className: "px-btnrow", ...ROW$3 },
                window.SP_REACT.createElement(GButton, { onClick: () => void checkMango() }, t("mg_check"))),
            window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0, marginTop: 10 } }, t("auto_hint"))),
        window.SP_REACT.createElement(Signature, null)));
}

/** Fração da menor caixa que está coberta pela outra (0 a 1). */
const overlapRatio = (a, b) => {
    const w = Math.min(a[0] + a[2], b[0] + b[2]) - Math.max(a[0], b[0]);
    const h = Math.min(a[1] + a[3], b[1] + b[3]) - Math.max(a[1], b[1]);
    if (w <= 0 || h <= 0)
        return 0;
    return (w * h) / Math.min(a[2] * a[3], b[2] * b[3]);
};
/** Dos textos achados, escolhe os que ainda não estão marcados e cabem no limite de áreas. */
const newFinds = (existing, rects, max) => {
    const out = [];
    for (const q of rects) {
        if (existing.length + out.length >= max)
            break;
        const known = existing.some((r) => overlapRatio([r.x, r.y, r.w, r.h], q) > 0.6);
        if (!known && !out.some((o) => overlapRatio(o, q) > 0.6))
            out.push(q);
    }
    return out;
};
/** Regiões novas a partir dos textos achados: uma box rente a cada escrita, sempre no automático.
 *  Substitui as anteriores (sem duplicar) e herda idioma/intervalo da primeira. */
const fromFinds = (old, rects, max) => {
    const base = old[0];
    const stamp = Date.now().toString(36);
    return newFinds([], rects, max).map((q, i) => ({
        id: `r${stamp}${i}`, name: "", x: q[0], y: q[1], w: q[2], h: q[3],
        lang: base?.lang ?? "english", mode: "auto", interval: base?.interval ?? 2, enabled: true,
    }));
};

const ROUTE = "/deck-dub/main";
const ROUTE_CAPTURE = "/deck-dub/capture";
const ROUTE_REGIONS = "/deck-dub/regions";
const ROUTE_GUIDE = "/deck-dub/guide";
const ROUTE_AUTO = "/deck-dub/auto";
const DEFAULT_BOX_STYLE = { opacity: 85, text_size: 16, text_color: "yellow", margin: 12 };
const ROUTE_OVERLAY = "/deck-dub/screen";
const ROUTE_SHORTCUT = "/deck-dub/shortcut";

const ROW$2 = { "flow-children": "horizontal" };
const STEP_KEYS = ["g_s1", "g_s2", "g_s3", "g_s5"]; // 0.8.3: sem passo de modo (só automático)
// Guarda o passo ao ir para o ajuste de posição e voltar.
let lastStep = 0;
/** Entrada pelo Manual do painel (0.8.7): o fluxo começa pelo print da tela,
 * não pelo passo onde o guia parou da última vez. */
function resetGuideToPhoto() {
    lastStep = 1;
}
let seq$1 = 0;
const newRegion = (lang, over = {}) => ({
    id: `r${Date.now().toString(36)}`, name: "", x: 0.1, y: 0.78, w: 0.8, h: 0.16,
    lang, mode: "auto", interval: 2, enabled: true, ...over,
});
function GuidePage() {
    useConfiguringPause(); // boxes pausadas/limpas enquanto configura
    const app = DFL.Router?.MainRunningApp;
    const key = app?.appid ? String(app.appid) : "default";
    const gameName = app?.display_name ?? "";
    const [step, setStepState] = SP_REACT.useState(lastStep);
    const [ocr, setOcr] = SP_REACT.useState(null);
    const [capOk, setCapOk] = SP_REACT.useState(null);
    const [cap, setCap] = SP_REACT.useState({ has: false });
    const [regions, setRegions] = SP_REACT.useState([]);
    const [busy, setBusy] = SP_REACT.useState(false);
    const [msg, setMsg] = SP_REACT.useState("");
    const [checks, setChecks] = SP_REACT.useState(null);
    const [ocrLang, setOcrLang] = SP_REACT.useState("english");
    const setStep = (n) => {
        lastStep = n;
        setStepState(n);
        setMsg("");
    };
    const refreshOcr = () => ocrStatus().then(setOcr).catch(() => undefined);
    const refreshCap = () => getLastCapture().then(setCap).catch(() => undefined);
    SP_REACT.useEffect(() => {
        let alive = true;
        void refreshOcr();
        void refreshCap();
        diagnoseCapture()
            .then((c) => { if (alive)
            setCapOk(c.length > 0 && c.every((x) => x.ok)); })
            .catch(() => { if (alive)
            setCapOk(false); });
        getSettings().then((c) => setOcrLang(c.ocr_language || "english")).catch(() => undefined);
        getRegions(key)
            .then((p) => { if (alive)
            setRegions(p.regions); })
            .catch(() => undefined);
        // O backend avisa quando a foto fica pronta.
        const onDone = (ok, _ms, error, detail) => {
            void refreshCap();
            // Falha do print aparece no guia com o detalhe, não só no toast (0.8.8).
            setMsg(ok ? "" : `${t("cap_fail", { error: te(error || "gst_failed") })}${detail ? ` ${t("cap_detail", { detail })}` : ""}`);
        };
        addEventListener("capture_done", onDone);
        return () => {
            alive = false;
            removeEventListener("capture_done", onDone);
        };
    }, []);
    const installing = ocr?.state === "installing";
    SP_REACT.useEffect(() => {
        if (!installing)
            return;
        const id = setInterval(() => void refreshOcr(), 2000);
        return () => clearInterval(id);
    }, [installing]);
    const run = async (job) => {
        setBusy(true);
        setMsg("");
        try {
            await job();
        }
        catch {
            setMsg(te("unknown"));
        }
        finally {
            setBusy(false);
        }
    };
    const ready = ocr?.state === "ready";
    const photoOk = !!cap.ok && !!cap.preview;
    const onInstall = () => run(async () => {
        await ocrInstall();
        await refreshOcr();
    });
    const onShoot = async () => {
        setMsg("");
        try {
            const r = await captureNow(5);
            setMsg(r.started ? t("cap_started", { s: 5 })
                : r.retry_in ? t("cap_busy_retry", { s: r.retry_in }) : t("cap_busy"));
        }
        catch {
            setMsg(te("unknown"));
        }
    };
    const persist = async (rs) => {
        const p = await saveRegions(key, gameName, rs);
        setRegions(p.regions);
        setMsg(p.warnings.length ? p.warnings.map((w) => t(`warn_${w}`)).join(" ") : t("g_area_saved"));
    };
    const onDefaultArea = () => run(async () => {
        if (regions.length >= 12) {
            setMsg(t("rg_max"));
            return;
        }
        await persist([...regions, newRegion(ocrLang, { id: `r${Date.now().toString(36)}${seq$1++}` })]);
    });
    // Acha todos os lugares com texto e marca como áreas (as que já existem ficam). O usuário ajusta depois.
    const onFind = () => run(async () => {
        const res = await ocrDetectRegions();
        if (!res.ok) {
            setMsg(te(res.error));
            return;
        }
        const rects = res.rects ?? [];
        if (rects.length === 0) {
            setMsg(t("rg_found_none"));
            return;
        }
        const list = fromFinds(regions, rects, 12);
        await persist(list);
        setMsg(t(regions.length > 0 ? "rg_found_replaced" : "rg_found", { n: list.length }));
    });
    const onTestAll = () => run(async () => {
        const out = [];
        setChecks(null);
        const fresh = await getLastCapture();
        setCap(fresh);
        out.push({ id: "photo", ok: !!fresh.ok, text: fresh.ok ? `${fresh.w}x${fresh.h}` : te(fresh.error ?? "no_capture") });
        const r = regions.find((x) => x.enabled) ?? regions[0];
        if (fresh.ok && r) {
            const res = await ocrRead(r.lang, [r.x, r.y, r.w, r.h]);
            const lines = (res.lines ?? []).map((l) => l.text.trim()).filter(Boolean);
            if (!res.ok) {
                out.push({ id: "read", ok: false, text: te(res.error) });
            }
            else if (lines.length === 0) {
                out.push({ id: "read", ok: false, text: t("g_t_nolines") });
            }
            else {
                // Cada linha/box separada, como no automático: nada de juntar os textos.
                out.push({ id: "read", ok: true, text: lines.join(" | ") });
                const trs = await Promise.all(lines.slice(0, 7).map((ln) => translateText(ln)));
                const ok = trs.every((tr) => tr.ok);
                out.push({ id: "tr", ok, text: ok ? trs.map((tr) => tr.text ?? "").join(" | ") : te(trs.find((tr) => !tr.ok)?.error) });
            }
        }
        setChecks(out);
    });
    const labelOf = (id) => (id === "photo" ? t("g_t_photo") : id === "read" ? t("g_t_read") : t("g_t_tr"));
    const allOk = !!checks && checks.length === 3 && checks.every((c) => c.ok);
    const canNext = step === 0 ? ready && capOk === true
        : step === 1 ? photoOk
            : step === 2 ? regions.length > 0
                : false;
    const first = regions[0];
    const boxes = step >= 2 ? regions : [];
    return (window.SP_REACT.createElement(DFL.Focusable, { className: "px-full px-glass-scope", onCancel: () => DFL.Navigation.NavigateBack() },
        window.SP_REACT.createElement("style", null, CSS_ALL),
        window.SP_REACT.createElement("div", { className: "px-row" },
            window.SP_REACT.createElement("b", { className: "px-title" }, t("guide_title")),
            window.SP_REACT.createElement("span", { className: "px-hint", style: { padding: 0 } }, gameName ? t("rg_game", { name: gameName }) : t("rg_default"))),
        window.SP_REACT.createElement("div", { className: "px-edit" },
            window.SP_REACT.createElement("div", { className: "px-edit-l" }, cap.preview ? (window.SP_REACT.createElement("div", { className: "px-shot" },
                window.SP_REACT.createElement("img", { src: cap.preview, alt: "" }),
                boxes.map((r, i) => (window.SP_REACT.createElement("div", { key: r.id, style: {
                        position: "absolute", left: `${r.x * 100}%`, top: `${r.y * 100}%`, width: `${r.w * 100}%`, height: `${r.h * 100}%`,
                        boxSizing: "border-box", fontSize: 13, fontWeight: 700, lineHeight: 1, padding: 2,
                        border: "2px solid #ffffff", background: "rgba(124,92,255,.3)",
                    } }, i + 1))))) : (window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("g_no_photo")))),
            window.SP_REACT.createElement("div", { className: "px-edit-r" },
                window.SP_REACT.createElement("div", { className: "px-label", style: { marginBottom: 0 } }, t("g_step", { n: step + 1, name: t(STEP_KEYS[step]) })),
                step === 0 && (window.SP_REACT.createElement(window.SP_REACT.Fragment, null,
                    window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("g_s1_hint")),
                    window.SP_REACT.createElement("div", null,
                        ready ? "✓" : "✗",
                        " ",
                        ready ? t("g_reader_ok") : installing ? t("ocr_st_installing", { step: t(`step_${ocr?.step || "python"}`) }) : t("g_reader_no")),
                    window.SP_REACT.createElement("div", null,
                        capOk === null ? "…" : capOk ? "✓" : "✗",
                        " ",
                        capOk === false ? t("g_cap_no") : t("g_cap_ok")),
                    ocr?.state === "error" && window.SP_REACT.createElement("div", null, t("ocr_st_error", { error: te(ocr.error) })),
                    !ready && (window.SP_REACT.createElement(DFL.Focusable, { className: "px-btnrow", ...ROW$2 },
                        window.SP_REACT.createElement(GButton, { on: true, disabled: busy || installing, onClick: () => void onInstall() }, t("ocr_install")))),
                    !ready && window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("ocr_hint")))),
                step === 1 && (window.SP_REACT.createElement(window.SP_REACT.Fragment, null,
                    window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("g_s2_hint")),
                    window.SP_REACT.createElement("div", null, photoOk ? `✓ ${t("g_photo_ok")}` : t("g_no_photo")),
                    !photoOk && cap.error && (window.SP_REACT.createElement("div", null,
                        t("cap_fail", { error: te(cap.error) }),
                        cap.detail ? ` ${t("cap_detail", { detail: cap.detail })}` : "")),
                    !ready && (window.SP_REACT.createElement(DFL.Focusable, { className: "px-btnrow", ...ROW$2 },
                        window.SP_REACT.createElement(GButton, { disabled: busy || installing, onClick: () => void onInstall() }, installing ? t("ocr_st_installing", { step: t(`step_${ocr?.step || "python"}`) }) : t("ocr_install")))),
                    window.SP_REACT.createElement(DFL.Focusable, { className: "px-btnrow", ...ROW$2 },
                        window.SP_REACT.createElement(GButton, { on: true, onClick: () => void onShoot() }, cap.error ? t("cap_retry") : t("g_shoot")),
                        window.SP_REACT.createElement(GButton, { onClick: () => void refreshCap() }, t("g_refresh"))))),
                step === 2 && (window.SP_REACT.createElement(window.SP_REACT.Fragment, null,
                    window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("g_s3_hint")),
                    window.SP_REACT.createElement("div", null, regions.length > 0 ? `✓ ${t("g_area_saved")}` : t("g_area_none")),
                    window.SP_REACT.createElement(DFL.Focusable, { className: "px-btnrow", ...ROW$2 },
                        window.SP_REACT.createElement(GButton, { on: true, disabled: busy || !ready || !photoOk, onClick: () => void onFind() }, t("g_suggest")),
                        window.SP_REACT.createElement(GButton, { disabled: busy, onClick: () => void onDefaultArea() }, t("g_default_area"))),
                    regions.length > 0 && (window.SP_REACT.createElement(DFL.Focusable, { className: "px-btnrow", ...ROW$2 },
                        window.SP_REACT.createElement(GButton, { disabled: busy, onClick: () => DFL.Navigation.Navigate(ROUTE_REGIONS) }, t("g_adjust")))))),
                step === 3 && (window.SP_REACT.createElement(window.SP_REACT.Fragment, null,
                    window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("g_s5_hint")),
                    window.SP_REACT.createElement(DFL.Focusable, { className: "px-btnrow", ...ROW$2 },
                        window.SP_REACT.createElement(GButton, { on: true, disabled: busy || !first, onClick: () => void onTestAll() }, busy ? t("g_running") : t("g_run"))),
                    checks && checks.map((c) => (window.SP_REACT.createElement("div", { key: c.id },
                        c.ok ? "✓" : "✗",
                        " ",
                        window.SP_REACT.createElement("b", null,
                            labelOf(c.id),
                            ":"),
                        " ",
                        c.text))),
                    checks && window.SP_REACT.createElement("div", null, allOk ? t("g_t_ok") : t("g_t_fail")),
                    allOk && (window.SP_REACT.createElement(DFL.Focusable, { className: "px-btnrow", ...ROW$2 },
                        window.SP_REACT.createElement(GButton, { disabled: busy, onClick: () => DFL.Navigation.Navigate(ROUTE_AUTO) }, t("g_open_auto")))))),
                msg && window.SP_REACT.createElement("div", null, msg),
                window.SP_REACT.createElement(DFL.Focusable, { className: "px-btnrow", ...ROW$2 },
                    window.SP_REACT.createElement(GButton, { onClick: () => (step === 0 ? DFL.Navigation.NavigateBack() : setStep(step - 1)) }, step === 0 ? t("back") : t("g_prev")),
                    step < 3 ? (window.SP_REACT.createElement(GButton, { on: canNext, disabled: busy || !canNext, onClick: () => setStep(step + 1) }, t("g_next"))) : (window.SP_REACT.createElement(GButton, { on: allOk, onClick: () => DFL.Navigation.NavigateBack() }, t("g_done")))))),
        window.SP_REACT.createElement(Signature, null)));
}

const GEMINI_KEYS_URL = "https://aistudio.google.com/apikey";
const OPENROUTER_KEYS_URL = "https://openrouter.ai/keys";
const ROW$1 = { "flow-children": "horizontal" };
const openUrl = (url) => {
    const nav = DFL.Navigation;
    if (nav && typeof nav.NavigateToExternalWeb === "function")
        nav.NavigateToExternalWeb(url);
    else
        window.open(url, "_blank");
};
function MainPage() {
    useQamPause(); // boxes ocultas com a UI do plugin aberta (0.8.6)
    const [cfg, setCfg] = SP_REACT.useState(null);
    const [models, setModels] = SP_REACT.useState([]);
    const [model, setModel] = SP_REACT.useState("auto");
    const [fallback, setFallback] = SP_REACT.useState(true);
    const [keyInput, setKeyInput] = SP_REACT.useState("");
    const [orInput, setOrInput] = SP_REACT.useState("");
    const [busy, setBusy] = SP_REACT.useState(false);
    const [msg, setMsg] = SP_REACT.useState("");
    const [result, setResult] = SP_REACT.useState(null);
    const apply = (s) => {
        setCfg(s);
        setModel(s.gemini_model);
        setFallback(s.fallback_google);
    };
    SP_REACT.useEffect(() => {
        let alive = true;
        getSettings()
            .then((s) => { if (alive)
            apply(s); })
            .catch(() => { if (alive)
            setMsg(te("unknown")); });
        getModels()
            .then((m) => { if (alive)
            setModels(m); })
            .catch(() => undefined);
        return () => { alive = false; };
    }, []);
    /** Grava o que está na tela. Devolve false se uma chave digitada foi recusada. */
    const persist = async () => {
        const patch = { gemini_model: model, fallback_google: fallback };
        const typed = keyInput.trim();
        const typedOr = orInput.trim();
        if (typed)
            patch.api_key = typed;
        if (typedOr)
            patch.openrouter_key = typedOr;
        const s = await saveSettings(patch);
        apply(s);
        if ((typed && s.key_last4 !== typed.slice(-4)) || (typedOr && s.or_key_last4 !== typedOr.slice(-4))) {
            setMsg(te("key_format"));
            return false;
        }
        setKeyInput("");
        setOrInput("");
        return true;
    };
    const run = async (job) => {
        setBusy(true);
        setMsg("");
        setResult(null);
        try {
            await job();
        }
        catch {
            setMsg(te("unknown"));
        }
        finally {
            setBusy(false);
        }
    };
    const onSave = () => run(async () => { if (await persist())
        setMsg(t("saved")); });
    const onTest = () => run(async () => { if (await persist())
        setResult(await testTranslation()); });
    const onRemove = (field) => run(async () => {
        apply(await saveSettings({ [field]: "" }));
        setMsg(t("key_removed"));
    });
    /** Lê a chave copiada no navegador do Steam e já salva. */
    const onPaste = (field) => run(async () => {
        let txt = "";
        try {
            txt = (await navigator.clipboard.readText()).trim();
        }
        catch {
            setMsg(t("paste_fail"));
            return;
        }
        if (!/^[\x21-\x7e]{16,256}$/.test(txt)) {
            setMsg(t("paste_bad"));
            return;
        }
        apply(await saveSettings({ [field]: txt }));
        setMsg(t("pasted"));
    });
    const off = !cfg || busy;
    const modelOptions = [{ data: "auto", label: t("model_auto") }, ...models.map((m) => ({ data: m, label: m }))];
    if (model !== "auto" && !models.includes(model))
        modelOptions.push({ data: model, label: model });
    return (window.SP_REACT.createElement(DFL.Focusable, { className: "px-full px-glass-scope", onCancel: () => DFL.Navigation.NavigateBack() },
        window.SP_REACT.createElement("style", null, CSS_ALL),
        window.SP_REACT.createElement("div", { className: "px-row" },
            window.SP_REACT.createElement("b", { className: "px-title" }, t("app")),
            window.SP_REACT.createElement("span", { className: "px-hint", style: { padding: 0 } },
                t("lang_label"),
                ": ",
                t("lang_value"))),
        window.SP_REACT.createElement(DFL.Focusable, { className: "px-btnrow", ...ROW$1 },
            window.SP_REACT.createElement(GButton, { on: true, disabled: off, onClick: onSave }, t("save")),
            window.SP_REACT.createElement(GButton, { disabled: off, onClick: onTest }, busy ? t("testing") : t("test")),
            window.SP_REACT.createElement(GButton, { onClick: () => DFL.Navigation.NavigateBack() }, t("back"))),
        window.SP_REACT.createElement("div", { className: "px-scroll" },
            window.SP_REACT.createElement("div", { className: "px-panel px-col" },
                window.SP_REACT.createElement("div", { className: "px-label" }, t("sec_gemini")),
                window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("howto")),
                window.SP_REACT.createElement(DFL.Focusable, { className: "px-btnrow", ...ROW$1 },
                    window.SP_REACT.createElement(GButton, { disabled: busy, onClick: () => openUrl(GEMINI_KEYS_URL) }, t("get_key")),
                    window.SP_REACT.createElement(GButton, { disabled: off, onClick: () => onPaste("api_key") }, t("paste")),
                    cfg?.has_key && window.SP_REACT.createElement(GButton, { disabled: off, onClick: () => onRemove("api_key") }, t("remove_key"))),
                window.SP_REACT.createElement(DFL.TextField, { label: t("api_key"), description: cfg?.has_key ? t("key_saved", { hint: cfg.key_last4 }) : t("key_none"), placeholder: t("api_key_ph"), value: keyInput, ...{ bIsPassword: true }, onChange: (e) => setKeyInput(e.target.value) }),
                window.SP_REACT.createElement(DFL.DropdownItem, { label: t("model"), description: t("model_desc"), rgOptions: modelOptions, selectedOption: model, onChange: (o) => setModel(o.data) })),
            window.SP_REACT.createElement("div", { className: "px-panel px-col", style: { marginTop: 10 } },
                window.SP_REACT.createElement("div", { className: "px-label" }, t("sec_or")),
                window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("howto_or")),
                window.SP_REACT.createElement(DFL.Focusable, { className: "px-btnrow", ...ROW$1 },
                    window.SP_REACT.createElement(GButton, { disabled: busy, onClick: () => openUrl(OPENROUTER_KEYS_URL) }, t("get_key")),
                    window.SP_REACT.createElement(GButton, { disabled: off, onClick: () => onPaste("openrouter_key") }, t("paste")),
                    cfg?.has_or_key && window.SP_REACT.createElement(GButton, { disabled: off, onClick: () => onRemove("openrouter_key") }, t("remove_key"))),
                window.SP_REACT.createElement(DFL.TextField, { label: t("or_key"), description: cfg?.has_or_key ? t("key_saved", { hint: cfg.or_key_last4 }) : t("key_none"), placeholder: t("api_key_ph"), value: orInput, ...{ bIsPassword: true }, onChange: (e) => setOrInput(e.target.value) })),
            window.SP_REACT.createElement("div", { className: "px-panel px-col", style: { marginTop: 10 } },
                window.SP_REACT.createElement("div", { className: "px-label" }, t("sec_google")),
                window.SP_REACT.createElement(DFL.ToggleField, { label: t("fallback"), checked: fallback, onChange: (v) => setFallback(v) })),
            (msg || result) && (window.SP_REACT.createElement("div", { className: "px-hint" },
                msg,
                result && result.ok && (window.SP_REACT.createElement(window.SP_REACT.Fragment, null,
                    t("test_ok", { ms: result.ms, service: `${result.service ?? ""} · ${result.model ?? ""}` }),
                    window.SP_REACT.createElement("br", null),
                    window.SP_REACT.createElement("b", null, result.text))),
                result && result.attempts && result.attempts.length > 0 && (!result.ok || result.attempts.length > 1) && (window.SP_REACT.createElement("div", { style: { opacity: 0.7 } }, result.attempts.map((a, i) => (window.SP_REACT.createElement("div", { key: i },
                    a.model,
                    ": ",
                    a.error ? te(a.error) : "OK",
                    " (",
                    a.ms,
                    " ms)"))))),
                result && !result.ok && (window.SP_REACT.createElement(window.SP_REACT.Fragment, null,
                    t("test_fail", { error: te(result.error) }),
                    result.detail ? window.SP_REACT.createElement("div", { style: { opacity: 0.7 } }, result.detail) : null))))),
        window.SP_REACT.createElement(Signature, null)));
}

/**
 * Boxes traduzidas por cima do jogo.
 *
 * Desenhar na camada global não basta: sem pedir composição ao Steam, essa camada
 * só é composta na tela quando a UI do Steam está visível (QAM/menu aberto) — foi
 * o sintoma até a 0.8.4. O que faz as boxes aparecerem com o QAM fechado é manter
 * um pedido de composição mínima no nível Notification enquanto há boxes: o
 * Gamescope compõe a camada do Steam acima do jogo e o input continua no jogo.
 * Mecanismo confirmado nas referências (Decky Translator e Gamu Translator usam o
 * mesmo hook interno do Steam); implementação própria aqui.
 *
 * Se o hook não for encontrado (atualização do Steam pode renomeá-lo), avisamos o
 * backend, que tenta o helper X11 como reserva e expõe o motivo na tela do
 * automático.
 */
const COMPOSITION_NOTIFICATION = 1;
function isCompositionHook(fn) {
    if (typeof fn !== "function")
        return false;
    const src = Function.prototype.toString.call(fn);
    return (src.includes("AddMinimumCompositionStateRequest") &&
        src.includes("ChangeMinimumCompositionStateRequest") &&
        src.includes("RemoveMinimumCompositionStateRequest") &&
        !src.includes("m_mapCompositionStateRequests"));
}
function findCompositionHook() {
    const ui = DFL;
    try {
        const findExport = ui.findModuleExport;
        if (typeof findExport === "function") {
            const found = findExport((e) => isCompositionHook(e));
            if (isCompositionHook(found))
                return found;
        }
        const findChild = ui.findModuleChild;
        if (typeof findChild === "function") {
            const found = findChild((m) => {
                if (!m || typeof m !== "object")
                    return undefined;
                for (const prop of Object.keys(m)) {
                    const fn = m[prop];
                    if (isCompositionHook(fn))
                        return fn;
                }
                return undefined;
            });
            if (isCompositionHook(found))
                return found;
        }
    }
    catch {
        /* sem hook: o backend tenta o helper X11 e avisa na tela do automático */
    }
    return null;
}
const useComposition = findCompositionHook();
/** Não desenha nada: só segura o pedido de composição enquanto montado. */
function CompositionRequest() {
    // useComposition é constante do módulo (hook do Steam ou null); a chamada é
    // estável entre renders deste componente.
    if (useComposition)
        useComposition(COMPOSITION_NOTIFICATION);
    return null;
}
function OverlayLayer() {
    const [v, setV] = SP_REACT.useState(null);
    SP_REACT.useEffect(() => {
        const on = (...args) => {
            try {
                setV(JSON.parse(String(args[0])));
            }
            catch {
                /* ignora */
            }
        };
        addEventListener("overlay_state", on);
        // Diz ao backend se o caminho principal (composição) existe neste Steam.
        setOverlayComposition(useComposition !== null).catch(() => undefined);
        getOverlay().then(setV).catch(() => undefined);
        return () => removeEventListener("overlay_state", on);
    }, []);
    // Oculto com a UI do plugin aberta (QAM/páginas): nada sobre as configurações.
    if (!v || v.phase === "off" || v.phase === "B" || v.configuring || v.qam_open || v.items.length === 0)
        return null;
    const st = { ...DEFAULT_BOX_STYLE, ...(v.style ?? {}) };
    const vw = window.innerWidth || 1280;
    const vh = window.innerHeight || 800;
    const scale = vw / 1280; // px do painel são na escala lógica de 1280
    const panelFont = Math.max(10 * scale, st.text_size * scale);
    const minFont = Math.min(panelFont, 10 * scale);
    const margin = st.margin * scale;
    const color = st.text_color === "white" ? "#ffffff" : "#ffd94d";
    return (window.SP_REACT.createElement(window.SP_REACT.Fragment, null,
        useComposition ? window.SP_REACT.createElement(CompositionRequest, null) : null,
        window.SP_REACT.createElement("div", { style: { position: "fixed", inset: 0, pointerEvents: "none", zIndex: 7002 } }, v.items.map((it) => {
            const [x, y, w, h] = it.rect;
            const layout = it.layout ?? {};
            // Limitador (0.8.9.2, mesma regra do helper): a largura máxima é a
            // da escrita original com folga — 1,15x parágrafo/texto longo,
            // 1,45x rótulo curto, teto de 92% da tela — e o texto quebra
            // dentro dela, em vez de virar uma linha atravessando a tela.
            const PARA_WIDTH_FACTOR = 1.15;
            const LABEL_WIDTH_FACTOR = 1.45;
            const origW = w * vw;
            const origH = h * vh;
            const longText = it.text.length > 64 || (layout.lines ?? 0) > 1 ||
                origH >= panelFont * 1.25 * 1.8;
            const maxTextW = Math.max(24, Math.min(vw * 0.92 - 2 * margin, origW * (longText ? PARA_WIDTH_FACTOR : LABEL_WIDTH_FACTOR)));
            // 0.8.10: painel é teto; a fonte acompanha o tamanho original da
            // letra (com mínimo legível) e diminui antes de a box crescer
            // sobre outro bloco. Mesma fórmula do helper X11.
            const GLYPH_TO_FONT = 1.32;
            let font = layout.glyph_h
                ? Math.max(minFont, Math.min(panelFont, layout.glyph_h * vh * GLYPH_TO_FONT))
                : panelFont;
            const pitchFor = (px) => {
                const original = (layout.lines ?? 0) > 1 && layout.line_h
                    ? (layout.line_h + (layout.line_gap ?? 0)) * vh
                    : px * 1.25;
                return Math.max(px * 1.12, Math.min(px * 1.40, original));
            };
            const measure = (px) => {
                const estTextW = it.text.length * px * 0.58;
                const bw = Math.min(vw * 0.92, Math.max(Math.min(origW + 2 * margin, maxTextW + 2 * margin), Math.min(estTextW, maxTextW) + 2 * margin));
                const lines = Math.max(1, Math.ceil(estTextW / Math.max(24, bw - 2 * margin)));
                return { bw, lines, pitch: pitchFor(px) };
            };
            let fitted = measure(font);
            for (let i = 0; i < 10 && font > minFont &&
                fitted.lines * fitted.pitch + margin > origH + margin; i += 1) {
                font = Math.max(minFont, font * 0.92);
                fitted = measure(font);
            }
            const { bw, lines, pitch } = fitted;
            const multiline = lines > 1;
            const bh = Math.min(vh - 16, Math.max(origH + margin, lines * pitch + margin));
            // Multilinha ancora no canto superior esquerdo e cresce para baixo;
            // uma linha continua centrada no rect original. Clamp na tela.
            const rawLeft = multiline ? x * vw - margin : (x + w / 2) * vw - bw / 2;
            const rawTop = multiline ? y * vh - margin / 2 : (y + h / 2) * vh - bh / 2;
            const left = Math.max(8, Math.min(rawLeft, vw - bw - 8));
            const top = Math.max(8, Math.min(rawTop, vh - bh - 8));
            return (window.SP_REACT.createElement("div", { key: it.id, style: {
                    position: "absolute", left, top, width: bw, minHeight: bh,
                    boxSizing: "border-box", overflow: "hidden", display: "flex",
                    alignItems: multiline ? "flex-start" : "center",
                    justifyContent: multiline ? "flex-start" : "center",
                    textAlign: multiline ? "left" : "center",
                    padding: `${margin / 2}px ${margin}px`,
                    background: `rgba(0,0,0,${st.opacity / 100})`, color, fontWeight: 700,
                    borderRadius: 6, lineHeight: pitch / font, fontSize: font, wordBreak: "break-word",
                    overflowWrap: "break-word", whiteSpace: "normal",
                } }, it.text));
        }))));
}

/** Maior tamanho de letra (px) em que o texto cabe na caixa (estimativa: letra ~0,55 da altura). */
const fit = (text, w, h) => {
    for (let s = Math.min(34, Math.floor(h * 0.9)); s >= 9; s--) {
        const perLine = Math.max(1, Math.floor(w / (s * 0.58)));
        if (Math.ceil(text.length / perLine) * s * 1.2 <= h)
            return s;
    }
    return 9;
};
function OverlayPage() {
    const [res, setRes] = SP_REACT.useState(null);
    const [show, setShow] = SP_REACT.useState(true);
    SP_REACT.useEffect(() => {
        const load = () => getScreenResult().then(setRes).catch(() => setRes({ ok: false, error: "unknown" }));
        void load();
        addEventListener("screen_done", load);
        return () => removeEventListener("screen_done", load);
    }, []);
    const vw = window.innerWidth || 1280;
    const vh = window.innerHeight || 800;
    const w = res?.w || 16;
    const h = res?.h || 10;
    const scale = Math.min(vw / w, vh / h);
    const bw = Math.round(w * scale);
    const bh = Math.round(h * scale);
    const items = res?.items ?? [];
    return (window.SP_REACT.createElement(DFL.Focusable, { className: "px-ovl", onCancel: () => DFL.Navigation.NavigateBack() },
        window.SP_REACT.createElement("style", null, CSS_ALL),
        res?.ok && res.frame ? (window.SP_REACT.createElement("div", { style: { position: "absolute", left: Math.round((vw - bw) / 2), top: Math.round((vh - bh) / 2), width: bw, height: bh } },
            window.SP_REACT.createElement("img", { src: res.frame, alt: "", style: { position: "absolute", inset: 0, width: "100%", height: "100%" } }),
            show && items.map((it) => {
                const [x, y, rw, rh] = it.rect;
                const pw = rw * bw;
                const ph = rh * bh;
                return (window.SP_REACT.createElement("div", { key: it.id, style: {
                        position: "absolute", left: `${x * 100}%`, top: `${y * 100}%`, width: `${rw * 100}%`, height: `${rh * 100}%`,
                        boxSizing: "border-box", overflow: "hidden", display: "flex", alignItems: "center", justifyContent: "center",
                        textAlign: "center", padding: "1px 3px", background: "rgba(14,16,30,.92)", color: "#fff", fontWeight: 700,
                        border: "1px solid rgba(180,140,255,.7)", borderRadius: 3, lineHeight: 1.2, pointerEvents: "none",
                        fontSize: fit(it.text, pw - 6, ph - 2),
                    } }, it.text));
            }))) : res?.ok ? (window.SP_REACT.createElement("div", { style: { position: "absolute", inset: 0, overflowY: "auto", padding: "28px 24px 70px", color: "#fff" } },
            window.SP_REACT.createElement("div", { style: { fontSize: 16, marginBottom: 12, textAlign: "center" } }, t("ovl_nopic")),
            items.map((it) => (window.SP_REACT.createElement("div", { key: it.id, style: { margin: "0 auto 10px", maxWidth: 900, fontSize: 20, lineHeight: 1.3 } },
                window.SP_REACT.createElement("div", { style: { opacity: 0.55, fontSize: 13 } }, it.original),
                window.SP_REACT.createElement("div", { style: { fontWeight: 700 } }, it.text)))))) : (window.SP_REACT.createElement("div", { className: "px-ovl-msg" }, res === null ? "…" : res.error === "no_screen" ? t("ovl_none") : te(res.error))),
        res?.ok && items.length === 0 && window.SP_REACT.createElement("div", { className: "px-ovl-msg", style: { top: "auto", bottom: 70 } }, t("scr_empty")),
        window.SP_REACT.createElement(DFL.Focusable, { className: "px-ovl-bar", ...{ "flow-children": "horizontal" } },
            window.SP_REACT.createElement(GButton, { on: true, autoFocus: true, onClick: () => setShow((v) => !v) }, show ? t("ovl_hide") : t("ovl_show")),
            window.SP_REACT.createElement(GButton, { onClick: () => DFL.Navigation.NavigateBack() }, t("ovl_close")))));
}

const ROW = { "flow-children": "horizontal" };
// Salto das setas: quanto cada toque move ou muda o tamanho, em % da tela.
const JUMPS = [[1, "rg_j1"], [2, "rg_j2"], [5, "rg_j3"]];
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
// Mesma conta do backend (regions.py): área (% da tela) x 2 / intervalo; região desativada não custa.
const costOf = (r) => (r.enabled ? Math.round((r.w * r.h * 100 * 2) / r.interval) : 0);
let seq = 0;
function RegionsPage() {
    useConfiguringPause(); // boxes pausadas/limpas enquanto configura
    const app = DFL.Router?.MainRunningApp;
    const key = app?.appid ? String(app.appid) : "default";
    const gameName = app?.display_name ?? "";
    const [profile, setProfile] = SP_REACT.useState(null);
    const [regions, setRegions] = SP_REACT.useState([]);
    const [sel, setSel] = SP_REACT.useState("");
    const [dirty, setDirty] = SP_REACT.useState(false);
    const [cap, setCap] = SP_REACT.useState({ has: false });
    const [ocr, setOcr] = SP_REACT.useState(null);
    const [busy, setBusy] = SP_REACT.useState(false);
    const [msg, setMsg] = SP_REACT.useState("");
    const [lines, setLines] = SP_REACT.useState(null);
    const [scores, setScores] = SP_REACT.useState(null);
    const [step, setStep] = SP_REACT.useState(2);
    const [ocrLang, setOcrLang] = SP_REACT.useState("english");
    const apply = (p) => {
        setProfile(p);
        setRegions(p.regions);
        setSel((cur) => (p.regions.some((r) => r.id === cur) ? cur : (p.regions[0]?.id ?? "")));
        setDirty(false);
    };
    SP_REACT.useEffect(() => {
        let alive = true;
        getSettings().then((c) => setOcrLang(c.ocr_language || "english")).catch(() => undefined);
        const onDone = (ok, _ms, error, detail) => {
            getLastCapture().then(setCap).catch(() => undefined);
            setMsg(ok ? "" : `${t("cap_fail", { error: te(error || "gst_failed") })}${detail ? ` ${t("cap_detail", { detail })}` : ""}`);
        };
        addEventListener("capture_done", onDone);
        Promise.all([getRegions(key), getLastCapture(), ocrStatus()])
            .then(([p, c, o]) => {
            if (!alive)
                return;
            apply(p);
            setCap(c);
            setOcr(o);
        })
            .catch(() => {
            if (alive)
                setMsg(te("unknown"));
        });
        return () => {
            alive = false;
            removeEventListener("capture_done", onDone);
        };
    }, []);
    // Enquanto baixa um modelo, atualiza o estado a cada 2 s.
    const downloading = ocr?.download.running ?? false;
    SP_REACT.useEffect(() => {
        if (!downloading)
            return;
        const id = setInterval(() => {
            ocrStatus().then(setOcr).catch(() => undefined);
        }, 2000);
        return () => clearInterval(id);
    }, [downloading]);
    const cur = regions.find((r) => r.id === sel);
    const maxRegions = profile?.limits.max_regions ?? 6;
    const budget = profile?.limits.budget ?? 60;
    const total = regions.reduce((s, r) => s + costOf(r), 0);
    const ready = ocr?.state === "ready";
    const fam = ocr?.families.find((f) => f.id === cur?.lang);
    const needModel = !!cur && !!fam && !fam.installed;
    const labelOf = (f) => ocr?.families.find((x) => x.id === f)?.label ?? f;
    const langOptions = (ocr?.families ?? []).length
        ? (ocr?.families ?? []).map((f) => ({ data: f.id, label: f.installed ? f.label : `${f.label} · ${f.size_mb} MB` }))
        : [{ data: "english", label: "English" }];
    const pick = (id) => {
        setSel(id);
        setLines(null);
        setScores(null);
        setMsg("");
    };
    const round3 = (v) => Math.round(v * 1000) / 1000;
    // Mover e redimensionar agem só na região selecionada.
    const move = (dx, dy) => {
        if (!cur)
            return;
        patch(cur.id, { x: round3(clamp(cur.x + dx, 0, 1 - cur.w)), y: round3(clamp(cur.y + dy, 0, 1 - cur.h)) });
    };
    const resize = (dw, dh) => {
        if (!cur)
            return;
        patch(cur.id, { w: round3(clamp(cur.w + dw, 0.02, 1 - cur.x)), h: round3(clamp(cur.h + dh, 0.02, 1 - cur.y)) });
    };
    const d = step / 100;
    const patch = (id, ch) => {
        setRegions((rs) => rs.map((r) => (r.id === id ? { ...r, ...ch } : r)));
        setDirty(true);
    };
    const newRegion = (over) => ({
        id: `r${Date.now().toString(36)}${seq++}`, name: "", x: 0.1, y: 0.78, w: 0.8, h: 0.16,
        lang: ocrLang, mode: "auto", interval: 2, enabled: true, ...over,
    });
    const add = (over = {}) => {
        if (regions.length >= maxRegions) {
            setMsg(t("rg_max"));
            return;
        }
        const r = newRegion(over);
        setRegions((rs) => [...rs, r]);
        setSel(r.id);
        setDirty(true);
        setMsg("");
    };
    const del = () => {
        if (!cur)
            return;
        const rest = regions.filter((r) => r.id !== cur.id);
        setRegions(rest);
        setSel(rest[0]?.id ?? "");
        setDirty(true);
    };
    const run = async (job) => {
        setBusy(true);
        setMsg("");
        try {
            await job();
        }
        catch {
            setMsg(te("unknown"));
        }
        finally {
            setBusy(false);
        }
    };
    const onSave = () => run(async () => {
        const p = await saveRegions(key, gameName, regions);
        apply(p);
        setMsg(p.warnings.length ? p.warnings.map((w) => t(`warn_${w}`)).join(" ") : t("rg_saved"));
    });
    // Acha todos os lugares com texto; os que já estão marcados ficam como estão.
    const onFind = () => run(async () => {
        setLines(null);
        setScores(null);
        const res = await ocrDetectRegions();
        if (!res.ok) {
            setMsg(te(res.error) + (res.detail ? `: ${res.detail}` : ""));
            return;
        }
        const rects = res.rects ?? [];
        if (rects.length === 0) {
            setMsg(t("rg_found_none"));
            return;
        }
        // Igual ao guia: substitui as áreas anteriores pelas achadas e já salva.
        const list = fromFinds(regions, rects, maxRegions);
        const p = await saveRegions(key, gameName, list);
        const had = regions.length > 0;
        apply(p);
        setMsg(t(had ? "rg_found_replaced" : "rg_found", { n: p.regions.length }));
    });
    const onTest = () => run(async () => {
        if (!cur)
            return;
        setLines(null);
        setScores(null);
        const res = await ocrRead(cur.lang, [cur.x, cur.y, cur.w, cur.h]);
        if (!res.ok) {
            setMsg(te(res.error) + (res.detail ? `: ${res.detail}` : ""));
            return;
        }
        setLines(res.lines ?? []);
        setMsg(t("rg_lines", { n: res.lines?.length ?? 0, ms: res.ms ?? 0 }));
    });
    const onDetectLang = () => run(async () => {
        if (!cur)
            return;
        setLines(null);
        setScores(null);
        const res = await ocrDetectLang([cur.x, cur.y, cur.w, cur.h]);
        if (!res.ok) {
            setMsg(te(res.error) + (res.detail ? `: ${res.detail}` : ""));
            return;
        }
        setScores(res.scores ?? []);
        if (res.best) {
            patch(cur.id, { lang: res.best });
            setMsg(t("rg_lang_best", { lang: labelOf(res.best) }));
        }
        else {
            setMsg(t("rg_lang_none"));
        }
    });
    const onShoot = async () => {
        setMsg("");
        try {
            const r = await captureNow(5);
            setMsg(r.started ? t("cap_started", { s: 5 })
                : r.retry_in ? t("cap_busy_retry", { s: r.retry_in }) : t("cap_busy"));
        }
        catch {
            setMsg(te("unknown"));
        }
    };
    const onDownload = () => run(async () => {
        if (!cur)
            return;
        await ocrInstallFamily(cur.lang);
        setOcr(await ocrStatus());
    });
    const over = total > budget;
    const canOcr = !busy && ready && !!cap.ok;
    return (window.SP_REACT.createElement(DFL.Focusable, { className: "px-full px-glass-scope", onCancel: () => DFL.Navigation.NavigateBack() },
        window.SP_REACT.createElement("style", null, CSS_ALL),
        window.SP_REACT.createElement("div", { className: "px-row" },
            window.SP_REACT.createElement("b", { className: "px-title" }, t("rg_title")),
            window.SP_REACT.createElement("span", { className: "px-hint", style: { padding: 0 } }, gameName ? t("rg_game", { name: gameName }) : t("rg_default"))),
        window.SP_REACT.createElement("div", { className: "px-edit" },
            window.SP_REACT.createElement("div", { className: "px-edit-l" }, cap.preview ? (window.SP_REACT.createElement("div", { className: "px-shot" },
                window.SP_REACT.createElement("img", { src: cap.preview, alt: "" }),
                regions.map((r, i) => (window.SP_REACT.createElement("div", { key: r.id, onClick: () => pick(r.id), style: {
                        position: "absolute", left: `${r.x * 100}%`, top: `${r.y * 100}%`, width: `${r.w * 100}%`, height: `${r.h * 100}%`,
                        boxSizing: "border-box", fontSize: 13, fontWeight: 700, lineHeight: 1, padding: 2,
                        border: `2px solid ${r.id === sel ? "#ffffff" : "#7c5cff"}`,
                        background: r.id === sel ? "rgba(124,92,255,.35)" : "rgba(124,92,255,.14)",
                        opacity: r.enabled ? 1 : 0.4,
                    } }, i + 1))))) : (window.SP_REACT.createElement("div", { className: "px-col" },
                window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("rg_need_capture")),
                window.SP_REACT.createElement(DFL.Focusable, { className: "px-btnrow", ...ROW },
                    window.SP_REACT.createElement(GButton, { on: true, onClick: () => void onShoot() }, cap.error ? t("cap_retry") : t("g_shoot")),
                    window.SP_REACT.createElement(GButton, { onClick: () => DFL.Navigation.Navigate(ROUTE_GUIDE) }, t("guide_open")))))),
            window.SP_REACT.createElement("div", { className: "px-edit-r" },
                window.SP_REACT.createElement(DFL.Focusable, { className: "px-btnrow", ...ROW },
                    regions.map((r, i) => (window.SP_REACT.createElement(GButton, { key: r.id, on: r.id === sel, disabled: busy, onClick: () => pick(r.id) }, i + 1))),
                    regions.length < maxRegions && window.SP_REACT.createElement(GButton, { disabled: busy, onClick: () => add() }, "+")),
                window.SP_REACT.createElement(DFL.Focusable, { className: "px-btnrow", ...ROW },
                    window.SP_REACT.createElement(GButton, { on: regions.length === 0, disabled: !canOcr, onClick: onFind }, busy ? t("rg_finding") : t("rg_find"))),
                window.SP_REACT.createElement(DFL.Focusable, { className: "px-btnrow", ...ROW },
                    window.SP_REACT.createElement(GButton, { on: dirty, disabled: busy || !profile, onClick: onSave }, t("rg_save")),
                    window.SP_REACT.createElement(GButton, { disabled: busy || !cur, onClick: del }, t("rg_del")),
                    window.SP_REACT.createElement(GButton, { onClick: () => DFL.Navigation.NavigateBack() }, t("back"))),
                regions.length === 0 && window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("rg_none")),
                !ready && window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("rg_need_ocr")),
                dirty && window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("rg_unsaved")),
                msg && window.SP_REACT.createElement("div", null, msg),
                cur && (window.SP_REACT.createElement(window.SP_REACT.Fragment, null,
                    window.SP_REACT.createElement("div", { className: "px-panel px-col" },
                        window.SP_REACT.createElement("div", { className: "px-label", style: { marginBottom: 0 } },
                            t("rg_region", { n: regions.indexOf(cur) + 1 }),
                            " \u00B7 ",
                            t("rg_grp_pos")),
                        window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("rg_move")),
                        window.SP_REACT.createElement(DFL.Focusable, { className: "px-btnrow", ...ROW },
                            window.SP_REACT.createElement(GButton, { onClick: () => move(-d, 0) }, "\u25C0"),
                            window.SP_REACT.createElement(GButton, { onClick: () => move(0, -d) }, "\u25B2"),
                            window.SP_REACT.createElement(GButton, { onClick: () => move(0, d) }, "\u25BC"),
                            window.SP_REACT.createElement(GButton, { onClick: () => move(d, 0) }, "\u25B6")),
                        window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("rg_size")),
                        window.SP_REACT.createElement(DFL.Focusable, { className: "px-btnrow", ...ROW },
                            window.SP_REACT.createElement(GButton, { onClick: () => resize(-d, 0) }, "\u2194 \u2212"),
                            window.SP_REACT.createElement(GButton, { onClick: () => resize(d, 0) }, "\u2194 +"),
                            window.SP_REACT.createElement(GButton, { onClick: () => resize(0, -d) }, "\u2195 \u2212"),
                            window.SP_REACT.createElement(GButton, { onClick: () => resize(0, d) }, "\u2195 +")),
                        window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("rg_jump")),
                        window.SP_REACT.createElement(DFL.Focusable, { className: "px-btnrow", ...ROW }, JUMPS.map(([n, k]) => (window.SP_REACT.createElement(GButton, { key: n, on: step === n, onClick: () => setStep(n) }, t(k))))),
                        window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("rg_jump_hint", { n: step })),
                        window.SP_REACT.createElement(DFL.Focusable, { className: "px-btnrow", ...ROW },
                            window.SP_REACT.createElement(GButton, { on: true, disabled: !canOcr || needModel, onClick: onTest }, t("rg_test"))),
                        lines && lines.length === 0 && window.SP_REACT.createElement("div", null, t("rg_nolines")),
                        lines && lines.slice(0, 6).map((l, i) => (window.SP_REACT.createElement("div", { key: i },
                            l.text,
                            " ",
                            window.SP_REACT.createElement("span", { style: { opacity: 0.5 } },
                                Math.round(l.score * 100),
                                "%"))))),
                    window.SP_REACT.createElement("div", { className: "px-panel px-col" },
                        window.SP_REACT.createElement("div", { className: "px-label", style: { marginBottom: 0 } }, t("rg_grp_when")),
                        window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("rg_when_auto")),
                        window.SP_REACT.createElement(DFL.SliderField, { label: t("rg_interval"), value: cur.interval, min: 1, max: 10, step: 1, showValue: true, onChange: (v) => patch(cur.id, { interval: v }) }),
                        window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("rg_interval_hint")),
                        window.SP_REACT.createElement(DFL.ToggleField, { label: t("rg_enabled"), checked: cur.enabled, onChange: (v) => patch(cur.id, { enabled: v }) }),
                        window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0, color: over ? "#e5484d" : undefined } }, t("rg_cost", { total, budget })),
                        window.SP_REACT.createElement("div", { style: { height: 6, borderRadius: 3, background: "rgba(255,255,255,.12)" } },
                            window.SP_REACT.createElement("div", { style: { width: `${Math.min(100, (total / budget) * 100)}%`, height: "100%", borderRadius: 3, background: over ? "#e5484d" : "#7c5cff" } }))),
                    window.SP_REACT.createElement("div", { className: "px-panel px-col" },
                        window.SP_REACT.createElement("div", { className: "px-label", style: { marginBottom: 0 } }, t("rg_grp_lang")),
                        window.SP_REACT.createElement(DFL.DropdownItem, { label: t("rg_lang"), rgOptions: langOptions, selectedOption: cur.lang, onChange: (o) => patch(cur.id, { lang: o.data }) }),
                        window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("rg_lang_hint")),
                        needModel && (window.SP_REACT.createElement(DFL.Focusable, { className: "px-btnrow", ...ROW },
                            window.SP_REACT.createElement(GButton, { disabled: busy || downloading || !ready, onClick: onDownload }, downloading ? t("rg_downloading") : t("rg_download", { mb: fam?.size_mb ?? 0 })))),
                        window.SP_REACT.createElement(DFL.Focusable, { className: "px-btnrow", ...ROW },
                            window.SP_REACT.createElement(GButton, { disabled: !canOcr, onClick: onDetectLang }, t("rg_detect_lang"))),
                        scores && scores.map((sc) => (window.SP_REACT.createElement("div", { key: sc.family, style: { opacity: 0.8 } },
                            labelOf(sc.family),
                            ": ",
                            Math.round(sc.score),
                            " (",
                            sc.lines,
                            ")")))))))),
        window.SP_REACT.createElement(Signature, null)));
}

const BUTTON_NAMES = {
    0: "A",
    1: "B",
    2: "X",
    3: "Y",
    4: "D-Cima",
    5: "D-Direita",
    6: "D-Baixo",
    7: "D-Esquerda",
    20: "D-Cima",
    21: "D-Baixo",
    22: "D-Esquerda",
    23: "D-Direita",
    8: "Menu",
    9: "View",
    28: "LT",
    29: "RT",
    30: "LB",
    31: "RB",
    32: "L5",
    33: "R5",
    34: "Guia",
    35: "Select",
    36: "Start",
    37: "L-Pad",
    39: "R-Pad",
    44: "L4",
    45: "R4",
};
function buttonName(id) {
    return BUTTON_NAMES[id] ?? `BTN${id}`;
}
function cleanButtons(raw) {
    if (!Array.isArray(raw) || raw.length !== 2)
        return [];
    const buttons = raw.map((value) => Number(value));
    if (buttons.some((value) => !Number.isInteger(value) || value < 0 || value > 255))
        return [];
    return buttons[0] === buttons[1] ? [] : [...buttons].sort((a, b) => a - b);
}
function comboText(buttons) {
    const clean = cleanButtons(buttons);
    return clean.length === 2 ? `${buttonName(clean[0])} + ${buttonName(clean[1])}` : "";
}
// O "A" que toca em Gravar chega depois que a gravação começa; sem esta
// folga ele entraria sozinho na combinação.
const CAPTURE_GRACE_MS = 250;
const held = new Set();
let cfg = { enabled: false, buttons: [] };
let comboActive = false;
let capture = null;
let inputReg = null;
let trigger = null;
let resumeTimer;
const steamInput = () => window.SteamClient?.Input;
function supported() {
    const input = steamInput();
    return typeof input?.RegisterForControllerInputMessages === "function"
        || typeof input?.RegisterForControllerStateChanges === "function";
}
function applyShortcutState(state) {
    cfg = { enabled: !!state.enabled, buttons: cleanButtons(state.buttons) };
    evaluate();
}
function evaluate() {
    const active = cfg.enabled && cfg.buttons.length === 2 && cfg.buttons.every((b) => held.has(b));
    if (active && !comboActive) {
        comboActive = true;
        try {
            trigger?.();
        }
        catch {
            /* o atalho nunca derruba o plugin */
        }
    }
    else if (!active) {
        comboActive = false;
    }
}
function normalizePressed(value) {
    if (typeof value === "boolean")
        return value;
    if (value === 1 || value === "1" || value === "pressed" || value === "down")
        return true;
    if (value === 0 || value === "0" || value === "released" || value === "up")
        return false;
    return null;
}
function onButton(button, down) {
    if (!Number.isInteger(button) || button < 0 || button > 255)
        return;
    if (down)
        held.add(button);
    else
        held.delete(button);
    const session = capture;
    if (session) {
        if (down) {
            if (Date.now() - session.startedAt < CAPTURE_GRACE_MS || session.preHeld.has(button)) {
                session.preHeld.add(button);
            }
            else {
                session.acc.add(button);
            }
        }
        else {
            session.preHeld.delete(button);
            // A combinação só vale quando tudo foi solto: exatamente 2 botões.
            if (session.acc.size > 0 && held.size === 0) {
                const buttons = Array.from(session.acc).sort((a, b) => a - b);
                if (buttons.length === 2) {
                    session.finish({ ok: true, buttons: [buttons[0], buttons[1]] });
                }
                else if (buttons.length > 2) {
                    session.finish({ ok: false, reason: "count" });
                }
                else {
                    session.acc.clear(); // só 1: continua esperando até o timeout
                }
            }
        }
        return; // gravando nunca dispara o atalho
    }
    evaluate();
}
function captureButtons(timeoutMs = 12000) {
    if (!supported()) {
        return { promise: Promise.resolve({ ok: false, reason: "unsupported" }), cancel: () => undefined };
    }
    const ref = { session: null };
    let timer;
    let settled = false;
    const promise = new Promise((resolve) => {
        const finish = (result) => {
            if (settled)
                return;
            settled = true;
            if (timer !== undefined)
                window.clearTimeout(timer);
            if (capture === ref.session)
                capture = null;
            comboActive = false;
            resolve(result);
        };
        ref.session = { acc: new Set(), preHeld: new Set(held), startedAt: Date.now(), finish };
        capture = ref.session;
        comboActive = false;
        if (!inputReg)
            registerControllerListener();
        timer = window.setTimeout(() => finish({ ok: false, reason: "timeout" }), timeoutMs);
    });
    return { promise, cancel: () => ref.session?.finish({ ok: false, reason: "cancel" }) };
}
function unregisterController() {
    if (!inputReg)
        return;
    try {
        if (typeof inputReg === "function")
            inputReg();
        else if (typeof inputReg.unregister === "function")
            inputReg.unregister();
    }
    catch {
        /* ignora */
    }
    inputReg = null;
}
/**
 * A API mudou entre builds do Steam: mensagens antigas chegam como lista de
 * objetos, builds novos como (controle, botão, apertado). O estado completo
 * é o último recurso.
 */
function registerControllerListener() {
    unregisterController();
    const input = steamInput();
    try {
        if (typeof input?.RegisterForControllerInputMessages === "function") {
            inputReg = input.RegisterForControllerInputMessages((...args) => {
                try {
                    const first = args[0];
                    if (Array.isArray(first)) {
                        for (const event of first) {
                            const button = event?.nA ?? event?.button ?? event?.unButton ?? event?.buttonId;
                            const pressed = normalizePressed(event?.bS ?? event?.pressed ?? event?.isPressed ?? event?.down);
                            if (typeof button === "number" && pressed !== null)
                                onButton(button, pressed);
                        }
                    }
                    else if (typeof args[1] === "number") {
                        const pressed = normalizePressed(args[2]);
                        if (pressed !== null)
                            onButton(args[1], pressed);
                    }
                    else if (first && typeof first === "object") {
                        const button = first.nA ?? first.button ?? first.unButton ?? first.buttonId;
                        const pressed = normalizePressed(first.bS ?? first.pressed ?? first.isPressed ?? first.down);
                        if (typeof button === "number" && pressed !== null)
                            onButton(button, pressed);
                    }
                }
                catch {
                    /* evento estranho não derruba o plugin */
                }
            });
        }
        else if (typeof input?.RegisterForControllerStateChanges === "function") {
            inputReg = input.RegisterForControllerStateChanges((changes) => {
                try {
                    const next = new Set();
                    for (const change of changes ?? []) {
                        const low = Number(change?.ulButtons ?? change?.buttons ?? 0) >>> 0;
                        const high = Number(change?.ulUpperButtons ?? change?.ulButtonsUpper ?? 0) >>> 0;
                        for (let bit = 0; bit < 32; bit++) {
                            if (low & (1 << bit))
                                next.add(bit);
                            if (high & (1 << bit))
                                next.add(bit + 32);
                        }
                    }
                    for (const id of Array.from(held))
                        if (!next.has(id))
                            onButton(id, false);
                    for (const id of Array.from(next))
                        if (!held.has(id))
                            onButton(id, true);
                }
                catch {
                    /* idem */
                }
            });
        }
    }
    catch {
        inputReg = null;
    }
}
// Depois de suspender, o fluxo de mensagens pode parar. Um salto grande do
// relógio num intervalo curto indica retomada: limpa botões presos e religa.
const RESUME_TICK_MS = 10000;
const RESUME_GAP_MS = 30000;
function watchForResume() {
    if (resumeTimer !== undefined)
        return;
    let lastTick = Date.now();
    resumeTimer = window.setInterval(() => {
        const now = Date.now();
        const gap = now - lastTick;
        lastTick = now;
        if (gap < RESUME_GAP_MS)
            return;
        held.clear();
        comboActive = false;
        registerControllerListener();
    }, RESUME_TICK_MS);
}
function startInput(onTrigger) {
    trigger = onTrigger;
    if (!inputReg)
        registerControllerListener();
    watchForResume();
    return supported();
}
function stopInput() {
    unregisterController();
    if (resumeTimer !== undefined) {
        window.clearInterval(resumeTimer);
        resumeTimer = undefined;
    }
    held.clear();
    comboActive = false;
    capture = null;
    trigger = null;
}

const CAPTURE_SECONDS = 12;
function ShortcutPage() {
    useQamPause(); // boxes ocultas com a UI do plugin aberta
    const [state, setState] = SP_REACT.useState(null);
    const [capturing, setCapturing] = SP_REACT.useState(false);
    const [secondsLeft, setSecondsLeft] = SP_REACT.useState(CAPTURE_SECONDS);
    const [msg, setMsg] = SP_REACT.useState("");
    const captureRef = SP_REACT.useRef(null);
    const apply = (next) => {
        setState(next);
        applyShortcutState(next);
    };
    SP_REACT.useEffect(() => {
        getShortcut().then(apply).catch(() => setMsg(t("err_unknown")));
        return () => {
            captureRef.current?.cancel();
            void setShortcutRecording(false).catch(() => undefined);
        };
    }, []);
    SP_REACT.useEffect(() => {
        if (!capturing)
            return undefined;
        const id = window.setInterval(() => setSecondsLeft((left) => Math.max(0, left - 1)), 1000);
        return () => window.clearInterval(id);
    }, [capturing]);
    const toggleCapture = async () => {
        if (captureRef.current) {
            captureRef.current.cancel();
            return;
        }
        setMsg("");
        setSecondsLeft(CAPTURE_SECONDS);
        setCapturing(true);
        await setShortcutRecording(true).catch(() => undefined);
        const handle = captureButtons(CAPTURE_SECONDS * 1000);
        captureRef.current = handle;
        const result = await handle.promise;
        captureRef.current = null;
        setCapturing(false);
        await setShortcutRecording(false).catch(() => undefined);
        if (result.ok) {
            try {
                const next = await setShortcut([...result.buttons]);
                apply(next);
                setMsg(next.supported ? t("sc_saved_combo", { combo: comboText(next.buttons) }) : t("sc_coverage_warn"));
            }
            catch {
                setMsg(t("err_unknown"));
            }
        }
        else if (result.reason === "count") {
            setMsg(t("sc_count"));
        }
        else if (result.reason === "timeout") {
            setMsg(t("sc_timeout"));
        }
        else if (result.reason === "unsupported") {
            setMsg(t("sc_unsupported"));
        }
    };
    const clear = async () => {
        try {
            apply(await clearShortcut());
            setMsg(t("sc_cleared"));
        }
        catch {
            setMsg(t("err_unknown"));
        }
    };
    const toggleEnabled = async (enabled) => {
        try {
            apply(await setShortcutEnabled(enabled));
        }
        catch {
            setMsg(t("err_unknown"));
        }
    };
    const buttons = state?.buttons ?? [];
    const combo = comboText(buttons);
    const hasCombo = buttons.length === 2;
    const coverage = !hasCombo
        ? t("sc_none")
        : !state?.supported
            ? t("sc_coverage_warn")
            : state.covered
                ? t("sc_coverage_ok")
                : t("sc_coverage_search");
    return (window.SP_REACT.createElement(DFL.Focusable, { className: "px-full px-glass-scope", onCancel: () => DFL.Navigation.NavigateBack() },
        window.SP_REACT.createElement("style", null, CSS_ALL),
        window.SP_REACT.createElement(DFL.PanelSection, { title: t("sc_title") },
            window.SP_REACT.createElement(DFL.PanelSectionRow, null,
                window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, t("sc_hint"))),
            window.SP_REACT.createElement(DFL.PanelSectionRow, null,
                window.SP_REACT.createElement("div", null, hasCombo ? t("sc_current_combo", { combo }) : t("sc_none"))),
            hasCombo && (window.SP_REACT.createElement(DFL.PanelSectionRow, null,
                window.SP_REACT.createElement(DFL.ToggleField, { label: t("sc_enabled"), description: t("sc_enabled_sub"), checked: !!state?.enabled, disabled: capturing, onChange: (value) => void toggleEnabled(value) }))),
            window.SP_REACT.createElement(DFL.PanelSectionRow, null,
                window.SP_REACT.createElement("div", { className: "px-hint", style: { padding: 0 } }, capturing ? t("sc_waiting_count", { n: secondsLeft }) : coverage)),
            msg && (window.SP_REACT.createElement(DFL.PanelSectionRow, null,
                window.SP_REACT.createElement("div", null, msg))),
            window.SP_REACT.createElement(DFL.PanelSectionRow, null,
                window.SP_REACT.createElement(DFL.ButtonItem, { layout: "below", disabled: !supported() && !capturing, onClick: () => void toggleCapture() }, capturing ? t("sc_cancel") : hasCombo ? t("sc_record_other") : t("sc_record"))),
            hasCombo && (window.SP_REACT.createElement(DFL.PanelSectionRow, null,
                window.SP_REACT.createElement(DFL.ButtonItem, { layout: "below", disabled: capturing, onClick: () => void clear() }, t("sc_clear")))),
            window.SP_REACT.createElement(DFL.PanelSectionRow, null,
                window.SP_REACT.createElement(DFL.ButtonItem, { layout: "below", onClick: () => DFL.Navigation.NavigateBack() }, t("back"))))));
}

/**
 * Painel único do QAM (desenho aprovado na 0.8.6): ligar/desligar, modo
 * Manual/Automático com tempo de captura, idioma do jogo com download do
 * modelo, ajuste das legendas e chave de API — tudo numa página.
 *
 * 0.8.8: reconstruído com os componentes nativos do Decky
 * (PanelSection/PanelSectionRow/ButtonItem/SliderField/DropdownItem/Field),
 * que já nascem na largura do QAM. O painel antigo lutava com CSS global
 * contra o Field do Steam e vazava/cortava na direita (foto do teste da
 * 0.8.7: dropdown, sliders, "Grande" e cores quebrando de linha).
 * Com o painel aberto as boxes ficam ocultas (useQamPause).
 */
function QamPanel() {
    useQamPause();
    const [cfg, setCfg] = SP_REACT.useState(null);
    const [on, setOn] = SP_REACT.useState(false);
    // Estado intermediário (0.8.9.1): LIGANDO…/DESLIGANDO… com o botão travado
    // até o backend confirmar; sem isso parecia que o toque não pegava e o
    // apertava várias vezes.
    const [transition, setTransition] = SP_REACT.useState("");
    const [version, setVersion] = SP_REACT.useState("");
    const [dlBusy, setDlBusy] = SP_REACT.useState(false);
    const [ocr, setOcr] = SP_REACT.useState(null);
    const [status, setStatus] = SP_REACT.useState(null);
    const [shortcut, setShortcut] = SP_REACT.useState(null);
    const [msg, setMsg] = SP_REACT.useState("");
    const pending = SP_REACT.useRef({});
    const timer = SP_REACT.useRef(null);
    const toggleAt = SP_REACT.useRef(0);
    const toggleWant = SP_REACT.useRef(null);
    SP_REACT.useEffect(() => {
        getSettings().then(setCfg).catch(() => undefined);
        ocrStatus().then(setOcr).catch(() => undefined);
        ping().then((p) => setVersion(p.version || "")).catch(() => undefined);
        getShortcut().then((next) => { setShortcut(next); applyShortcutState(next); }).catch(() => undefined);
        const poll = () => autoStatus().then((s) => {
            setStatus(s);
            const running = !!s.running;
            if (toggleWant.current !== null) {
                if (running === toggleWant.current && !s.transition) {
                    // Backend confirmou: sai do intermediário para o valor final.
                    toggleWant.current = null;
                    setTransition("");
                    setOn(running);
                }
                else if (Date.now() - toggleAt.current > 15000) {
                    // Timeout: volta ao estado real e avisa, sem travar o botão.
                    toggleWant.current = null;
                    setTransition("");
                    setOn(running);
                    setMsg(te("unknown"));
                }
                return; // durante a transição o poll não desfaz o LIGANDO…/DESLIGANDO…
            }
            if (s.transition)
                setTransition(s.transition);
            else {
                setTransition("");
                setOn(running);
            }
        }).catch(() => undefined);
        void poll();
        const id = setInterval(poll, 3000);
        return () => clearInterval(id);
    }, []);
    // Durante Ligando…/Desligando… confirma rápido (poll de 3 s faria o
    // intermediário durar mais que a transição de verdade).
    SP_REACT.useEffect(() => {
        if (!transition)
            return;
        const id = setInterval(() => {
            autoStatus().then((s) => {
                setStatus(s);
                const running = !!s.running;
                if (toggleWant.current !== null && running === toggleWant.current && !s.transition) {
                    toggleWant.current = null;
                    setTransition("");
                    setOn(running);
                }
                else if (toggleWant.current !== null && Date.now() - toggleAt.current > 15000) {
                    toggleWant.current = null;
                    setTransition("");
                    setOn(running);
                    setMsg(te("unknown"));
                }
            }).catch(() => undefined);
        }, 700);
        return () => clearInterval(id);
    }, [transition]);
    const downloading = ocr?.download.running ?? false;
    SP_REACT.useEffect(() => {
        if (!downloading)
            return;
        const id = setInterval(() => {
            ocrStatus().then(setOcr).catch(() => undefined);
        }, 2000);
        return () => clearInterval(id);
    }, [downloading]);
    /** Ajuste local imediato; grava no backend com um respiro (slider não vira enxurrada). */
    const patch = (p) => {
        setCfg((c) => (c ? { ...c, ...p } : c));
        pending.current = { ...pending.current, ...p };
        if (timer.current)
            clearTimeout(timer.current);
        timer.current = setTimeout(() => {
            const body = pending.current;
            pending.current = {};
            saveSettings(body).catch(() => undefined);
        }, 250);
    };
    const toggle = async () => {
        if (transition)
            return; // travado durante Ligando…/Desligando…
        const want = !on;
        setTransition(want ? "starting" : "stopping"); // intermediário imediato
        setMsg("");
        toggleAt.current = Date.now();
        toggleWant.current = want;
        try {
            if (!want) {
                const r = await autoStop();
                if (!r.ok)
                    throw new Error(r.transition ?? "stop");
            }
            else {
                const app = DFL.Router?.MainRunningApp;
                const r = await autoStart(app?.appid ? String(app.appid) : "default", app?.display_name ?? "");
                if (!r.ok) {
                    toggleWant.current = null;
                    setTransition("");
                    setOn(false);
                    setMsg(te(r.error));
                }
            }
            // Sucesso aqui ainda não é o valor final: quem confirma é o poll do
            // autoStatus (running == desejado, sem transição no backend).
        }
        catch {
            toggleWant.current = null;
            setTransition("");
            setOn(!want);
            setMsg(te("unknown"));
        }
    };
    const fam = ocr?.families.find((f) => f.id === (cfg?.ocr_language ?? "english"));
    const langOptions = (ocr?.families ?? []).length
        ? (ocr?.families ?? []).map((f) => ({ data: f.id, label: f.installed ? f.label : `${f.label} · ${f.size_mb} MB` }))
        : [{ data: "english", label: "English" }];
    const onDownloadLang = async () => {
        if (!cfg)
            return;
        setDlBusy(true);
        try {
            await ocrInstallFamily(cfg.ocr_language);
            setOcr(await ocrStatus());
        }
        catch {
            setMsg(t("lang_download_err"));
        }
        finally {
            setDlBusy(false);
        }
    };
    const fmt = (n) => (lang() === "en" ? String(n) : String(n).replace(".", ","));
    const off = !cfg;
    return (window.SP_REACT.createElement("div", { className: "px-qam" },
        window.SP_REACT.createElement("style", null, CSS_ALL),
        window.SP_REACT.createElement(DFL.PanelSection, null,
            window.SP_REACT.createElement(DFL.PanelSectionRow, null,
                window.SP_REACT.createElement("div", { className: "px-qam-head" },
                    window.SP_REACT.createElement("div", null,
                        window.SP_REACT.createElement("div", { className: "px-qam-name" }, t("app")),
                        window.SP_REACT.createElement("div", { className: "px-qam-ver" },
                            version ? `v${version} · ` : "",
                            t("sign"))),
                    window.SP_REACT.createElement(GButton, { className: "px-qam-badge-btn", label: t("sc_title"), onClick: () => DFL.Navigation.Navigate(ROUTE_SHORTCUT) }, shortcut?.buttons.length === 2
                        ? `${t("qam_shortcut")}: ${comboText(shortcut.buttons)}${shortcut.supported ? "" : " ⚠"}`
                        : t("qam_shortcut_record")))),
            shortcut?.buttons.length === 2 && !shortcut.supported && (window.SP_REACT.createElement(DFL.PanelSectionRow, null,
                window.SP_REACT.createElement("div", { className: "px-qam-msg" }, t("sc_coverage_warn")))),
            window.SP_REACT.createElement(DFL.PanelSectionRow, null,
                window.SP_REACT.createElement(DFL.ButtonItem, { layout: "below", bottomSeparator: "none", label: t("qam_active"), description: transition ? t("qam_wait") : on ? t("qam_press_off") : t("qam_press_on"), disabled: !!transition, onClick: () => void toggle() },
                    window.SP_REACT.createElement("span", { className: `px-pill ${transition ? "px-pill-wait" : on ? "px-pill-on" : "px-pill-off"}` }, transition === "starting" ? t("qam_starting")
                        : transition === "stopping" ? t("qam_stopping")
                            : on ? t("qam_on") : t("qam_off")))),
            msg && (window.SP_REACT.createElement(DFL.PanelSectionRow, null,
                window.SP_REACT.createElement("div", { className: "px-qam-msg" }, msg))),
            (on || transition) && status && (
            // Linha discreta de diagnóstico (0.8.9): fase, leituras, boxes e
            // erro — dá para fotografar o painel em vez de caçar log.
            window.SP_REACT.createElement(DFL.PanelSectionRow, null,
                window.SP_REACT.createElement("div", { className: "px-qam-msg" },
                    t("qam_status", {
                        phase: t(`ovl_phase_${status.overlay?.phase ?? "off"}`),
                        reads: status.totals?.ocr ?? 0,
                        boxes: status.overlay?.boxes ?? 0,
                    }),
                    (status.overlay?.helper_error || status.error)
                        ? ` · ${status.overlay?.helper_error || status.error}` : "")))),
        window.SP_REACT.createElement(DFL.PanelSection, { title: t("mode_sec") },
            window.SP_REACT.createElement(DFL.PanelSectionRow, null,
                window.SP_REACT.createElement(DFL.Field, { label: t("mode_sec"), childrenLayout: "below", bottomSeparator: "none" },
                    window.SP_REACT.createElement("div", { className: "px-qam-seg" },
                        window.SP_REACT.createElement(GButton, { on: cfg?.mode === "manual", disabled: off, onClick: () => patch({ mode: "manual" }) },
                            window.SP_REACT.createElement("span", { className: "px-qam-seg-main" }, t("mode_manual")),
                            window.SP_REACT.createElement("span", { className: "px-qam-seg-sub" }, t("mode_manual_sub"))),
                        window.SP_REACT.createElement(GButton, { on: cfg?.mode === "auto", disabled: off, onClick: () => patch({ mode: "auto" }) },
                            window.SP_REACT.createElement("span", { className: "px-qam-seg-main" }, t("mode_auto")),
                            window.SP_REACT.createElement("span", { className: "px-qam-seg-sub" }, t("mode_auto_sub")))))),
            cfg?.mode === "auto" && (window.SP_REACT.createElement(DFL.PanelSectionRow, null,
                window.SP_REACT.createElement(DFL.SliderField, { label: t("capture_time", { s: fmt(cfg.capture_time) }), description: `${t("capture_less")} · ${t("capture_mid")} · ${t("capture_more")} — ${t("capture_balanced", { s: fmt(cfg.capture_time) })}`, value: cfg.capture_time, min: 0.5, max: 5, step: 0.5, showValue: false, onChange: (v) => patch({ capture_time: v }) }))),
            cfg?.mode === "manual" && (
            // Manual começa pelo print da tela (guia), só depois ajustar as regiões
            // sobre ele — cair direto no editor sem print era o bug da 0.8.6.
            window.SP_REACT.createElement(DFL.PanelSectionRow, null,
                window.SP_REACT.createElement(DFL.ButtonItem, { layout: "below", label: t("adjust_areas"), description: t("adjust_areas_sub"), onClick: () => { resetGuideToPhoto(); DFL.Navigation.Navigate(ROUTE_GUIDE); } }, t("adjust_areas"))))),
        window.SP_REACT.createElement(DFL.PanelSection, { title: t("lang_sec") },
            window.SP_REACT.createElement(DFL.PanelSectionRow, null,
                window.SP_REACT.createElement(DFL.DropdownItem, { label: t("lang_game"), description: fam?.installed ? `${t("lang_ready")} ${t("lang_hint")}` : t("lang_hint"), rgOptions: langOptions, selectedOption: cfg?.ocr_language ?? "english", disabled: off, onChange: (o) => patch({ ocr_language: o.data }) })),
            fam && !fam.installed && (window.SP_REACT.createElement(DFL.PanelSectionRow, null,
                window.SP_REACT.createElement(DFL.ButtonItem, { layout: "below", disabled: dlBusy || downloading, onClick: () => void onDownloadLang() }, downloading ? t("lang_downloading") : t("lang_download", { mb: fam.size_mb })))),
            ocr?.download.error && !downloading && (window.SP_REACT.createElement(DFL.PanelSectionRow, null,
                window.SP_REACT.createElement("div", { className: "px-qam-msg" }, t("lang_download_err"))))),
        window.SP_REACT.createElement(DFL.PanelSection, { title: t("box_sec") },
            window.SP_REACT.createElement(DFL.PanelSectionRow, null,
                window.SP_REACT.createElement(DFL.SliderField, { label: t("box_opacity", { n: cfg?.box_opacity ?? 85 }), description: t("box_opacity_hint"), value: cfg?.box_opacity ?? 85, min: 0, max: 100, step: 5, showValue: false, disabled: off, onChange: (v) => patch({ box_opacity: v }) })),
            window.SP_REACT.createElement(DFL.PanelSectionRow, null,
                window.SP_REACT.createElement(DFL.SliderField, { label: t("box_size", { n: cfg?.box_text_size ?? 16 }), description: `${t("box_small")} · ${t("box_medium")} · ${t("box_large")}`, value: cfg?.box_text_size ?? 16, min: 12, max: 28, step: 1, showValue: false, disabled: off, onChange: (v) => patch({ box_text_size: v }) })),
            window.SP_REACT.createElement(DFL.PanelSectionRow, null,
                window.SP_REACT.createElement(DFL.Field, { label: t("box_color"), childrenLayout: "below", bottomSeparator: "none" },
                    window.SP_REACT.createElement("div", { className: "px-qam-seg" },
                        window.SP_REACT.createElement(GButton, { on: cfg?.box_text_color === "white", disabled: off, onClick: () => patch({ box_text_color: "white" }) },
                            window.SP_REACT.createElement("span", { className: "px-dot", style: { background: "#ffffff" } }),
                            " ",
                            t("color_white")),
                        window.SP_REACT.createElement(GButton, { on: cfg?.box_text_color === "yellow", disabled: off, onClick: () => patch({ box_text_color: "yellow" }) },
                            window.SP_REACT.createElement("span", { className: "px-dot", style: { background: "#ffd94d" } }),
                            " ",
                            t("color_yellow"))))),
            window.SP_REACT.createElement(DFL.PanelSectionRow, null,
                window.SP_REACT.createElement(DFL.SliderField, { label: t("box_margin", { n: cfg?.box_margin ?? 12 }), value: cfg?.box_margin ?? 12, min: 0, max: 24, step: 1, showValue: false, disabled: off, onChange: (v) => patch({ box_margin: v }) }))),
        window.SP_REACT.createElement(DFL.PanelSection, { title: t("cfg_sec") },
            window.SP_REACT.createElement(DFL.PanelSectionRow, null,
                window.SP_REACT.createElement(DFL.ButtonItem, { layout: "below", bottomSeparator: "none", label: t("api_open"), description: t("api_sub"), icon: window.SP_REACT.createElement(FaKey, null), onClick: () => DFL.Navigation.Navigate(ROUTE) }, t("api_open"))),
            window.SP_REACT.createElement(DFL.PanelSectionRow, null,
                window.SP_REACT.createElement("div", { className: "px-qam-msg" }, t("qam_hint_boxes"))))));
}

const say$1 = (body) => toaster.toast({ title: t("app"), body });
/**
 * Ação do atalho pela interface. O backend decide ligar/desligar e deduplica
 * contra a leitura em jogo, para a mesma apertada não alternar duas vezes.
 */
async function runAction() {
    try {
        const app = DFL.Router?.MainRunningApp;
        const r = await shortcutToggle("ui", app?.appid ? String(app.appid) : "default", app?.display_name ?? "");
        if (r.ignored || r.deduped)
            return;
        say$1(r.ok ? t(r.action === "off" ? "sc_turned_off" : "sc_turned_on") : te(r.error));
    }
    catch {
        say$1(te("unknown"));
    }
}

/**
 * Desativar ao sair do jogo (0.8.9).
 *
 * Dois sinais, o que existir neste SteamOS:
 * 1. SteamClient.GameSessions.RegisterForAppLifetimeNotifications — evento
 *    de fim de vida do app (bRunning=false). Só vale para o app que já foi
 *    visto como jogo principal (MainRunningApp): fechar ferramenta/outro
 *    app com o jogo aberto não desativa nada.
 * 2. Reserva sem polling agressivo: conferir o MainRunningApp a cada 4 s;
 *    se o jogo principal some ou troca, o anterior saiu.
 *
 * Fechar o QAM, suspender o aparelho ou trocar de aba não mudam o jogo
 * principal, então não desativam. O backend (game_exited) ainda confere se
 * o app que saiu é o do tradutor ligado antes de desligar.
 */
function startGameExitWatch(onExit) {
    let lastMain = null;
    const seenMain = new Set();
    let lastExit = "";
    let lastExitAt = 0;
    const fire = (appid) => {
        const now = Date.now();
        if (appid === lastExit && now - lastExitAt < 10000)
            return; // os 2 sinais duplicam
        lastExit = appid;
        lastExitAt = now;
        try {
            onExit(appid);
        }
        catch {
            /* backend fora do ar: o próximo ligar/desligar manual resolve */
        }
    };
    const mainApp = () => {
        try {
            const app = DFL.Router?.MainRunningApp;
            return app?.appid ? String(app.appid) : null;
        }
        catch {
            return null;
        }
    };
    const check = () => {
        const cur = mainApp();
        if (cur)
            seenMain.add(cur);
        if (lastMain && cur !== lastMain)
            fire(lastMain); // saiu ou trocou de jogo
        lastMain = cur;
    };
    check(); // leitura inicial: jogo já aberto entra como principal sem disparar
    const id = setInterval(check, 4000);
    let unregister = null;
    try {
        const sessions = window?.SteamClient?.GameSessions;
        if (sessions && typeof sessions.RegisterForAppLifetimeNotifications === "function") {
            const handle = sessions.RegisterForAppLifetimeNotifications((e) => {
                try {
                    const appid = e?.unAppID != null ? String(e.unAppID) : "";
                    if (appid && e.bRunning === false && seenMain.has(appid))
                        fire(appid);
                }
                catch {
                    /* evento inesperado: ignora, a reserva por MainRunningApp cobre */
                }
            });
            if (handle && typeof handle.unregister === "function")
                unregister = () => handle.unregister();
            else if (typeof handle === "function")
                unregister = handle;
        }
    }
    catch {
        /* sem GameSessions neste Steam: fica só a reserva por MainRunningApp */
    }
    return () => {
        clearInterval(id);
        try {
            unregister?.();
        }
        catch {
            /* já desregistrado */
        }
    };
}

const say = (body, onClick) => toaster.toast({ title: t("app"), body, onClick });
const toastError = (code) => say(te(code));
const toastReady = (n, open) => say(n > 0 ? t("scr_ready", { n }) : t("scr_empty"), n > 0 ? open : undefined);

var index = definePlugin(() => {
    routerHook.addRoute(ROUTE, () => window.SP_REACT.createElement(MainPage, null), { exact: true });
    routerHook.addRoute(ROUTE_CAPTURE, () => window.SP_REACT.createElement(CapturePage, null), { exact: true });
    routerHook.addRoute(ROUTE_REGIONS, () => window.SP_REACT.createElement(RegionsPage, null), { exact: true });
    routerHook.addRoute(ROUTE_GUIDE, () => window.SP_REACT.createElement(GuidePage, null), { exact: true });
    routerHook.addRoute(ROUTE_AUTO, () => window.SP_REACT.createElement(AutoPage, null), { exact: true });
    routerHook.addRoute(ROUTE_OVERLAY, () => window.SP_REACT.createElement(OverlayPage, null), { exact: true });
    routerHook.addRoute(ROUTE_SHORTCUT, () => window.SP_REACT.createElement(ShortcutPage, null), { exact: true });
    // Aviso por cima do jogo quando a captura termina (o backend emite "capture_done").
    const onCapture = (...args) => {
        const ok = Boolean(args[0]);
        toaster.toast({ title: t("app"), body: ok ? t("toast_ok") : t("toast_fail") });
    };
    addEventListener("capture_done", onCapture);
    // Tradução da tela congelada: avisa por cima do jogo e tenta abrir a tela com a tradução.
    const openOverlay = () => DFL.Navigation.Navigate(ROUTE_OVERLAY);
    const onScreen = (...args) => {
        if (Boolean(args[0])) {
            toastReady(Number(args[1] ?? 0), openOverlay);
            if (Number(args[1] ?? 0) > 0)
                openOverlay();
        }
        else {
            toastError(String(args[2] || "unknown"));
        }
    };
    addEventListener("screen_done", onScreen);
    // Atalho de 2 botões (0.9.0): a interface escuta o Steam e o backend lê
    // evdev/hidraw em jogo; os dois chamam shortcut_toggle e o backend
    // deduplica a mesma apertada.
    getShortcut().then(applyShortcutState).catch(() => undefined);
    startInput(() => void runAction());
    // Fase A do overlay: desenha por cima do jogo sobre as áreas marcadas.
    routerHook.addGlobalComponent("DeckDubOverlay", () => window.SP_REACT.createElement(OverlayLayer, null));
    // Sair do jogo desativa o tradutor (0.8.9): o watcher vive no plugin
    // inteiro (não no painel, que desmonta ao fechar o QAM) e o backend só
    // desliga se o app que saiu é o do tradutor ligado.
    const stopGameWatch = startGameExitWatch((appid) => {
        gameExited(appid).catch(() => undefined);
    });
    return {
        name: "Deck-Dub",
        titleView: window.SP_REACT.createElement("div", { className: DFL.staticClasses.Title }, t("app")),
        content: window.SP_REACT.createElement(QamPanel, null),
        icon: window.SP_REACT.createElement(FaLanguage, null),
        onDismount() {
            removeEventListener("capture_done", onCapture);
            removeEventListener("screen_done", onScreen);
            routerHook.removeGlobalComponent("DeckDubOverlay");
            stopGameWatch();
            stopInput();
            routerHook.removeRoute(ROUTE_OVERLAY);
            routerHook.removeRoute(ROUTE_SHORTCUT);
            routerHook.removeRoute(ROUTE);
            routerHook.removeRoute(ROUTE_CAPTURE);
            routerHook.removeRoute(ROUTE_REGIONS);
            routerHook.removeRoute(ROUTE_GUIDE);
            routerHook.removeRoute(ROUTE_AUTO);
        },
    };
});

export { index as default };
//# sourceMappingURL=index.js.map
