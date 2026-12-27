import type { NextConfig } from "next";

const config: NextConfig = {
  // There are other lockfiles above this folder on some machines.
  turbopack: { root: import.meta.dirname },
};

export default config;
