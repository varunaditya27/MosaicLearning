import type { NextConfig } from "next";

// The browser only talks to this origin, so no CORS is needed. /api/* goes to one of two services:
// accounts, classes, content, teacher review, curriculum, chats and the backend's jobs to the backend; everything else (studio jobs, lectures, health) to the content engine.
// The addresses are read when the app is built, so the Docker image takes them as build arguments.
const engine = process.env.CONTENT_ENGINE_URL ?? "http://127.0.0.1:8000";
const backend = process.env.BACKEND_URL ?? "http://127.0.0.1:8010";

const nextConfig: NextConfig = {
  output: "standalone", // a small self-contained server for the Docker image
  // Streams stay open for as long as a job runs, so the proxy must not cut them at its default timeout.
  experimental: { proxyClientMaxBodySize: 202 * 1024 * 1024, proxyTimeout: 10 * 60 * 1000 },
  async rewrites() {
    return [
      { source: "/api/v1/:area(auth|users|classes|content|teacher|conversations|curriculum|generate)/:path*", destination: `${backend}/api/v1/:area/:path*` },
      { source: "/api/v1/:area(context|conversations)", destination: `${backend}/api/v1/:area` },
      // The backend's job list. /api/v1/jobs itself belongs to the studio (the content engine), so the list has its own path.
      { source: "/api/v1/my-jobs", destination: `${backend}/api/v1/jobs` },
      // The engine's own job route is /jobs/:id; the backend's are /jobs/:id/status and /jobs/:id/result.
      { source: "/api/v1/jobs/:id/:part(status|result)", destination: `${backend}/api/v1/jobs/:id/:part` },
      // Both services have a stream. The backend's job ids start with job_; the engine's are hex.
      { source: "/api/v1/jobs/:id(job_[A-Za-z0-9]+)/:part(stream|cancel)", destination: `${backend}/api/v1/jobs/:id/:part` },
      // Lectures belong to the backend (P29), except the studio's own steps on one: generate, its saved files, and health.
      { source: "/api/v1/lectures/health", destination: `${engine}/api/v1/lectures/health` },
      { source: "/api/v1/lectures/:id/generate", destination: `${engine}/api/v1/lectures/:id/generate` },
      { source: "/api/v1/lectures/:id/files/:path*", destination: `${engine}/api/v1/lectures/:id/files/:path*` },
      { source: "/api/v1/lectures", destination: `${backend}/api/v1/lectures` },
      { source: "/api/v1/lectures/:path*", destination: `${backend}/api/v1/lectures/:path*` },
      { source: "/api/:path*", destination: `${engine}/api/:path*` },
    ];
  },
};

export default nextConfig;
