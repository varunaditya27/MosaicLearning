import type { NextConfig } from "next";

// Dev-only demo UI. The browser only talks to this origin; /api/* is forwarded to the demo bridge
// (tools/e2e-demo/bridge), which talks to transcription-service and content-engine.
const bridge = process.env.BRIDGE_URL ?? "http://127.0.0.1:8090";

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${bridge}/api/:path*` }];
  },
};

export default nextConfig;
