"use client";

import { useState, useEffect, useRef } from "react";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { chatsApi, analyticsApi, telegramApi } from "@/lib/api";
import type { CryptoCall, ChatAnalytics, Timeframe, PriceUpdate } from "@/types";
import {
  formatUsd,
  formatMultiplier,
  multiplierColor,
  shortenAddress,
  cn,
  bucketColor,
} from "@/lib/utils";
import { useAuthStore } from "@/lib/auth";
import { formatDistanceToNow } from "date-fns";
import { TrendingUp, Zap, RefreshCw, ExternalLink } from "lucide-react";
import HitRateBar from "@/components/HitRateBar";

const TIMEFRAMES: { label: string; value: Timeframe }[] = [
  { label: "24h", value: "1d" },
  { label: "3d", value: "3d" },
  { label: "7d", value: "7d" },
  { label: "30d", value: "30d" },
];

const WS_URL = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000";

export default function ChatDetailPage() {
  const { chatId } = useParams<{ chatId: string }>();
  const { token } = useAuthStore();
  const [timeframe, setTimeframe] = useState<Timeframe>("7d");
  const [livePrices, setLivePrices] = useState<Map<string, PriceUpdate>>(new Map());
  const wsRef = useRef<WebSocket | null>(null);

  // Chat info
  const { data: chats = [] } = useQuery({
    queryKey: ["telegram-chats"],
    queryFn: () => telegramApi.getChats().then((r) => r.data),
  });
  const chat = chats.find((c) => c.id === chatId);

  // Calls
  const {
    data: calls = [],
    isLoading: callsLoading,
    refetch,
  } = useQuery({
    queryKey: ["chat-calls", chatId],
    queryFn: () => chatsApi.getCalls(chatId, 0, 100).then((r) => r.data),
    refetchInterval: 60_000,
  });

  // Analytics
  const { data: analytics } = useQuery<ChatAnalytics>({
    queryKey: ["chat-analytics", chatId, timeframe],
    queryFn: () =>
      analyticsApi.chatAnalytics(chatId, timeframe).then((r) => r.data),
  });

  // WebSocket for live prices
  useEffect(() => {
    if (!token) return;
    const ws = new WebSocket(`${WS_URL}/ws/prices?token=${token}`);
    wsRef.current = ws;

    ws.onmessage = (evt) => {
      try {
        const msg = JSON.parse(evt.data);
        if (msg.type === "price_update") {
          setLivePrices((prev) => {
            const next = new Map(prev);
            (msg.data as PriceUpdate[]).forEach((u) => next.set(u.call_id, u));
            return next;
          });
        }
      } catch {}
    };

    return () => ws.close();
  }, [token]);

  // Merge live prices into calls
  const enrichedCalls = calls.map((call) => {
    const live = livePrices.get(call.id);
    if (!live) return call;
    return {
      ...call,
      current_price_usd: live.current_price_usd ?? call.current_price_usd,
      current_multiplier: live.current_multiplier ?? call.current_multiplier,
      ath_multiplier: live.ath_multiplier ?? call.ath_multiplier,
    };
  });

  return (
    <div>
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-xl font-bold text-text-primary">
            {chat?.title ?? "Chat"}
          </h1>
          <div className="text-xs text-text-muted mt-0.5 flex items-center gap-2">
            {chat?.chat_type}
            {chat?.member_count && ` · ${chat.member_count.toLocaleString()} members`}
            <span className="flex items-center gap-1 text-gain">
              <Zap size={10} />
              Live prices
            </span>
          </div>
        </div>

        <div className="flex items-center gap-2">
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

          <button
            onClick={() => refetch()}
            className="btn-ghost p-2"
            title="Refresh"
          >
            <RefreshCw size={14} />
          </button>
        </div>
      </div>

      {/* Analytics card */}
      {analytics && (
        <div className="card mb-6">
          <div className="flex items-center gap-2 mb-3">
            <TrendingUp size={14} className="text-accent" />
            <span className="text-sm font-semibold text-text-primary">
              Hit Rate — {timeframe === "1d" ? "24h" : timeframe === "30d" ? "30d" : timeframe}
            </span>
          </div>
          <HitRateBar analytics={analytics} showLabels />
        </div>
      )}

      {/* Calls table */}
      <div className="card p-0 overflow-hidden">
        <div className="px-5 py-3 border-b border-bg-border flex items-center justify-between">
          <span className="text-sm font-semibold text-text-primary">
            Crypto Calls
            <span className="text-text-muted font-normal ml-2 text-xs">
              ({enrichedCalls.length})
            </span>
          </span>
        </div>

        {callsLoading ? (
          <div className="flex items-center justify-center h-32">
            <RefreshCw size={18} className="animate-spin text-accent" />
          </div>
        ) : enrichedCalls.length === 0 ? (
          <div className="text-center py-16 text-text-muted">
            No crypto calls detected yet.
            <br />
            <span className="text-xs">Scraping runs every hour.</span>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-bg-border">
                  {[
                    "Token",
                    "Called",
                    "Call MCap",
                    "Current MCap",
                    "Current",
                    "ATH",
                    "Caller",
                    "",
                  ].map((h) => (
                    <th
                      key={h}
                      className="px-4 py-2.5 text-left text-text-muted font-semibold uppercase tracking-wider"
                    >
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {enrichedCalls.map((call) => (
                  <CallRow key={call.id} call={call} />
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

function CallRow({ call }: { call: CryptoCall }) {
  const dexUrl = call.chain
    ? `https://dexscreener.com/${call.chain}/${call.token_address}`
    : null;

  const athClass = multiplierColor(call.ath_multiplier);
  const curClass = multiplierColor(call.current_multiplier);

  return (
    <tr className="border-b border-bg-border/50 table-row-hover">
      {/* Token */}
      <td className="px-4 py-3">
        <div className="font-bold text-text-primary">
          {call.token_symbol ?? "?"}
        </div>
        <div className="text-text-muted text-[10px]">
          {call.token_name ?? shortenAddress(call.token_address)}
        </div>
        {call.chain && (
          <div className="text-[9px] text-text-muted uppercase mt-0.5">
            {call.chain}
          </div>
        )}
      </td>

      {/* Called at */}
      <td className="px-4 py-3 text-text-secondary">
        {formatDistanceToNow(new Date(call.called_at), { addSuffix: true })}
      </td>

      {/* Call MCap */}
      <td className="px-4 py-3 text-text-secondary">
        {formatUsd(call.call_mcap_usd)}
      </td>

      {/* Current MCap */}
      <td className="px-4 py-3 text-text-secondary">
        {formatUsd(call.current_mcap_usd)}
      </td>

      {/* Current multiplier */}
      <td className={cn("px-4 py-3 font-bold", curClass)}>
        {formatMultiplier(call.current_multiplier)}
      </td>

      {/* ATH multiplier */}
      <td className={cn("px-4 py-3 font-bold", athClass)}>
        {formatMultiplier(call.ath_multiplier)}
        {call.ath_achieved_at && (
          <div className="text-[9px] text-text-muted font-normal">
            {formatDistanceToNow(new Date(call.ath_achieved_at), { addSuffix: true })}
          </div>
        )}
      </td>

      {/* Caller */}
      <td className="px-4 py-3 text-text-muted">
        {call.caller_username ? `@${call.caller_username}` : "—"}
      </td>

      {/* DexScreener link */}
      <td className="px-4 py-3">
        {dexUrl && (
          <a
            href={dexUrl}
            target="_blank"
            rel="noopener noreferrer"
            onClick={(e) => e.stopPropagation()}
            className="text-accent hover:text-accent-light"
          >
            <ExternalLink size={12} />
          </a>
        )}
      </td>
    </tr>
  );
}
