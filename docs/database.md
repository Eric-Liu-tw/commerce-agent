# 資料庫設計

這份文件描述已決定的資料模型。目前已建立 `users`、`user_identities` 和 `refresh_tokens`，實際欄位以 `backend/app/modules/identity/models.py` 為準。其他的表這裡只列出討論過的重要欄位，完整欄位、型別和索引會在寫 Migration 前確認。

這是完整的模型。開發時只先建立第 1 段需要的資料表，見 [ADR 0015](decisions/0015-mvp-vertical-slices.md)。每張表屬於哪個後端模組，見 [ADR 0014](decisions/0014-backend-modules.md)。

## 先認識幾個名詞

| 名詞 | 意思 |
|---|---|
| 主鍵（Primary Key） | 每筆資料唯一的編號，通常是 `id` |
| 外鍵（Foreign Key） | 指向另一張表的編號。資料庫會確認對方真的存在 |
| 一對多 | 一筆資料對應多筆，例如一張訂單有多項商品 |
| `UNIQUE` | 限制某個值或某組值不能重複 |
| `CHECK` | 限制值必須符合條件，例如庫存不能小於 0 |
| Transaction | 一組動作全部成功，或全部取消 |

## 資料表關係

線的一端是 `||`（一筆），另一端是 `o{`（零到多筆）或 `|{`（一到多筆）。

```mermaid
erDiagram
    users ||--|{ user_identities : "登入方式"
    users ||--o{ user_roles : "角色"
    users ||--o{ refresh_tokens : "登入狀態"
    users ||--o| seller_profiles : "開店"
    seller_profiles ||--o{ products : "販售"
    users ||--o{ cart_items : "購物車"
    products ||--o{ cart_items : "被加入"
    users ||--o{ orders : "下單"
    orders ||--o{ payments : "付款嘗試"
    payments ||--o{ refunds : "退款"
    orders ||--|{ seller_orders : "依賣家拆分"
    seller_profiles ||--o{ seller_orders : "出貨"
    seller_orders ||--|{ order_items : "商品明細"
    products ||--o{ order_items : "來源商品"
    seller_orders ||--o{ returns : "退貨單"
    returns ||--|{ return_items : "退貨明細"
    order_items ||--o{ return_items : "被退的商品"
```

`audit_logs` 記錄 Admin 對各種資料的操作，沒有畫在圖上。

## 使用者與賣家

| 資料表 | 用途 | 重要欄位 |
|---|---|---|
| `users` | 一個人一筆，不分買家或賣家 | `id`、`display_name`、帳號狀態（還沒建立） |
| `user_identities` | 外部登入身分 | `user_id`、`provider`、`provider_user_id`（Google 的 `sub`） |
| `user_roles` | 這個人有哪些角色 | `user_id`、`role` |
| `refresh_tokens` | 可撤銷的登入憑證 | `user_id`、token 的 hash、`expires_at`、`used_at`、`revoked_at` |
| `seller_profiles` | 店家 | `user_id`、店名、狀態 |
| `audit_logs` | Admin 操作紀錄 | 誰、何時、對什麼、做了什麼、原因 |

- `UNIQUE (provider, provider_user_id)`：同一個 Google 帳號只對應一個使用者。
- `refresh_tokens.used_at` 是換成新 token 的時間，`revoked_at` 是登出或懷疑被偷而作廢的時間。兩個都是空的，而且還沒過期，才能使用。
- `UNIQUE (user_id, role)`：同一個角色不重複給。
- `seller_profiles.user_id` 是 `UNIQUE`：MVP 先一人一店。

相關決策：[0002](decisions/0002-authentication.md)、[0003](decisions/0003-authorization.md)

## 商品與購物車

| 資料表 | 用途 | 重要欄位 |
|---|---|---|
| `products` | 商品**目前**的資料 | `seller_id`、名稱、`price`、`stock`、`status` |
| `cart_items` | 購物車內容 | `user_id`、`product_id`、`quantity` |

