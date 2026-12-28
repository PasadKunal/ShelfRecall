import type { NextConfig } from "next";

const config: NextConfig = {
  // There are other lockfiles above this folder on some machines.
  turbopack: { root: import.meta.dirname },
  // Stops `next dev` from adding files to the project.
  agentRules: false,
  experimental: { agentUpgrade: false },
};

export default config;
