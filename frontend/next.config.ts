import type { NextConfig } from "next";

// Browser API calls use the same origin. API_BASE_URL remains server-side.
const apiBase = (process.env.API_BASE_URL || "http://127.0.0.1:8000/api/v1").replace(/\/+$/, "");
const config: NextConfig = {
  poweredByHeader: false,
  async rewrites() {
    return [{ source: "/api/v1/:path*", destination: apiBase + "/:path*/" }];
  },
};
export default config;
