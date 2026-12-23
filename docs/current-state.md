# 目前狀態

最後更新：2026-12-22

**階段：Phase 0（系統設計）。還沒有任何程式碼或資料表。**

## 已決定

| 主題 | 結果 | ADR |
|---|---|---|
| 技術棧 | Next.js + FastAPI + PostgreSQL，兩個前端 app | [0001](decisions/0001-tech-stack.md) |
| 登入 | Google OIDC，後端自己簽發 token | [0002](decisions/0002-authentication.md) |
| 授權 | 角色權限對照表 + 擁有權檢查 | [0003](decisions/0003-authorization.md) |
| 核心資料模型 | 快照、結帳、訂單分層、付款、防重複 | [0004](decisions/0004-order-snapshot-and-returns.md)～[0008](decisions/0008-checkout-idempotency.md) |
| 程式碼位置 | Monorepo | [0009](decisions/0009-monorepo.md) |

## ⚠️ 待確認

討論時由 AI 導師補上，專案擁有者還沒明確同意。文件目前先照這些內容撰寫。

| 編號 | 內容 | 位置 |
|---|---|---|
| C1 | 購物車以後端為準，前端使用樂觀更新 | [0001](decisions/0001-tech-stack.md) |
| C2 | Admin 和高風險操作每次查資料庫，一般操作只看 token | [0003](decisions/0003-authorization.md) |
| C3 | 退貨單指向 `seller_orders`，不指向 `orders` | [0004](decisions/0004-order-snapshot-and-returns.md) |
| C4 | 結帳時比對價格和上架狀態，不比對版本號 | [0005](decisions/0005-checkout-and-stock.md) |
| C5 | 退款獨立成 `refunds` 表 | [0007](decisions/0007-payment-expiry-and-refunds.md) |

## ❓ 待討論：設計缺口

寫文件時發現，還沒有決定。ADR 裡有情境和建議做法。

| 編號 | 問題 | 位置 |
|---|---|---|
| Q1 | 結帳時先建立訂單，還是先扣庫存？ | [0005](decisions/0005-checkout-and-stock.md) |
| Q2 | 付款前和逾期後，`seller_orders` 是什麼狀態？ | [0006](decisions/0006-order-layers-and-states.md) |
| Q3 | 付款通知重送或買家付了兩次時，如何避免退錯錢？ | [0007](decisions/0007-payment-expiry-and-refunds.md) |
| Q4 | 付款後取消或退貨，要不要恢復庫存？ | [0007](decisions/0007-payment-expiry-and-refunds.md) |

## 還沒開始的決策

| 主題 | 何時需要 |
|---|---|
| 後端的模組邊界（包含資料夾結構） | 開始寫程式前 |
| MVP 的最終範圍 | 開始寫程式前 |
| 商品分類 | 實作商品搜尋和篩選前 |
| 使用者行為事件 | Phase 2 前 |
| Agent 代替使用者操作時的身分 | Phase 3 |
