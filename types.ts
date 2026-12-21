export const ROUTE = "/deck-dub/main";
export const ROUTE_CAPTURE = "/deck-dub/capture";
export const ROUTE_REGIONS = "/deck-dub/regions";
export const ROUTE_GUIDE = "/deck-dub/guide";
export const ROUTE_AUTO = "/deck-dub/auto";

export interface Settings {
  target_lang: string;
  source_lang: string;
  gemini_model: string;
  fallback_google: boolean;
  has_key: boolean;
  key_last4: string;
  has_or_key: boolean;
  or_key_last4: string;
  // 0.8.6 — painel único do QAM
  mode: "manual" | "auto";
  capture_time: number;
  box_opacity: number;
  box_text_size: number;
  box_text_color: "white" | "yellow";
  box_margin: number;
  // 0.8.7 — idioma do jogo (família do RapidOCR) escolhido no painel
  ocr_language: string;
}

export interface BoxStyle {
  opacity: number;
  text_size: number;
  text_color: "white" | "yellow";
  margin: number;
}

export const DEFAULT_BOX_STYLE: BoxStyle = { opacity: 85, text_size: 16, text_color: "yellow", margin: 12 };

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

export interface OcrFamily {
  id: string;
  label: string;
  installed: boolean;
  size_mb: number;
}

export interface OcrStatus {
  state: "none" | "installing" | "ready" | "error";
  step: string;
  error: string;
  log: string[];
  python: string;
  families: OcrFamily[];
  download: { family: string; running: boolean; error: string };
}

export interface OcrLine {
  text: string;
  score: number;
  box: number[][];
  rect: number[];
  style?: Record<string, unknown>;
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

export interface Region {
  id: string;
  name: string;
  x: number;
  y: number;
  w: number;
  h: number;
  lang: string;
  mode: "auto"; // 0.8.3: sem modo manual
  interval: number;
  enabled: boolean;
}

export interface RegionProfile {
  key: string;
  name: string;
  regions: Region[];
  warnings: string[];
  cost: { total: number; budget: number; per: Record<string, number> };
  limits: Record<string, number>;
}

export interface LangScore {
  family: string;
  score: number;
  lines: number;
}

export interface LangDetect {
  ok: boolean;
  best?: string;
  scores?: LangScore[];
  error?: string;
  detail?: string;
}

export interface RectsResult {
  ok: boolean;
  rects?: number[][];
  error?: string;
  detail?: string;
}

export interface BoxLayout {
  glyph_h?: number;
  line_h?: number;
  line_gap?: number;
  char_w?: number;
  lines?: number;
}

export interface AutoBox {
  id: string;
  rect: number[];
  original: string;
  text: string;
  cached: boolean;
  layout?: BoxLayout;
}

export interface AutoRegionStatus {
  id: string;
  state: string;
  idle: number;
  next_in: number;
  last_text: string;
  last_translation: string;
  items?: AutoBox[];
  last_error: string;
  pending: boolean;
  ocr: number;
  translated: number;
  cached: number;
  no_text: number;
  last_ms: number;
}

export interface AutoStatus {
  running: boolean;
  transition?: "" | "starting" | "stopping";
  paused: string;
  mode?: "manual" | "auto";
  capture_time?: number;
  ocr_language?: string;
  suspended?: boolean;
  key: string;
  error: string;
  totals: Record<string, number>;
  regions: AutoRegionStatus[];
  cache: number;
  uptime: number;
  battery: { pct: number; charging: boolean } | null;
  overlay?: { phase: string; boxes: number; helper_error: string; qam_open: boolean };
}

export interface OnceResult {
  ok: boolean;
  found?: boolean;
  text?: string;
  translation?: string;
  items?: AutoBox[];
  cached?: boolean;
  ms?: number;
  error?: string;
  detail?: string;
}

export const ROUTE_OVERLAY = "/deck-dub/screen";
export const ROUTE_SHORTCUT = "/deck-dub/shortcut";

export interface ScreenItem {
  id: string;
  rect: number[];
  original: string;
  text: string;
  cached: boolean;
  layout?: BoxLayout;
}

export interface ScreenResult {
  ok: boolean;
  error?: string;
  detail?: string;
  w?: number;
  h?: number;
  frame?: string | null;
  frame_error?: string;
  items?: ScreenItem[];
  skipped?: number;
  ms?: number;
}

export interface OverlayView {
  phase: "off" | "ui" | "A" | "B";
  auto: boolean;
  enabled: boolean;
  helper: boolean;
  helper_error: string;
  helper_stage?: string;
  configuring?: boolean;
  qam_open?: boolean;
  style?: BoxStyle;
  composition?: boolean | null;
  visible_without_qam?: boolean;
  boxes?: number;
  items: { id: string; rect: number[]; text: string; layout?: BoxLayout }[];
}

export interface ShortcutState {
  enabled: boolean;
  buttons: number[];
  supported: boolean;
  running: boolean;
  covered: boolean;
  devices: number;
  denied: number;
}

export interface MangoStatus {
  found: boolean;
  file?: string;
  age?: number;
  stats?: Record<string, number>;
  command: string;
  dir: string;
}
