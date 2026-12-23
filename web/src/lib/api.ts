// 在 Next.js 伺服器上執行，所以瀏覽器看不到這個網址。
const API_URL = process.env.API_URL ?? "http://127.0.0.1:8000";

// database 是 null 代表後端連不上，所以無法得知資料庫的狀態。
export type Health = { backend: boolean; database: boolean | null };

export async function getHealth(): Promise<Health> {
  try {
    const response = await fetch(`${API_URL}/health`, {
      cache: "no-store",
      signal: AbortSignal.timeout(5000),
    });
    // 資料庫連不上時後端會回 503，但內容仍是 JSON，所以不檢查 response.ok。
    const body: { database: string } = await response.json();
    return { backend: true, database: body.database === "ok" };
  } catch {
    return { backend: false, database: null };
  }
}
