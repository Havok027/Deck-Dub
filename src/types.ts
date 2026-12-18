export const ROUTE = "/deck-dub/main";

export type Service = "gemini" | "google_free";

export interface Settings {
  target_lang: string;
  source_lang: string;
  service: Service;
  gemini_model: string;
  fallback_google: boolean;
  has_key: boolean;
  key_last4: string;
}

export interface TestResult {
  ok: boolean;
  text?: string;
  service?: string;
  ms: number;
  error?: string;
  detail?: string;
}
