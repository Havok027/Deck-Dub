type Dict = Record<string, string>;

const PT: Dict = {
  app: "Deck-Dub", open: "Abrir página", close: "Fechar", back: "Voltar", sign: "by Havok027",
  lang_label: "Idioma de destino", lang_value: "Português (Brasil)",
  service: "Serviço de tradução", svc_gemini: "Gemini", svc_google: "Google (grátis)",
  api_key: "Chave de API do Gemini", api_key_ph: "Cole a chave aqui",
  key_saved: "Chave salva ({hint}). Digite outra para trocar.", key_none: "Nenhuma chave salva. Crie uma no Google AI Studio.",
  remove_key: "Remover chave", key_removed: "Chave removida",
  model: "Modelo do Gemini", fallback: "Usar Google grátis se o Gemini falhar",
  save: "Salvar", saved: "Configurações salvas", test: "Testar", testing: "Testando...",
  test_ok: "Funcionou em {ms} ms ({service})", test_fail: "Falhou: {error}",
  err_no_key: "informe a chave do Gemini", err_invalid_key: "chave inválida", err_quota: "limite de uso atingido",
  err_network: "sem conexão com a internet", err_model: "modelo não encontrado", err_bad_request: "pedido recusado pelo serviço",
  err_server: "serviço indisponível", err_empty: "resposta vazia", err_empty_text: "texto vazio",
  err_key_format: "formato de chave inválido", err_unknown: "erro desconhecido",
};
const EN: Dict = {
  app: "Deck-Dub", open: "Open page", close: "Close", back: "Back", sign: "by Havok027",
  lang_label: "Target language", lang_value: "Portuguese (Brazil)",
  service: "Translation service", svc_gemini: "Gemini", svc_google: "Google (free)",
  api_key: "Gemini API key", api_key_ph: "Paste the key here",
  key_saved: "Key saved ({hint}). Type another to replace it.", key_none: "No key saved. Create one in Google AI Studio.",
  remove_key: "Remove key", key_removed: "Key removed",
  model: "Gemini model", fallback: "Use free Google if Gemini fails",
  save: "Save", saved: "Settings saved", test: "Test", testing: "Testing...",
  test_ok: "Worked in {ms} ms ({service})", test_fail: "Failed: {error}",
  err_no_key: "enter the Gemini key", err_invalid_key: "invalid key", err_quota: "usage limit reached",
  err_network: "no internet connection", err_model: "model not found", err_bad_request: "request rejected by the service",
  err_server: "service unavailable", err_empty: "empty response", err_empty_text: "empty text",
  err_key_format: "invalid key format", err_unknown: "unknown error",
};
const ES: Dict = {
  app: "Deck-Dub", open: "Abrir página", close: "Cerrar", back: "Volver", sign: "by Havok027",
  lang_label: "Idioma de destino", lang_value: "Portugués (Brasil)",
  service: "Servicio de traducción", svc_gemini: "Gemini", svc_google: "Google (gratis)",
  api_key: "Clave de API de Gemini", api_key_ph: "Pega la clave aquí",
  key_saved: "Clave guardada ({hint}). Escribe otra para cambiarla.", key_none: "Ninguna clave guardada. Crea una en Google AI Studio.",
  remove_key: "Quitar clave", key_removed: "Clave quitada",
  model: "Modelo de Gemini", fallback: "Usar Google gratis si Gemini falla",
  save: "Guardar", saved: "Ajustes guardados", test: "Probar", testing: "Probando...",
  test_ok: "Funcionó en {ms} ms ({service})", test_fail: "Falló: {error}",
  err_no_key: "indica la clave de Gemini", err_invalid_key: "clave inválida", err_quota: "límite de uso alcanzado",
  err_network: "sin conexión a internet", err_model: "modelo no encontrado", err_bad_request: "solicitud rechazada por el servicio",
  err_server: "servicio no disponible", err_empty: "respuesta vacía", err_empty_text: "texto vacío",
  err_key_format: "formato de clave inválido", err_unknown: "error desconocido",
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
