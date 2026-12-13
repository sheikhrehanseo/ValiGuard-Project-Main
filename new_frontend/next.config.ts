import type { NextConfig } from "next";
import path from "node:path";

const upstream = (process.env.VALIGUARD_BACKEND_URL || process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:5000").replace(/\/+$/, "");

const nextConfig: NextConfig = {
  reactCompiler: true,
  devIndicators: false,
  turbopack: { root: path.resolve(__dirname) },
  outputFileTracingRoot: path.resolve(__dirname),
  // Engine.IO uses a trailing slash for polling and WebSocket upgrades.
  skipTrailingSlashRedirect: true,
  async rewrites() {
    return [
      { source: "/api/:path*", destination: `${upstream}/api/:path*` },
      { source: "/health", destination: `${upstream}/health` },
      { source: "/socket.io/", destination: `${upstream}/socket.io/` },
    ];
  },
};

export default nextConfig;
