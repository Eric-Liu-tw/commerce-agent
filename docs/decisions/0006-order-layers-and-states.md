# 0006：付款和出貨分成兩層

- 狀態：已決定
- 日期：2026-12-22

## 決策

買家一次結帳可以包含多個賣家的商品，所以訂單分成三層：

| 層 | 代表什麼 | 有狀態嗎 |
|---|---|---|
| `orders` | 一次結帳、一次付款 | 有，**只管付款** |
| `seller_orders` | 其中一個賣家的那一包 | 有，**只管出貨** |
| `order_items` | 一項商品的快照 | 沒有 |

**`orders`（付款）**

```mermaid
stateDiagram-v2
    [*] --> pending_payment
    pending_payment --> paid: 付款成功
    pending_payment --> cancelled: 逾期或買家取消
```

**`seller_orders`（出貨）**

```mermaid
stateDiagram-v2
    [*] --> pending_shipment
    pending_shipment --> shipped: 賣家出貨
    pending_shipment --> cancelled: 出貨前取消
    shipped --> completed: 送達
```

圖上沒有的箭頭就是不允許，後端要拒絕，例如 `cancelled → shipped`。`pending_shipment` 是討論中「待出貨」的暫定英文名稱。

## 背景

小明一次買了賣家 A 的耳機（1,000 元 × 1）和賣家 B 的充電線（150 元 × 2），共 1,300 元。隔天 A 出貨了，B 還沒有。如果整張訂單只有一個狀態，不管寫 `paid` 或 `shipped` 都不對。

## 考慮過的方案

### A. 狀態放在 `order_items`

- 優點：不用加表。
- 缺點：同一包裹有 5 項商品時，狀態和物流單號要重複記 5 次，可能互相矛盾。

### B. 加入 `seller_orders`（選擇）

- 優點：一次付款，各自出貨。賣家只需要看自己的 `seller_orders`，擁有權檢查也簡單。
- 缺點：多一張表，查詢多一層。

### C. 每個賣家一張獨立訂單，再用付款群組綁在一起

- 優點：每張訂單都很單純，賣家之間完全獨立。
- 缺點：買一次卻看到多張訂單，一筆付款也要對應多張訂單。

## 為什麼選 B

從買家和賣家會看到的畫面反推，這種分法最方便，也最容易理解。

## 後果

付款後，賣家 B 要取消，但 A 已經出貨：

| 資料 | 改變 |
|---|---|
| B 的 `seller_orders` | 改成 `cancelled` |
| A 的 `seller_orders` | 不變，維持 `shipped` |
| `orders` | 不變，維持 `paid` |
| `order_items` | 不變 |
| 退款 | 退 B 的 300 元 |

- 買家看到的「部分取消」「已完成」由各個 `seller_orders` **即時推算**，不另外存。原則是**同一個事實只存一個地方**，否則遲早會不一致。
- 就算付款後所有賣家都取消，`orders` 也維持 `paid`，因為「曾經付款成功」仍是事實，退款另外記錄。
- 退貨可能只退一部分，所以由 `returns` 自己的狀態管理，不放進這兩個狀態機。

## 這個決策中途改過

最初只有一個狀態機，放在 `orders`：`pending_payment → paid → shipped → completed`。考慮到一張訂單有多個賣家後，才拆成現在的兩個。

> ❓ **待討論 Q2：付款前的 `seller_orders` 是什麼狀態？**
> `seller_orders` 在結帳時就會建立，但當時還沒付款。如果直接顯示「待出貨」，賣家可能會寄出沒付錢的商品。訂單逾期取消時，它也要有對應的處理。
> 建議：賣家只能看到並出貨 `orders` 已是 `paid` 的部分，訂單逾期時再把 `seller_orders` 一起改成 `cancelled`。
