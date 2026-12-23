import { Suspense } from "react";
import { connection } from "next/server";
import { getHealth } from "@/lib/api";

export default function Home() {
  return (
    <main>
      <h1>commerce-agent</h1>
      <Suspense fallback={<p>檢查連線中…</p>}>
        <SystemStatus />
      </Suspense>
    </main>
  );
}

async function SystemStatus() {
  // 每次打開頁面都重新檢查，不使用建置時的結果。
  await connection();
  const health = await getHealth();

  return (
    <ul>
      <li>後端：{label(health.backend)}</li>
      <li>資料庫：{label(health.database)}</li>
    </ul>
  );
}

function label(connected: boolean | null) {
  if (connected === null) return "❔ 無法得知";
  return connected ? "✅ 連線正常" : "❌ 連不上";
}
