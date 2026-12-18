import { callable } from "@decky/api";
import type { CaptureInfo, CheckItem, OcrResult, OcrStatus, Settings, TestResult } from "./types";

export const ping = callable<[], { ok: boolean; version: string }>("ping");
export const getSettings = callable<[], Settings>("get_settings");
export const getModels = callable<[], string[]>("get_models");
export const saveSettings = callable<[patch: Record<string, unknown>], Settings>("set_settings");
export const translateText = callable<[text: string], TestResult>("translate");
export const testTranslation = callable<[], TestResult>("test_translation");
export const diagnoseCapture = callable<[], CheckItem[]>("diagnose_capture");
export const captureNow = callable<[delay: number], { started: boolean; error?: string; delay?: number }>("capture_now");
export const getLastCapture = callable<[], CaptureInfo>("get_last_capture");
export const ocrStatus = callable<[], OcrStatus>("ocr_status");
export const ocrInstall = callable<[], { started: boolean }>("ocr_install");
export const ocrRead = callable<[], OcrResult>("ocr_read");
export const ocrRemove = callable<[], { removed: boolean }>("ocr_remove");
