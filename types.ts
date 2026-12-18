export const ROUTE = "/deck-dub/main";
export const ROUTE_CAPTURE = "/deck-dub/capture";

export interface Settings {
  target_lang: string;
  source_lang: string;
  gemini_model: string;
  fallback_google: boolean;
  has_key: boolean;
  key_last4: string;
  has_or_key: boolean;
  or_key_last4: string;
}

export interface Attempt {
  service: string;
  model: string;
  error: string;
  ms: number;
}

export interface TestResult {
  ok: boolean;
  text?: string;
  service?: string;
  model?: string;
  ms: number;
  error?: string;
  detail?: string;
  attempts?: Attempt[];
}

export interface CheckItem {
  id: string;
  ok: boolean;
  detail: string;
}

export interface CaptureInfo {
  has: boolean;
  ok?: boolean;
  preview?: string | null;
  w?: number;
  h?: number;
  ms?: number;
  method?: string;
  error?: string;
  detail?: string;
}
