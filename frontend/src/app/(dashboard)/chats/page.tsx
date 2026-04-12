"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { telegramApi, analyticsApi } from "@/lib/api";
import type { TelegramChat, ChatAnalytics, Timeframe } from "@/types";
import { Users, RefreshCw, Eye, EyeOff, ChevronRight } from "lucide-react";
import { cn, formatMultiplier } from "@/lib/utils";
import HitRateBar from "@/components/HitRateBar";

const TIMEFRAMES: { label: string; value: Timeframe }[] = [
  { label: "24h", value: "1d" },
  { label: "3d", value: "3d" },
  { label: "7d", value: "7d" },
  { label: "30d", value: "30d" },
];

export default function ChatsPage() {
  const router = useRouter();
  const qc = useQueryClient();
  const [timeframe, setTimeframe] = useState<Timeframe>("7d");

  const { data: chats = [], isLoading: chatsLoading } = useQuery({
    queryKey: ["telegram-chats"],
    queryFn: () => telegramApi.getChats().then((r) => r.data),
  });

  const { data: overview = [], isLoading: analyticsLoading } = useQuery({
    queryKey: ["overview-analytics", timeframe],
    queryFn: () => analyticsApi.overview(timeframe).then((r) => r.data),
    enabled: chats.length > 0,
  });

  const analyticsMap = new Map<string, ChatAnalytics>(
    overview.map((a) => [a.chat_id, a])
  );

  const toggleMonitoring = useMutation({
    mutationFn: ({ id, val }: { id: string; val: boolean }) =>
      telegramApi.toggleMonitoring(id, val),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["telegram-chats"] }),
  });

  if (chatsLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <RefreshCw size={20} className="text-accent animate-spin" />
      </div>
    );
  }

  if (chats.length === 0) {
    return (
      <div className="max-w-xl">
        <h1 className="text-xl font-bold text-text-primary mb-4">Chats</h1>
        <div className="card text-center py-10">
          <Users size={36} className="text-text-muted mx-auto mb-3" />
          <p className="text-text-secondary mb-4">No chats found. Connect Telegram first.</p>
          <button
            onClick={() => router.push("/connect-telegram")}
            className="btn-primary"
          >
            Connect Telegram
          </button>
        </div>
      </div>
    );
  }

  const monitored = chats.filter((c) => c.is_monitoring);
  const unmonitored = chats.filter((c) => !c.is_monitoring);

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-xl font-bold text-text-primary">Chats</h1>
          <p className="text-text-muted text-xs mt-0.5">
            {chats.length} chats · {monitored.length} monitored
          </p>
        </div>

        {/* Timeframe selector */}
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

      {/* Monitored chats with analytics */}
      {monitored.length > 0 && (
        <section className="mb-8">
          <h2 className="text-xs font-semibold text-text-muted uppercase tracking-wider mb-3">
            Monitored
          </h2>
          <div className="space-y-3">
            {monitored.map((chat) => (
              <ChatCard
                key={chat.id}
                chat={chat}
                analytics={analyticsMap.get(chat.id)}
                analyticsLoading={analyticsLoading}
                onToggle={(val) => toggleMonitoring.mutate({ id: chat.id, val })}
                onClick={() => router.push(`/chats/${chat.id}`)}
              />
            ))}
          </div>
        </section>
      )}

      {/* Unmonitored */}
      {unmonitored.length > 0 && (
        <section>
          <h2 className="text-xs font-semibold text-text-muted uppercase tracking-wider mb-3">
            Not monitoring ({unmonitored.length})
          </h2>
          <div className="space-y-2">
            {unmonitored.map((chat) => (
              <ChatCard
                key={chat.id}
                chat={chat}
                analytics={undefined}
                analyticsLoading={false}
                onToggle={(val) => toggleMonitoring.mutate({ id: chat.id, val })}
                onClick={() => router.push(`/chats/${chat.id}`)}
                compact
              />
            ))}
          </div>
        </section>
      )}
    </div>
  );
}

function ChatCard({
  chat,
  analytics,
  analyticsLoading,
  onToggle,
  onClick,
  compact = false,
}: {
  chat: TelegramChat;
  analytics: ChatAnalytics | undefined;
  analyticsLoading: boolean;
  onToggle: (val: boolean) => void;
  onClick: () => void;
  compact?: boolean;
}) {
  return (
    <div
      className={cn(
        "card cursor-pointer hover:border-accent/30 transition-colors group",
        compact && "py-3"
      )}
      onClick={onClick}
    >
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-3 min-w-0">
          {/* Avatar */}
          <div className="w-9 h-9 rounded-full bg-accent/20 flex items-center justify-center text-accent font-bold text-sm flex-shrink-0">
            {chat.title.charAt(0).toUpperCase()}
          </div>
          <div className="min-w-0">
            <div className="font-semibold text-text-primary text-sm truncate">{chat.title}</div>
            <div className="text-xs text-text-muted">
              {chat.chat_type}
              {chat.member_count ? ` · ${chat.member_count.toLocaleString()} members` : ""}
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2 flex-shrink-0">
          {/* Monitor toggle */}
          <button
            onClick={(e) => {
              e.stopPropagation();
              onToggle(!chat.is_monitoring);
            }}
            className={cn(
              "flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium transition-colors",
              chat.is_monitoring
                ? "bg-gain-muted text-gain hover:bg-loss-muted hover:text-loss"
                : "bg-bg-hover text-text-muted hover:bg-gain-muted hover:text-gain"
            )}
          >
            {chat.is_monitoring ? <Eye size={12} /> : <EyeOff size={12} />}
            {chat.is_monitoring ? "On" : "Monitor"}
          </button>

          <ChevronRight
            size={14}
            className="text-text-muted group-hover:text-text-secondary transition-colors"
          />
        </div>
      </div>

      {/* Analytics row */}
      {chat.is_monitoring && !compact && (
        <div className="mt-3 pt-3 border-t border-bg-border">
          {analyticsLoading ? (
            <div className="h-6 bg-bg-hover rounded animate-pulse" />
          ) : analytics ? (
            <HitRateBar analytics={analytics} />
          ) : (
            <div className="text-xs text-text-muted">No data yet — scraping in progress</div>
          )}
        </div>
      )}
    </div>
  );
}
