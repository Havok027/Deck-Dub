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

export interface OcrStatus {
  state: "none" | "installing" | "ready" | "error";
  step: string;
  error: string;
  log: string[];
  python: string;
}

export interface OcrLine {
  text: string;
  score: number;
  box: number[][];
}

export interface OcrResult {
  ok: boolean;
  lines?: OcrLine[];
  ms?: number;
  load_ms?: number;
  error?: string;
  detail?: string;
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
