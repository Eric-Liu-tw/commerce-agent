# 0012：付款後，賣家才能看到並出貨

- 狀態：已決定
- 日期：2026-12-23
- 補充：[0006](0006-order-layers-and-states.md)

## 決策

1. `seller_orders` 在結帳時建立，狀態是 `pending_shipment`。
2. 賣家只能**看到**和**出貨** `orders.status = 'paid'` 的訂單。
3. 這個檢查集中寫在 `seller_orders` 的 service，不讓每個功能各寫一次。

```sql
SELECT so.*
FROM seller_orders so
JOIN orders o ON o.id = so.order_id
WHERE so.seller_id = 7 AND o.status = 'paid';
```

`JOIN` 的意思是把兩張表依關聯接起來查。這裡用它找出每個 `seller_orders` 所屬訂單的付款狀態。

## 背景

結帳時訂單還沒付款，但 `seller_orders` 已經是「待出貨」。如果賣家直接看到，可能會寄出沒付錢的商品。

## 考慮過的方案

### A. 狀態不變，檢查 `orders` 是否已付款（選擇）

- 優點：「付款了沒」只記在 `orders`，不會互相矛盾。
- 缺點：每個賣家功能都要經過這個檢查，所以才要集中在一個地方。

### B. 新增 `awaiting_payment` 狀態

- 優點：只看 `seller_orders` 就知道能不能出貨。
- 缺點：付款資訊存了兩份，付款時要一起更新，漏掉就會不一致。

### C. 付款成功後才建立 `seller_orders`

- 優點：賣家不可能看到未付款的訂單。
- 缺點：`order_items` 掛在 `seller_orders` 底下，付款前的商品快照沒有地方放。

## 為什麼選 A

對賣家來說，效果就是「付款後訂單才送到我這裡」，而資料仍然可以在結帳時完整建立。

## 後果

- **出貨 API 也要做同樣的檢查**，不能只在畫面上隱藏。否則賣家直接呼叫 API，就能出貨未付款的訂單。
- 只看 `seller_orders.status = 'pending_shipment'` 不代表可以出貨，統計和未來的 Agent 都要使用同一個 service。

> **補充決定 C7：訂單未付款就取消時，`seller_orders` 也改成 `cancelled`。**（2026-12-23 確認）
> 「未付款就取消」指訂單已建立、庫存已扣，但買家在付款期限內沒付錢，或自己取消。
> `orders`、`seller_orders` 和恢復庫存放在同一個 transaction。不改的話，`seller_orders` 會永遠停在「待出貨」，資料就不正確。
