# 架構決策紀錄（ADR）

ADR（Architecture Decision Record）記錄一個重要決策：當時遇到什麼問題、有哪些選項、選了什麼、要付出什麼代價。程式碼只看得出「現在怎麼做」，ADR 說明「為什麼這樣做」。

| 編號 | 決策 | 日期 |
|---|---|---|
| [0001](0001-tech-stack.md) | 技術棧：Next.js + FastAPI + PostgreSQL，前端分成兩個 app | 2026-12-16 |
| [0002](0002-authentication.md) | 登入：Google OIDC，後端自己簽發 token | 2026-12-16 |
| [0003](0003-authorization.md) | 授權：角色權限對照表 + 擁有權檢查 | 2026-12-22 |
| [0004](0004-order-snapshot-and-returns.md) | 訂單明細存快照，退貨記數量 | 2026-12-22 |
| [0005](0005-checkout-and-stock.md) | 結帳用一個 transaction，庫存用條件式更新 | 2026-12-22 |
| [0006](0006-order-layers-and-states.md) | 付款狀態和出貨狀態分成兩層 | 2026-12-22 |
| [0007](0007-payment-expiry-and-refunds.md) | 付款期限、逾期付款與退款 | 2026-12-22 |
| [0008](0008-checkout-idempotency.md) | 用 Idempotency Key 防止重複下單 | 2026-12-22 |
| [0009](0009-monorepo.md) | 程式碼放在同一個 repo | 2026-12-22 |
| [0010](0010-insert-order-before-stock.md) | 結帳時先建立訂單，再扣庫存（取代 0005 的步驟順序） | 2026-12-23 |
| [0011](0011-payment-notification.md) | 收到付款通知時，先認付款，再看訂單（取代 0007 的部分內容） | 2026-12-23 |
| [0012](0012-seller-order-visibility.md) | 付款後，賣家才能看到並出貨 | 2026-12-23 |
| [0013](0013-restock-rules.md) | 取消或退貨時，依情境恢復庫存 | 2026-12-23 |
| [0014](0014-backend-modules.md) | 後端依業務切成 5 個模組 | 2026-12-23 |
| [0015](0015-mvp-vertical-slices.md) | MVP 分段完成，先打通最短的路 | 2026-12-23 |
| [0016](0016-api-through-nextjs.md) | 瀏覽器透過 Next.js 轉發呼叫後端 | 2026-12-23 |
| [0017](0017-alembic-migrations.md) | 用 Alembic 管理資料表變更 | 2026-12-23 |
| [0018](0018-refresh-token-grace.md) | ⚠️ 待確認：剛用過的 Refresh Token 有 10 秒寬限（修改 0002） | 2026-12-23 |

## 標記

- **補充決定（C1～C12）**：討論時由 AI 導師補上，專案擁有者於 2026-12-23 確認。
- **⚠️ 待確認**：由 AI 導師補上，但專案擁有者還沒明確同意。目前有 C13、C14。
- **後續（Q1～Q4）**：寫第一批 ADR 時發現的設計缺口，已由 0010～0013 決定。

補充決定的完整清單在 [current-state.md](../current-state.md)。

## 規則

1. 每份 ADR 包含：決策、背景、考慮過的方案（含優缺點）、後果。
2. 要推翻已合併的決策時，新增一份 ADR 說明原因，並在舊的那份標示「已被 00XX 取代」。只取代一部分時，寫清楚是哪一部分。不要直接改寫舊內容。
3. 編號不重複使用。
