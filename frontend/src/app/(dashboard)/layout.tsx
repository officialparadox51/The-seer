"use client";

import { useEffect } from "react";
import { useRouter, usePathname } from "next/navigation";
import Link from "next/link";
import { useAuthStore } from "@/lib/auth";
import {
  LayoutDashboard,
  MessageSquare,
  Settings,
  LogOut,
  Radio,
} from "lucide-react";
import { cn } from "@/lib/utils";

const NAV = [
  { href: "/dashboard", label: "Dashboard", Icon: LayoutDashboard },
  { href: "/chats", label: "Chats", Icon: MessageSquare },
  { href: "/connect-telegram", label: "Telegram", Icon: Radio },
];

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const { token, user, logout, isLoading } = useAuthStore();

  useEffect(() => {
    if (!isLoading && !token) {
      router.replace("/login");
    }
  }, [token, isLoading, router]);

  if (isLoading || !token) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="w-8 h-8 border-2 border-accent border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  function handleLogout() {
    logout();
    router.push("/login");
  }

  return (
    <div className="flex min-h-screen">
      {/* Sidebar */}
      <aside className="w-56 bg-bg-card border-r border-bg-border flex flex-col fixed h-full z-10">
        {/* Logo */}
        <div className="px-5 py-5 border-b border-bg-border">
          <div className="text-xl font-bold text-text-primary">
            <span className="text-accent">&#x25E6;</span> The Seer
          </div>
          <div className="text-xs text-text-muted mt-0.5">Crypto call tracker</div>
        </div>

        {/* Nav */}
        <nav className="flex-1 p-3 space-y-0.5">
          {NAV.map(({ href, label, Icon }) => (
            <Link
              key={href}
              href={href}
              className={cn(
                "flex items-center gap-2.5 px-3 py-2.5 rounded-lg text-sm transition-colors",
                pathname === href || pathname.startsWith(href + "/")
                  ? "bg-accent/20 text-accent-light font-semibold"
                  : "text-text-secondary hover:text-text-primary hover:bg-bg-hover"
              )}
            >
              <Icon size={16} />
              {label}
            </Link>
          ))}
        </nav>

        {/* User / Logout */}
        <div className="p-3 border-t border-bg-border">
          <div className="px-3 py-2 mb-1">
            <div className="text-xs text-text-primary font-semibold truncate">
              {user?.username ?? "—"}
            </div>
            <div className="text-xs text-text-muted truncate">{user?.email ?? ""}</div>
          </div>
          <button
            onClick={handleLogout}
            className="flex items-center gap-2 w-full px-3 py-2 text-sm text-text-muted
                       hover:text-loss hover:bg-loss-muted rounded-lg transition-colors"
          >
            <LogOut size={14} />
            Sign out
          </button>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 ml-56 p-6 overflow-y-auto">{children}</main>
    </div>
  );
}
