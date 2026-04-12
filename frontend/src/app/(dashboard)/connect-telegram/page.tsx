"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { telegramApi } from "@/lib/api";
import { Radio, CheckCircle, XCircle, Loader2, Phone, Shield, Lock } from "lucide-react";

type Step = "idle" | "phone" | "code" | "password" | "done";

export default function ConnectTelegramPage() {
  const router = useRouter();
  const qc = useQueryClient();

  const [step, setStep] = useState<Step>("idle");
  const [phone, setPhone] = useState("");
  const [code, setCode] = useState("");
  const [phoneCodeHash, setPhoneCodeHash] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  const { data: session } = useQuery({
    queryKey: ["telegram-session"],
    queryFn: () => telegramApi.getSession().then((r) => r.data),
  });

  const sendCode = useMutation({
    mutationFn: () => telegramApi.sendCode(phone),
    onSuccess: (res) => {
      setPhoneCodeHash(res.data.phone_code_hash);
      setStep("code");
      setError("");
    },
    onError: (err: any) => setError(err.response?.data?.detail || "Failed to send code"),
  });

  const verifyCode = useMutation({
    mutationFn: () =>
      telegramApi.verifyCode({
        phone,
        code,
        phone_code_hash: phoneCodeHash,
        password: password || undefined,
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["telegram-session"] });
      qc.invalidateQueries({ queryKey: ["telegram-chats"] });
      setStep("done");
      setError("");
    },
    onError: (err: any) => {
      const detail = err.response?.data?.detail || "";
      if (detail.toLowerCase().includes("password") || detail.toLowerCase().includes("2fa")) {
        setStep("password");
      } else {
        setError(detail || "Verification failed");
      }
    },
  });

  const disconnect = useMutation({
    mutationFn: () => telegramApi.disconnect(),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["telegram-session"] });
      setStep("idle");
    },
  });

  if (session?.is_active) {
    return (
      <div className="max-w-lg">
        <h1 className="text-xl font-bold text-text-primary mb-6">Telegram Connection</h1>

        <div className="card">
          <div className="flex items-center gap-3 mb-4">
            <div className="w-10 h-10 rounded-full bg-gain-muted flex items-center justify-center">
              <CheckCircle size={20} className="text-gain" />
            </div>
            <div>
              <div className="font-semibold text-text-primary">Connected</div>
              <div className="text-xs text-text-muted">
                {session.telegram_first_name}{session.telegram_username ? ` (@${session.telegram_username})` : ""}
              </div>
            </div>
          </div>

          <div className="bg-bg text-text-secondary text-sm rounded-lg p-3 mb-4">
            <div>Phone: <span className="text-text-primary">{session.phone}</span></div>
          </div>

          <div className="flex gap-3">
            <button
              onClick={() => router.push("/chats")}
              className="btn-primary flex-1"
            >
              View Chats
            </button>
            <button
              onClick={() => disconnect.mutate()}
              disabled={disconnect.isPending}
              className="btn-ghost text-loss hover:bg-loss-muted"
            >
              Disconnect
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-lg">
      <h1 className="text-xl font-bold text-text-primary mb-2">Connect Telegram</h1>
      <p className="text-text-secondary text-sm mb-6">
        We use your Telegram account (read-only) to scan group messages for crypto calls.
      </p>

      {/* Prerequisites notice */}
      <div className="card mb-5">
        <div className="flex items-start gap-3">
          <Shield size={16} className="text-accent mt-0.5 flex-shrink-0" />
          <div className="text-sm text-text-secondary space-y-1">
            <p>
              Your session is stored <span className="text-text-primary font-medium">encrypted</span> and
              only used to read messages — we never send or delete anything.
            </p>
            <p>
              Requires <span className="text-text-primary font-medium">Telegram API credentials</span> configured
              in the server (.env: <code className="text-accent text-xs">TELEGRAM_API_ID</code> &amp;{" "}
              <code className="text-accent text-xs">TELEGRAM_API_HASH</code>).
            </p>
          </div>
        </div>
      </div>

      {error && (
        <div className="bg-loss-muted border border-loss/20 text-loss text-sm rounded-lg p-3 mb-4 flex items-center gap-2">
          <XCircle size={14} />
          {error}
        </div>
      )}

      {/* Step: Phone */}
      {(step === "idle" || step === "phone") && (
        <div className="card">
          <div className="flex items-center gap-2 mb-4">
            <Phone size={16} className="text-accent" />
            <h2 className="font-semibold text-text-primary">Enter phone number</h2>
          </div>
          <input
            type="tel"
            className="input mb-4"
            placeholder="+1 234 567 8900"
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
          />
          <button
            disabled={!phone || sendCode.isPending}
            onClick={() => sendCode.mutate()}
            className="btn-primary w-full"
          >
            {sendCode.isPending ? (
              <span className="flex items-center justify-center gap-2">
                <Loader2 size={14} className="animate-spin" /> Sending…
              </span>
            ) : (
              "Send verification code"
            )}
          </button>
        </div>
      )}

      {/* Step: Code */}
      {step === "code" && (
        <div className="card">
          <div className="flex items-center gap-2 mb-2">
            <CheckCircle size={16} className="text-gain" />
            <h2 className="font-semibold text-text-primary">Enter verification code</h2>
          </div>
          <p className="text-text-muted text-xs mb-4">Check your Telegram app for the code.</p>
          <input
            type="text"
            className="input mb-4 tracking-widest text-center text-lg"
            placeholder="12345"
            maxLength={8}
            value={code}
            onChange={(e) => setCode(e.target.value)}
          />
          <button
            disabled={!code || verifyCode.isPending}
            onClick={() => verifyCode.mutate()}
            className="btn-primary w-full"
          >
            {verifyCode.isPending ? (
              <span className="flex items-center justify-center gap-2">
                <Loader2 size={14} className="animate-spin" /> Verifying…
              </span>
            ) : (
              "Verify"
            )}
          </button>
          <button
            onClick={() => setStep("idle")}
            className="btn-ghost w-full mt-2 text-xs"
          >
            Use a different phone number
          </button>
        </div>
      )}

      {/* Step: 2FA Password */}
      {step === "password" && (
        <div className="card">
          <div className="flex items-center gap-2 mb-2">
            <Lock size={16} className="text-accent" />
            <h2 className="font-semibold text-text-primary">Two-factor authentication</h2>
          </div>
          <p className="text-text-muted text-xs mb-4">Enter your Telegram 2FA cloud password.</p>
          <input
            type="password"
            className="input mb-4"
            placeholder="Cloud password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
          <button
            disabled={!password || verifyCode.isPending}
            onClick={() => verifyCode.mutate()}
            className="btn-primary w-full"
          >
            {verifyCode.isPending ? "Verifying…" : "Confirm"}
          </button>
        </div>
      )}

      {/* Done */}
      {step === "done" && (
        <div className="card text-center">
          <CheckCircle size={40} className="text-gain mx-auto mb-3" />
          <h2 className="font-semibold text-text-primary mb-1">Connected!</h2>
          <p className="text-text-muted text-sm mb-4">
            Syncing your chats in the background…
          </p>
          <button onClick={() => router.push("/chats")} className="btn-primary">
            Go to Chats
          </button>
        </div>
      )}
    </div>
  );
}
