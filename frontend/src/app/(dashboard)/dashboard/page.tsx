"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { analyticsApi, telegramApi } from "@/lib/api";
import type { Timeframe, ChatAnalytics } from "@/types";
import { cn, bucketColor } from "@/lib/utils";
import { TrendingUp, Radio, BarChart2, ChevronRight } from "lucide-react";
import HitRateBar from "@/components/HitRateBar";
import { useAuthStore } from "@/lib/auth";

const TIMEFRAMES: { label: string; value: Timeframe }[] = [
  { label: "24h", value: "1d" },
  { label: "3d", value: "3d" },
  { label: "7d", value: "7d" },
  { label: "30d", value: "30d" },
];

export default function DashboardPage() {
  const { user } = useAuthStore();
  const router = useRouter();
  const [timeframe, setTimeframe] = useState<Timeframe>("7d");

  const { data: session } = useQuery({
    queryKey: ["telegram-session"],
    queryFn: () => telegramApi.getSession().then((r) => r.data),
  });

  const { data: overview = [], isLoading } = useQuery<ChatAnalytics[]>({
    queryKey: ["overview-analytics", timeframe],
    queryFn: () => analyticsApi.overview(timeframe).then((r) => r.data),
    enabled: !!session?.is_active,
  });

  const totalCalls = overview.reduce((s, a) => s + a.total_calls, 0);

  // Aggregate hit rates across all chats
  const aggregated = aggregateBuckets(overview);

  return (
    <div>
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-xl font-bold text-text-primary">
            Dashboard
          </h1>
          <p className="text-text-muted text-xs mt-0.5">
            Welcome back, <span className="text-text-primary">{user?.username}</span>
          </p>
        </div>

        {/* Timeframe */}
        <div className="flex items-center gap-1 bg-bg-card border border-bg-border rounded-lg p-1">
          {TIMEFRAMES.map((tf) => (
            <button
              key={tf.value}
              onClick={() => setTimeframe(tf.value)}
              className={cn(
                "px-3 py-1.5 rounded-md text-xs font-semibold transition-colors",
                timeframe === tf.value
                  ? "bg-accent text-white"
                  : "text-text-muted hover:text-text-primary"
              )}
            >
              {tf.label}
            </button>
          ))}
        </div>
      </div>

      {/* No Telegram → CTA */}
      {!session?.is_active && (
        <div className="card mb-6 flex items-center gap-4">
          <div className="w-10 h-10 rounded-full bg-accent/20 flex items-center justify-center flex-shrink-0">
            <Radio size={18} className="text-accent" />
          </div>
          <div className="flex-1">
            <div className="font-semibold text-text-primary">Connect your Telegram</div>
            <div className="text-text-muted text-xs">
              Link your account to start tracking crypto calls from your groups.
            </div>
          </div>
          <button
            onClick={() => router.push("/connect-telegram")}
            className="btn-primary flex-shrink-0"
          >
            Connect
          </button>
        </div>
      )}

      {/* Summary stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 mb-6">
        <StatCard
          label="Chats Monitored"
          value={overview.length.toString()}
          icon={<Radio size={14} />}
        />
        <StatCard
          label="Total Calls"
          value={totalCalls.toLocaleString()}
          icon={<BarChart2 size={14} />}
        />
        <StatCard
          label="Hit ≥2x"
          value={
            aggregated
              ? `${aggregated["2x"]?.pct ?? 0}%`
              : "—"
          }
          icon={<TrendingUp size={14} />}
          positive
        />
        <StatCard
          label="Hit ≥10x"
          value={
            aggregated
              ? `${aggregated["10x"]?.pct ?? 0}%`
              : "—"
          }
          icon={<TrendingUp size={14} />}
          positive
        />
      </div>

      {/* Aggregate hit rate */}
      {overview.length > 0 && (
        <div className="card mb-6">
          <div className="flex items-center gap-2 mb-3">
            <TrendingUp size={14} className="text-accent" />
            <span className="text-sm font-semibold text-text-primary">
              Overall Hit Rate
            </span>
            <span className="text-text-muted text-xs">({totalCalls} calls)</span>
          </div>
          <AggregateBar overview={overview} />
        </div>
      )}

      {/* Per-chat breakdown */}
      {overview.length > 0 && (
        <div>
          <h2 className="text-xs font-semibold text-text-muted uppercase tracking-wider mb-3">
            By Chat
          </h2>
          <div className="space-y-3">
            {overview.map((analytics) => (
              <div
                key={analytics.chat_id}
                className="card cursor-pointer hover:border-accent/30 transition-colors group"
                onClick={() => router.push(`/chats/${analytics.chat_id}`)}
              >
                <div className="flex items-center justify-between mb-2">
                  <span className="font-semibold text-sm text-text-primary">
                    {analytics.chat_title}
                  </span>
                  <span className="flex items-center gap-1 text-text-muted group-hover:text-text-secondary text-xs">
                    {analytics.total_calls} calls
                    <ChevronRight size={12} />
                  </span>
                </div>
                <HitRateBar analytics={analytics} />
              </div>
            ))}
          </div>
        </div>
      )}

      {session?.is_active && overview.length === 0 && !isLoading && (
        <div className="card text-center py-10 text-text-muted">
          <BarChart2 size={32} className="mx-auto mb-3" />
          <p>No calls tracked yet.</p>
          <p className="text-xs mt-1">
            Go to{" "}
            <button
              onClick={() => router.push("/chats")}
              className="text-accent underline"
            >
              Chats
            </button>{" "}
            and enable monitoring on groups.
          </p>
        </div>
      )}
    </div>
  );
}

