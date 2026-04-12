"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { authApi, api } from "@/lib/api";
import { useAuthStore } from "@/lib/auth";

export default function RegisterPage() {
  const router = useRouter();
  const setAuth = useAuthStore((s) => s.setAuth);
  const [form, setForm] = useState({ email: "", username: "", password: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await authApi.register(form);
      const meRes = await api.get("/auth/me");
      setAuth(res.data.access_token, meRes.data);
      router.push("/connect-telegram");
    } catch (err: any) {
      setError(err.response?.data?.detail || "Registration failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center px-4">
      <div className="w-full max-w-sm">
        <div className="text-center mb-8">
          <div className="text-3xl font-bold text-text-primary mb-1">
            <span className="text-accent">&#x25E6;</span> The Seer
          </div>
          <p className="text-text-muted text-sm">Create your account</p>
        </div>

        <div className="card">
          <h1 className="text-lg font-semibold text-text-primary mb-5">Register</h1>

          {error && (
            <div className="bg-loss-muted border border-loss/20 text-loss text-sm rounded-lg p-3 mb-4">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-text-secondary text-xs mb-1.5">Email</label>
              <input
                type="email"
                required
                className="input"
                placeholder="you@example.com"
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
              />
            </div>

            <div>
              <label className="block text-text-secondary text-xs mb-1.5">Username</label>
              <input
                type="text"
                required
                minLength={3}
                maxLength={32}
                className="input"
                placeholder="satoshi"
                value={form.username}
                onChange={(e) => setForm({ ...form, username: e.target.value })}
              />
            </div>

            <div>
              <label className="block text-text-secondary text-xs mb-1.5">Password</label>
              <input
                type="password"
                required
                minLength={8}
                className="input"
                placeholder="min 8 characters"
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="btn-primary w-full mt-2"
            >
              {loading ? "Creating account…" : "Create account"}
            </button>
          </form>
        </div>

        <p className="text-center text-text-muted text-sm mt-4">
          Already have an account?{" "}
          <Link href="/login" className="text-accent hover:text-accent-light">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
