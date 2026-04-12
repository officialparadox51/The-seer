"use client";

import type { ChatAnalytics, HitRateBucket } from "@/types";
import { cn, bucketColor } from "@/lib/utils";

interface Props {
  analytics: ChatAnalytics;
  showLabels?: boolean;
}

export default function HitRateBar({ analytics, showLabels = false }: Props) {
  const { buckets, total_calls } = analytics;

  if (total_calls === 0) {
    return <div className="text-xs text-text-muted">No calls in this period</div>;
  }

  return (
    <div>
      {/* Stacked bar */}
      <div className="flex h-5 rounded-md overflow-hidden gap-px mb-2">
        {buckets
          .filter((b) => b.count > 0)
          .map((bucket) => (
            <div
              key={bucket.label}
              style={{ width: `${bucket.percentage}%` }}
              className={cn(
                "relative group flex items-center justify-center",
                bucketBg(bucket.label)
              )}
              title={`${bucket.label}: ${bucket.count} calls (${bucket.percentage}%)`}
            >
              {bucket.percentage > 8 && (
                <span className="text-[9px] font-bold text-white/90 select-none">
                  {bucket.label}
                </span>
              )}
            </div>
          ))}
      </div>

      {/* Legend */}
      <div className="flex flex-wrap gap-2">
        {buckets.map((b) => (
          <span
            key={b.label}
            className={cn("badge text-[10px]", bucketColor(b.label))}
          >
            {b.label}: {b.count} ({b.percentage}%)
            {b.label === "<2x" && b.avg_max_multiplier != null
              ? ` avg ${b.avg_max_multiplier.toFixed(2)}x`
              : ""}
          </span>
        ))}
        <span className="text-text-muted text-[10px] self-center ml-auto">
          {total_calls} calls total
        </span>
      </div>
    </div>
  );
}

function bucketBg(label: string): string {
  const map: Record<string, string> = {
    "<2x": "bg-loss/60",
    "2x": "bg-warn/60",
    "5x": "bg-gain/60",
    "10x": "bg-gain",
    "25x": "bg-orange-400",
    "50x": "bg-yellow-400",
    "100x": "bg-purple-400",
  };
  return map[label] ?? "bg-text-muted";
}