- `CHECK (stock >= 0)`：防止超賣的最後防線。
- 刪除商品只改 `status`，舊訂單才不會指向不存在的商品。
- 購物車不存價格，顯示時使用商品目前的價格，也不影響庫存。

相關決策：[0004](decisions/0004-order-snapshot-and-returns.md)、[0005](decisions/0005-checkout-and-stock.md)

## 訂單與付款

| 資料表 | 用途 | 重要欄位 |
|---|---|---|
| `orders` | 一次結帳 | `user_id`、總額、付款狀態、`expires_at`、`idempotency_key` |
| `payments` | 每次付款嘗試 | `order_id`、金額、狀態、`provider_ref`（金流公司的交易編號） |
| `refunds` | 每次退款 | `payment_id`、金額、狀態 |
| `seller_orders` | 一個賣家的那一包 | `order_id`、`seller_id`、出貨狀態、物流單號 |
| `order_items` | 交易當時的商品快照 | `seller_order_id`、`product_id`、商品名稱、單價、`quantity` |

- `UNIQUE (user_id, idempotency_key)`：防止重複下單。
- `payments.provider_ref` 是 `UNIQUE`：每則付款通知只會對到一筆付款。
- 付款前 `seller_orders` 就已經是 `pending_shipment`。能不能出貨，還要看 `orders` 是否為 `paid`。
- 取消 `seller_orders` 時，要記錄是買家還是賣家取消，因為恢復庫存的規則不同。
- `CHECK (quantity > 0)`：購買數量必須大於 0。
- `order_items` 不存狀態，也不直接指向 `orders`。要找訂單時，經過 `seller_orders`。

相關決策：[0006](decisions/0006-order-layers-and-states.md)、[0007](decisions/0007-payment-expiry-and-refunds.md)、[0008](decisions/0008-checkout-idempotency.md)、[0010](decisions/0010-insert-order-before-stock.md)、[0011](decisions/0011-payment-notification.md)、[0012](decisions/0012-seller-order-visibility.md)、[0013](decisions/0013-restock-rules.md)

## 退貨

| 資料表 | 用途 | 重要欄位 |
|---|---|---|
| `returns` | 一張退貨單 | `seller_order_id`、狀態 |
| `return_items` | 退哪項商品、退幾件 | `return_id`、`order_item_id`、`quantity`、檢查後完好的數量 |

- 已退數量加上這次的數量，不能超過購買數量。這要跨多筆資料計算，單純的 `CHECK` 做不到，由後端檢查。
- 庫存只恢復賣家檢查後完好的數量，不能超過退貨數量。
- 退貨單會經過哪些狀態還沒設計。

相關決策：[0004](decisions/0004-order-snapshot-and-returns.md)、[0013](decisions/0013-restock-rules.md)

## 完整例子

小明向賣家 A 買 1 副耳機（1,000 元），向賣家 B 買 2 條充電線（每條 150 元）。付款後 A 已出貨，B 還沒有。

**orders**

| id | 買家 | 總額 | 付款狀態 |
|---|---|---|---|
| 101 | 小明 | 1300 | `paid` |

**seller_orders**

| id | order_id | 賣家 | 出貨狀態 |
|---|---|---|---|
| 1 | 101 | A | `shipped` |
| 2 | 101 | B | `pending_shipment` |

**order_items**

| id | seller_order_id | 商品 | 單價 | 數量 |
|---|---|---|---|---|
| 1 | 1 | 耳機 | 1000 | 1 |
| 2 | 2 | 充電線 | 150 | 2 |

接著 B 發現充電線損壞，取消出貨：

1. `seller_orders` 第 2 筆改成 `cancelled`。
2. `refunds` 新增一筆，金額 150 × 2 = 300，狀態 `refund_pending`。
3. 背景程式退款成功後，改成 `refunded`。

`orders` 和 `order_items` 都不用改。因為是賣家取消，庫存不會自動恢復。

## 還沒設計

- 商品分類和商品圖片。
- 使用者行為事件（瀏覽、加入購物車等），推薦系統會用到。
- Agent 和 Workflow 的資料。
