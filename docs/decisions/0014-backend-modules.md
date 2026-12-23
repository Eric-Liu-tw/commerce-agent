# 0014：後端依業務切成 5 個模組

- 狀態：已決定
- 日期：2026-12-23

## 決策

後端仍是一個程式，裡面依**業務**分模組。每個模組有自己的 API、業務邏輯和資料表：

```text
modules/
  orders/
    router.py    接收 API 請求
    service.py   業務規則、權限和擁有權檢查
    models.py    資料表
  catalog/
  payments/
  ...
```

| 模組 | 負責 | 資料表 |
|---|---|---|
| `identity` | 登入、角色、賣家身分 | `users`、`user_identities`、`user_roles`、`refresh_tokens`、`seller_profiles` |
| `catalog` | 商品、庫存 | `products` |
| `orders` | 購物車、結帳、出貨、退貨 | `cart_items`、`orders`、`seller_orders`、`order_items`、`returns`、`return_items` |
| `payments` | 付款、退款 | `payments`、`refunds` |
| `audit` | Admin 操作紀錄 | `audit_logs` |

## 背景

[0001](0001-tech-stack.md) 決定只有一個後端。如果內部沒有界線，程式會互相糾纏，改一個功能就可能弄壞另一個，以後也很難拆開。

## 考慮過的方案

### A. 依技術分層（`routers/`、`services/`、`models/`）

- 優點：一開始很好懂。
- 缺點：改一個訂單功能，要在好幾個資料夾之間跳來跳去。久了每個檔案都互相呼叫。

### B. 依業務切模組（選擇）

- 優點：相關的程式放在一起，容易管理。之後 Agent 的工具也能直接使用各模組的 service。
- 缺點：要先想清楚界線，並持續遵守規則。

### C. 拆成微服務

- 優點：可以各自部署和擴充。
- 缺點：結帳會跨好幾個服務，[0005](0005-checkout-and-stock.md) 的「同一個 transaction」就不能用了。

## 為什麼這樣分

判斷標準不是「屬於誰」，而是「**回答什麼問題、會跟誰一起改**」。購物車和賣家資料都有 `user_id`，卻放在不同模組：

| | `seller_profiles` | `cart_items` |
|---|---|---|
| 回答的問題 | 這個人**是誰**？ | 這個人**想買什麼**？ |
| 常和誰一起改 | 角色、權限 | 結帳流程 |
| 所屬模組 | `identity` | `orders` |

如果只看 `user_id`，訂單和退貨也都得放進 `identity`，最後什麼都在裡面。

`seller_profiles` 之後如果加上商店介紹、收款帳號或評分，就不只是身分了，那時可以拆成獨立的 `sellers` 模組。

## 模組之間怎麼合作

> **補充決定 C10：每張表只屬於一個模組。**（2026-12-23 確認）
> 其他模組要讀寫時，都呼叫那個模組的 service，並共用同一個資料庫連線（`db`）：
>
> ```python
> # orders/service.py
> def checkout(db, ...):
>     order = create_order(db, ...)
>     catalog.reserve_stock(db, product_id, quantity)  # ✅
>     # db.execute("UPDATE products ...")              # ❌
> ```
>
> 這樣「庫存不能小於 0」只需要由 `catalog` 負責。共用 `db` 則讓所有動作仍在同一個 transaction，失敗會一起取消。

> **補充決定 C11：依賴只能單向，付款成功的流程由 `orders` 指揮。**（2026-12-23 確認）
> 你原本的想法是由 `payments` 主導，因為通知講的是付款。這裡改由 `orders` 指揮，原因是結帳和退款時，`orders` 本來就要呼叫 `payments`。如果 `payments` 又回頭呼叫 `orders`，兩邊就會互相依賴，改一邊可能弄壞另一邊，也很難分開測試。
>
> ```python
> # orders/service.py
> def handle_payment_success(db, provider_ref):
>     payment = payments.mark_succeeded(db, provider_ref)
>     if payment is None:  # 處理過，或查不到這筆付款
>         return
>     if not mark_order_paid(db, payment.order_id):
>         payments.request_refund(db, payment)
> ```
>
> 比喻：`orders` 是店長，`payments` 是收銀員。收銀員回報「錢收到了」，後續由店長決定。
>
> 沒採用的做法：由 `payments` 發出「付款成功」事件，再讓其他模組接收。這也能避免互相呼叫，但對目前的規模太複雜。

依賴方向：

```mermaid
flowchart TD
    orders --> catalog
    orders --> payments
    orders --> identity
    catalog --> identity
```

`identity` 在最底層，大家都需要知道「這個人是誰」，所以它不依賴商品或訂單。`audit` 沒有畫出來，需要留下紀錄的模組都可以呼叫它，它不呼叫任何模組。

## 後果

- 被呼叫的函式**不能自己 commit**，要由指揮流程的一方在最後一起 commit，否則就不是同一個 transaction。
- 收到付款通知的 API 放在 `orders`。`payments` 只存 `order_id`，不需要知道訂單怎麼運作。
- 模組之間不直接 `JOIN` 對方的表，需要資料時呼叫對方的 service。外鍵仍然可以跨模組，由資料庫保證資料存在。
- 這些規則要靠審查遵守，Python 不會自動阻止。
