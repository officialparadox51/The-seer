export interface User {
  id: string;
  email: string;
  username: string;
}

export interface TelegramSession {
  id: string;
  phone: string;
  telegram_username: string | null;
  telegram_first_name: string | null;
  is_active: boolean;
  created_at: string;
}

export interface TelegramChat {
  id: string;
  chat_id: number;
  title: string;
  chat_type: string;
  member_count: number | null;
  username: string | null;
  is_monitoring: boolean;
  last_scraped_at: string | null;
}

export interface CryptoCall {
  id: string;
  message_id: number;
  message_text: string | null;
  caller_username: string | null;
  token_address: string;
  token_symbol: string | null;
  token_name: string | null;
  chain: string | null;
  called_at: string;
  call_price_usd: number | null;
  call_mcap_usd: number | null;
  current_price_usd: number | null;
  current_mcap_usd: number | null;
  current_multiplier: number | null;
  ath_price_usd: number | null;
  ath_mcap_usd: number | null;
  ath_multiplier: number | null;
  ath_achieved_at: string | null;
  last_updated_at: string | null;
}

export interface HitRateBucket {
  label: string;
  count: number;
  percentage: number;
  avg_max_multiplier: number | null;
}

export interface ChatAnalytics {
  chat_id: string;
  chat_title: string;
  timeframe: string;
  total_calls: number;
  buckets: HitRateBucket[];
}

export interface PriceUpdate {
  call_id: string;
  token_symbol: string | null;
  token_address: string;
  current_price_usd: number | null;
  current_multiplier: number | null;
  ath_multiplier: number | null;
}

export type Timeframe = "1d" | "3d" | "7d" | "30d";
