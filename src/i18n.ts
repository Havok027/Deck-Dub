type Dict = Record<string, string>;

const PT: Dict = { app: "Deck-Dub", open: "Abrir página", close: "Fechar", back: "Voltar", sign: "by Havok027" };
const EN: Dict = { app: "Deck-Dub", open: "Open page", close: "Close", back: "Back", sign: "by Havok027" };
const ES: Dict = { app: "Deck-Dub", open: "Abrir página", close: "Cerrar", back: "Volver", sign: "by Havok027" };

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
