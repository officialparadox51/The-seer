/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        bg: {
          DEFAULT: "#09090e",
          card: "#111118",
          hover: "#1a1a24",
          border: "#1e1e2e",
        },
        accent: {
          DEFAULT: "#7c3aed",
          hover: "#6d28d9",
          light: "#a78bfa",
        },
        gain: {
          DEFAULT: "#22c55e",
          dim: "#16a34a",
          muted: "rgba(34,197,94,0.12)",
        },
        loss: {
          DEFAULT: "#ef4444",
          dim: "#dc2626",
          muted: "rgba(239,68,68,0.12)",
        },
        warn: {
          DEFAULT: "#f59e0b",
          muted: "rgba(245,158,11,0.12)",
        },
        text: {
          primary: "#f1f5f9",
          secondary: "#94a3b8",
          muted: "#475569",
        },
      },
      fontFamily: {
        mono: ["'JetBrains Mono'", "Menlo", "Monaco", "Consolas", "monospace"],
      },
      backgroundImage: {
        "gradient-radial": "radial-gradient(var(--tw-gradient-stops))",
      },
    },
  },
  plugins: [],
};
