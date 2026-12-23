# 0003：授權（誰可以做什麼）

- 狀態：已決定
- 日期：2026-12-22

## 決策

每個操作要通過兩種檢查：

1. **權限檢查**：這個角色能不能做這種事？使用程式碼裡的「角色 → 權限」對照表和 `require()`。
2. **擁有權檢查**：這一筆資料是不是他的？在後端 service 層檢查。

另外：

- 「某個人有哪些角色」存在資料庫的 `user_roles`，一個人可以有多個角色。
- 移除某人的角色時，同時撤銷他的 Refresh Token，強制重新登入。
- Admin 操作要寫入 `audit_logs`：誰、何時、對什麼、做了什麼、為什麼。

以下是示意，不是最後的程式碼：

```python
ROLE_PERMISSIONS = {
    "seller": {"product:update_own"},
    "admin": {"product:takedown_any"},  # 沒有修改價格的權限
}

def update_product(actor, product_id, changes):
    require(actor, "product:update_own")
    product = get_product(product_id)
    if product.seller_id != actor.seller_id:  # 擁有權檢查
        raise NotFound()
    ...

def takedown_product(actor, product_id, reason):
    require(actor, "product:takedown_any")
    # 下架，並寫入 audit log
    ...
```

## 背景

只看角色，會漏掉兩種問題：

| 問題 | 例子 | 用什麼防止 |
|---|---|---|
| **IDOR**：碰到不屬於自己的資料 | 賣家 A 把網址的商品編號改掉，就改到賣家 B 的商品 | 擁有權檢查 |
| **BFLA**：用到不該用的功能 | 一般使用者直接呼叫 Admin API | 權限檢查 |

Admin 本來就能下架任何商品，所以不適用擁有權檢查。但「是 Admin 就全部放行」會讓他也能改價格或收款帳號，因此下架是一個**獨立的動作**，有自己的權限。

## 考慮過的方案

### A. 到處寫 `if role == "admin"`

- 優點：最快。
- 缺點：Admin 權力過大。新增「客服」這類角色時，每一處都要改。

### B. 程式碼裡的角色權限對照表（選擇）

- 優點：集中、簡單、好測試。
- 缺點：修改某個角色的權限時，要重新部署。

### C. 角色和權限全部存在資料庫

- 優點：最有彈性，可以在後台調整。
- 缺點：要多幾張表和管理介面，MVP 用不到。

## 為什麼選 B

角色能做的事通常只在系統改版時才會變，所以要重新部署不是大問題。常變動的是「誰是什麼角色」，這部分本來就在資料庫，改了不用部署。

## 後果

- `products` 用 `seller_id` 指向 `seller_profiles`，不直接指向 `users`。商品屬於「店」，以後才容易支援停權或多人管理。
- 後端必須從登入身分推出 `seller_id`，**不能相信前端傳來的值**。
- 檢查放在 service 層，之後 Agent 呼叫同一個 service 時也會被檢查。
- 之後想改成 C，主要只需要換掉 `require()` 的內部做法。

> **補充決定 C2：依風險決定要不要查資料庫。**（2026-12-23 確認）
> Token 是簽發當下的快照。某人剛被移除 Admin 角色時，手上的 Access Token 還會有效一段時間。你提出「同時查 token 和目前身分」來解決，這裡補上範圍：
>
> | 操作 | 做法 |
> |---|---|
> | 所有 Admin 操作、高風險操作（退款、改收款帳號） | 每次都查資料庫目前的角色和帳號狀態 |
> | 一般操作（瀏覽、加入購物車） | 只看 token，接受最多約 15 分鐘的延遲 |
>
> 代價是要維護哪些操作屬於高風險。
