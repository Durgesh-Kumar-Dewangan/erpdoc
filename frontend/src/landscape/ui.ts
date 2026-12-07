import type { Band } from "./types";

export const card = "rounded-2xl border border-neutral-800 bg-neutral-900 p-4";
export const btn = "rounded-lg border border-neutral-700 px-3 py-1.5 text-sm hover:border-lime-300 disabled:opacity-40";
export const pri = "rounded-lg bg-lime-300 px-3 py-1.5 text-sm font-bold text-black disabled:opacity-40";

const badge = "inline-flex rounded-full border px-2 py-0.5 text-xs font-bold";
export const BAND_BADGE: Record<Band, string> = {
  critical: `${badge} border-red-400 text-red-400`,
  high: `${badge} border-orange-400 text-orange-400`,
  medium: `${badge} border-amber-300 text-amber-300`,
  low: `${badge} border-green-400 text-green-400`,
  none: `${badge} border-neutral-600 text-neutral-400`,
};
