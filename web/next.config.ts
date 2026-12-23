import type { NextConfig } from "next";

// 只有 Next.js 伺服器會用到，瀏覽器看不到這個網址。
const API_URL = process.env.API_URL ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,

  // 把 /api 開頭的請求原封不動轉給 FastAPI。
  // 對瀏覽器來說，網頁和 API 是同一個來源，所以不需要 CORS。
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API_URL}/api/:path*` }];
  },
};

export default nextConfig;
