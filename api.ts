import { callable } from "@decky/api";
import type { CaptureInfo, CheckItem, Settings, TestResult } from "./types";

export const ping = callable<[], { ok: boolean; version: string }>("ping");
export const getSettings = callable<[], Settings>("get_settings");
export const getModels = callable<[], string[]>("get_models");
export const saveSettings = callable<[patch: Record<string, unknown>], Settings>("set_settings");
export const translateText = callable<[text: string], TestResult>("translate");
export const testTranslation = callable<[], TestResult>("test_translation");
export const diagnoseCapture = callable<[], CheckItem[]>("diagnose_capture");
export const captureNow = callable<[delay: number], { started: boolean; error?: string; delay?: number }>("capture_now");
export const getLastCapture = callable<[], CaptureInfo>("get_last_capture");