function StatCard({
  label,
  value,
  icon,
  positive = false,
}: {
  label: string;
  value: string;
  icon: React.ReactNode;
  positive?: boolean;
}) {
  return (
    <div className="card">
      <div className="flex items-center gap-1.5 text-text-muted text-xs mb-2">
        <span className={positive ? "text-gain" : "text-accent"}>{icon}</span>
        {label}
      </div>
      <div className={cn("text-2xl font-bold", positive ? "text-gain" : "text-text-primary")}>
        {value}
      </div>
    </div>
  );
}

function AggregateBar({ overview }: { overview: ChatAnalytics[] }) {
  const counts: Record<string, number> = {};
  let total = 0;

  for (const a of overview) {
    for (const b of a.buckets) {
      counts[b.label] = (counts[b.label] ?? 0) + b.count;
      total += b.count;
    }
  }

  if (total === 0) return null;

  const ORDER = ["<2x", "2x", "5x", "10x", "25x", "50x", "100x"];

  return (
    <div>
      <div className="flex h-6 rounded-md overflow-hidden gap-px mb-2">
        {ORDER.filter((l) => counts[l]).map((label) => {
          const pct = (counts[label] / total) * 100;
          return (
            <div
              key={label}
              style={{ width: `${pct}%` }}
              className={cn("flex items-center justify-center", bgFor(label))}
              title={`${label}: ${counts[label]} (${pct.toFixed(1)}%)`}
            >
              {pct > 7 && (
                <span className="text-[9px] font-bold text-white/90">{label}</span>
              )}
            </div>
          );
        })}
      </div>
      <div className="flex flex-wrap gap-2">
        {ORDER.filter((l) => counts[l]).map((label) => {
          const pct = ((counts[label] / total) * 100).toFixed(1);
          return (
            <span key={label} className={cn("badge text-[10px]", bucketColor(label))}>
              {label}: {counts[label]} ({pct}%)
            </span>
          );
        })}
      </div>
    </div>
  );
}

function bgFor(label: string) {
  const m: Record<string, string> = {
    "<2x": "bg-loss/60",
    "2x": "bg-warn/60",
    "5x": "bg-gain/60",
    "10x": "bg-gain",
    "25x": "bg-orange-400",
    "50x": "bg-yellow-400",
    "100x": "bg-purple-400",
  };
  return m[label] ?? "bg-text-muted";
}

function aggregateBuckets(overview: ChatAnalytics[]) {
  const totals: Record<string, { count: number; pct: number }> = {};
  let grand = 0;

  for (const a of overview) {
    for (const b of a.buckets) {
      totals[b.label] = { count: (totals[b.label]?.count ?? 0) + b.count, pct: 0 };
      grand += b.count;
    }
  }
  if (!grand) return null;

  for (const k of Object.keys(totals)) {
    totals[k].pct = Math.round((totals[k].count / grand) * 100);
  }
  return totals;
}
