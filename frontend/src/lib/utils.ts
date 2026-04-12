import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatUsd(val: number | null | undefined, digits = 2): string {
  if (val == null) return "—";
  if (val >= 1_000_000_000) return `$${(val / 1_000_000_000).toFixed(2)}B`;
  if (val >= 1_000_000) return `$${(val / 1_000_000).toFixed(2)}M`;
  if (val >= 1_000) return `$${(val / 1_000).toFixed(2)}K`;
  return `$${val.toFixed(digits)}`;
}

export function formatMultiplier(mult: number | null | undefined): string {
  if (mult == null) return "—";
  if (mult >= 1000) return `${(mult / 1000).toFixed(1)}Kx`;
  return `${mult.toFixed(2)}x`;
}

export function multiplierColor(mult: number | null | undefined): string {
  if (mult == null) return "text-text-secondary";
  if (mult >= 100) return "text-purple-400";
  if (mult >= 50) return "text-yellow-400";
  if (mult >= 25) return "text-orange-400";
  if (mult >= 10) return "text-gain";
  if (mult >= 5) return "text-green-400";
  if (mult >= 2) return "text-gain-dim";
  if (mult >= 1) return "text-text-secondary";
  return "text-loss";
}

export function bucketColor(label: string): string {
  const map: Record<string, string> = {
    "<2x": "bg-loss-muted text-loss border-loss/20",
    "2x": "bg-warn-muted text-warn border-warn/20",
    "5x": "bg-gain-muted text-gain border-gain/20",
    "10x": "bg-gain-muted text-gain border-gain/20",
    "25x": "bg-orange-950/40 text-orange-400 border-orange-400/20",
    "50x": "bg-yellow-950/40 text-yellow-400 border-yellow-400/20",
    "100x": "bg-purple-950/40 text-purple-400 border-purple-400/20",
  };
  return map[label] ?? "bg-bg-hover text-text-secondary border-bg-border";
}

export function shortenAddress(addr: string, chars = 6): string {
  if (!addr || addr.length < chars * 2 + 2) return addr;
  return `${addr.slice(0, chars)}...${addr.slice(-chars)}`;
}
