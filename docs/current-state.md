# 目前狀態

最後更新：2026-12-23

**階段：Phase 1 的第 1 段，步驟 2（Google 登入）進行中。** 步驟列表見[開發規劃](roadmap.md)。

## 已實作

- `backend/`：FastAPI，提供 `GET /health`，會實際查詢資料庫確認連線。
- `web/`：Customer 和 Seller 的 Next.js 前端，首頁顯示後端和資料庫的連線狀態。
- Google 登入：登入、換發 token、登出、`GET /api/me`，首頁顯示名字。程式在 `backend/app/modules/identity/` 和 `web/src/lib/auth.ts`。
- 資料表 `users`、`user_identities`、`refresh_tokens`，用 Alembic 建立。
- `compose.yaml`：在本機用 Docker 啟動 PostgreSQL。

**練習**：`identity/service.py` 的 `consume_refresh_token` 留給專案擁有者完成。完成前，登入後看不到名字，相關測試也會失敗。

## ⚠️ 待確認

由 AI 導師補上，專案擁有者還沒同意。

| 編號 | 內容 |
|---|---|
| C13 | 剛用過的 Refresh Token 有 10 秒寬限，見 [0018](decisions/0018-refresh-token-grace.md) |
| C14 | 資料表細節：編號用自動遞增的 `BIGINT`；不存 email；`users` 先不加帳號狀態，做 Admin 停權時再加；Refresh Token 效期 14 天，每次換發重新計算 |

## 已知的限制

- 還沒設定 CSP（[0002](decisions/0002-authentication.md) 要求），公開網站前要補上。
- 過期的 `refresh_tokens` 不會自動刪除，之後有背景程式時再清理。

## 已決定

| 主題 | 結果 | ADR |
|---|---|---|
| 技術棧 | Next.js + FastAPI + PostgreSQL，兩個前端 app | [0001](decisions/0001-tech-stack.md) |
| 登入 | Google OIDC，後端自己簽發 token | [0002](decisions/0002-authentication.md) |
| 授權 | 角色權限對照表 + 擁有權檢查 | [0003](decisions/0003-authorization.md) |
| 核心資料模型 | 快照、結帳、訂單分層、付款、防重複 | [0004](decisions/0004-order-snapshot-and-returns.md)～[0008](decisions/0008-checkout-idempotency.md) |
| 程式碼位置 | Monorepo | [0009](decisions/0009-monorepo.md) |
| Q1：結帳順序 | 先建立訂單，再扣庫存 | [0010](decisions/0010-insert-order-before-stock.md) |
| Q2：付款前的 `seller_orders` | 付款後賣家才能看到並出貨 | [0012](decisions/0012-seller-order-visibility.md) |
| Q3：付款通知 | 先認付款，再看訂單 | [0011](decisions/0011-payment-notification.md) |
| Q4：恢復庫存 | 依情境決定 | [0013](decisions/0013-restock-rules.md) |
| 後端模組 | 依業務切成 5 個模組 | [0014](decisions/0014-backend-modules.md) |
| 瀏覽器呼叫後端 | 透過 Next.js 轉發 | [0016](decisions/0016-api-through-nextjs.md) |
| Migration 工具 | Alembic | [0017](decisions/0017-alembic-migrations.md) |
| MVP 範圍 | 分段完成，第 1 段從登入到出貨 | [0015](decisions/0015-mvp-vertical-slices.md) |

## 開發時的分工

AI 寫骨架和畫面。每一步留一段核心邏輯，用**選擇題**讓專案擁有者選擇，再由專案擁有者填進程式，最後由 AI 審查。

## 補充決定

討論時由 AI 導師補上，專案擁有者於 2026-12-23 確認。

| 編號 | 內容 | 位置 |
|---|---|---|
| C1 | 購物車以後端為準，前端使用樂觀更新 | [0001](decisions/0001-tech-stack.md) |
| C2 | Admin 和高風險操作每次查資料庫，一般操作只看 token | [0003](decisions/0003-authorization.md) |
| C3 | 退貨單指向 `seller_orders`，不指向 `orders` | [0004](decisions/0004-order-snapshot-and-returns.md) |
| C4 | 結帳時比對價格和上架狀態，不比對版本號 | [0005](decisions/0005-checkout-and-stock.md) |
| C5 | 退款獨立成 `refunds` 表 | [0007](decisions/0007-payment-expiry-and-refunds.md) |
| C6 | 結帳時，檢查價格和狀態放在建立訂單之後 | [0010](decisions/0010-insert-order-before-stock.md) |
| C7 | 訂單未付款就取消時，`seller_orders` 一起改成 `cancelled` | [0012](decisions/0012-seller-order-visibility.md) |
| C8 | 賣家取消時，由賣家選擇是否恢復庫存，預設不恢復 | [0013](decisions/0013-restock-rules.md) |
| C9 | 退貨時，賣家收到並檢查後，填寫完好的數量 | [0013](decisions/0013-restock-rules.md) |
| C10 | 每張表只屬於一個模組，其他模組透過它的 service 使用 | [0014](decisions/0014-backend-modules.md) |
| C11 | 模組依賴只能單向，付款成功的流程由 `orders` 指揮，不是 `payments` | [0014](decisions/0014-backend-modules.md) |
| C12 | 第 1 段要建立的資料表，包含 `refunds` | [0015](decisions/0015-mvp-vertical-slices.md) |

## 還沒開始的決策

| 主題 | 何時需要 |
|---|---|
| 第 1 段要不要包含「付款後、出貨前取消」 | 實作結帳前 |
| 商品分類 | 實作商品搜尋和篩選前 |
| 何時開始記錄使用者行為事件，以及資料格式 | Phase 2 前，越晚開始，推薦系統可用的資料越少 |
| Agent 代替使用者操作時的身分 | Phase 3 |
