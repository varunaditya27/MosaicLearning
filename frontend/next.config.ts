import type { NextConfig } from "next";

// The browser only talks to this origin; /api/* is proxied to the content engine so no CORS is needed.
const engine = process.env.CONTENT_ENGINE_URL ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${engine}/api/:path*` }];
  },
};

export default nextConfig;
