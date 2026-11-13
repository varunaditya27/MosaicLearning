import type { NextConfig } from "next";

// The browser only talks to this origin; /api/* is proxied to the content engine so no CORS is needed.
// The address is read when the app is built, so the Docker image takes it as a build argument.
const engine = process.env.CONTENT_ENGINE_URL ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  output: "standalone", // a small self-contained server for the Docker image
  experimental: { proxyClientMaxBodySize: 202 * 1024 * 1024 },
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${engine}/api/:path*` }];
  },
};

export default nextConfig;
