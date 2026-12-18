type Dict = Record<string, string>;

const PT: Dict = {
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
  cap_open: "Teste de captura", cap_title: "Teste de captura", cap_5: "Capturar em 5 s", cap_10: "Capturar em 10 s", cap_refresh: "Atualizar",
  cap_started: "Volte ao jogo. A foto sai em {s} s e um aviso aparece.", cap_busy: "Já existe uma captura em andamento.",
  cap_diag: "Diagnóstico", cap_last: "Última captura", cap_none: "Nenhuma captura ainda.",
  cap_ok: "Capturou {w}x{h} em {ms} ms ({method})", cap_fail: "Falhou: {error}", toast_ok: "Foto do jogo capturada", toast_fail: "Falha ao capturar a tela",
  err_no_gst: "GStreamer não encontrado", err_no_node: "fluxo do Gamescope não encontrado (só existe no modo Jogo)", err_gst_failed: "não foi possível capturar o quadro",
};
const EN: Dict = {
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
  cap_open: "Capture test", cap_title: "Capture test", cap_5: "Capture in 5 s", cap_10: "Capture in 10 s", cap_refresh: "Refresh",
  cap_started: "Go back to the game. The picture is taken in {s} s and a notice appears.", cap_busy: "A capture is already running.",
  cap_diag: "Diagnostics", cap_last: "Last capture", cap_none: "No capture yet.",
  cap_ok: "Captured {w}x{h} in {ms} ms ({method})", cap_fail: "Failed: {error}", toast_ok: "Game picture captured", toast_fail: "Screen capture failed",
  err_no_gst: "GStreamer not found", err_no_node: "Gamescope stream not found (only exists in Game Mode)", err_gst_failed: "could not capture the frame",
};
const ES: Dict = {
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
  cap_open: "Prueba de captura", cap_title: "Prueba de captura", cap_5: "Capturar en 5 s", cap_10: "Capturar en 10 s", cap_refresh: "Actualizar",
  cap_started: "Vuelve al juego. La foto se toma en {s} s y aparece un aviso.", cap_busy: "Ya hay una captura en curso.",
  cap_diag: "Diagnóstico", cap_last: "Última captura", cap_none: "Aún no hay capturas.",
  cap_ok: "Capturó {w}x{h} en {ms} ms ({method})", cap_fail: "Falló: {error}", toast_ok: "Foto del juego capturada", toast_fail: "Error al capturar la pantalla",
  err_no_gst: "GStreamer no encontrado", err_no_node: "flujo de Gamescope no encontrado (solo existe en modo Juego)", err_gst_failed: "no se pudo capturar el fotograma",
};

const TABLES: Record<string, Dict> = { pt: PT, en: EN, es: ES };

/** Idioma do cliente Steam; PT como padrão. Trocar por uma configuração salva, se houver. */
export const lang = (): string => {
  const l = (navigator.language || "pt").slice(0, 2).toLowerCase();
  return TABLES[l] ? l : "pt";
};

export const t = (key: string, vars: Record<string, string | number> = {}): string => {
  let s = TABLES[lang()][key] ?? PT[key] ?? key;
  for (const [k, v] of Object.entries(vars)) s = s.split(`{${k}}`).join(String(v));
  return s;
};

/** Texto de um código de erro do backend. */
export const te = (code?: string): string => {
  const key = `err_${code ?? "unknown"}`;
  const s = t(key);
  return s === key ? t("err_unknown") : s;
};
