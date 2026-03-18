import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  /**
   * TODO: add proxying?
   * 
   * This is needed to allow the frontend to talk to the backend server
   *    to fetch session cookies etc, without running into CORS issues. 
   *    It proxies requests from the frontend to the backend.
   * The thing is the backend issuing cookies and the backend issuing the frontend pages
   *    are different services and as as a result - different sources
   */
  // async rewrites() {
  //   return [
  //     {
  //       source: '/api/:path*', 
  //       destination: 'http://localhost:8010/:path*', 
  //     },
  //   ];
  // },
};

export default nextConfig;