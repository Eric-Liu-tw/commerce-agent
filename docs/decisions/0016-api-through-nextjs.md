# 0016：瀏覽器透過 Next.js 轉發呼叫後端

- 狀態：已決定
- 日期：2026-12-23

## 決策

瀏覽器只連到 Next.js。網址是 `/api/...` 的請求，由 Next.js 原封不動轉給 FastAPI（`web/next.config.ts` 的 `rewrites`）。

```mermaid
flowchart LR
    B[瀏覽器] -->|localhost:3000| N[Next.js]
    N -->|/api/...| F[FastAPI :8000]
```

## 背景

瀏覽器把「協定 + 網域 + port」合稱為來源（origin）。網頁在 `localhost:3000`，後端在 `localhost:8000`，是兩個不同的來源。瀏覽器預設不讓一個來源的網頁讀取另一個來源的回應。

## 考慮過的方案

### A. 透過 Next.js 轉發（選擇）

- 優點：只有一個來源，cookie 設定最單純。部署時可以換成 Nginx 之類的工具，前端程式不用改。
- 缺點：請求多經過一站，Next.js 停掉時網頁就呼叫不到 API。

### B. 瀏覽器直接呼叫 FastAPI，用 CORS 開放

- 優點：少一站，前後端界線清楚。
- 缺點：允許的來源和 cookie 都要設定正確。太鬆是資安漏洞，太嚴會登入不了。

### C. 在 Next.js 寫一層 API，由它保管 token

- 優點：瀏覽器碰不到 token。
- 缺點：登入邏輯會進到 Next.js，違反 [0001](0001-tech-stack.md)。

## 後果

- **轉發不是保護。** 別人仍然可以直接呼叫後端，所以所有檢查都要在 FastAPI 做。
- 後端的 API 都放在 `/api` 底下。`/health` 例外，由 Next.js 伺服器直接呼叫。
- `rewrites` 的目的地在 `next build` 時就固定，部署時要在建置前設定 `API_URL`。
