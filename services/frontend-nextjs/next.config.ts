import type { NextConfig } from "next";

const isDocker = process.env.DEPLOY_TARGET === "docker";
const frontendRoot = __dirname;

const nextConfig: NextConfig = {
  outputFileTracingRoot: frontendRoot,
  ...(isDocker && { output: "standalone" }),

  async rewrites() {
    const apiGatewayUrl = process.env.API_GATEWAY_URL;
    if (!apiGatewayUrl) {
      return [];
    }
    return [
      {
        source: "/api/:path*",
        destination: `${apiGatewayUrl.replace(/\/$/, "")}/:path*`,
      },
    ];
  },
};

export default nextConfig;
