import { callable } from "@decky/api";

export const ping = callable<[], { ok: boolean; version: string }>("ping");
export const getSetting = callable<[key: string, def?: unknown], unknown>("get_setting");
export const setSetting = callable<[key: string, value: unknown], boolean>("set_setting");
