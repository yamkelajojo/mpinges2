import type { NextConfig } from "next";

/**
 * Thin platform-runtime reverse proxy (zero TypeScript backend logic).
 * Every single API route, healthcheck, database query, auth check,
 * AES-256-GCM encryption, Stripe webhook, delivery adapter, and static
 * Vite SPA asset is served by Python 3.12 FastAPI (app/main.py) on :8000.
 */
const nextConfig: NextConfig = {
  async rewrites() {
    return {
      beforeFiles: [
        {
          source: "/api/:path*",
          destination: "http://127.0.0.1:8000/api/:path*",
        },
        {
          source: "/assets/:path*",
          destination: "http://127.0.0.1:8000/assets/:path*",
        },
        {
          source: "/images/:path*",
          destination: "http://127.0.0.1:8000/images/:path*",
        },
        {
          source: "/docs",
          destination: "http://127.0.0.1:8000/docs",
        },
        {
          source: "/openapi.json",
          destination: "http://127.0.0.1:8000/openapi.json",
        },
        {
          source: "/",
          destination: "http://127.0.0.1:8000/",
        },
        {
          source: "/:path((?!_next).*)",
          destination: "http://127.0.0.1:8000/:path*",
        },
      ],
    };
  },
};

export default nextConfig;
