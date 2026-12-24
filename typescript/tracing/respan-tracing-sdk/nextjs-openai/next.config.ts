import path from "node:path";
import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // This app has its own lockfile; without this, Next picks the parent
  // respan-tracing-sdk/yarn.lock as the workspace root.
  outputFileTracingRoot: path.join(__dirname),
  webpack: (config, { isServer }) => {
    // Enable symlink resolution for webpack
    config.resolve.symlinks = true;
    return config;
  },
};

export default nextConfig;
