# 系統架構

這份文件描述**已決定的設計**，大部分還沒實作。目前有專案骨架和 Google 登入。實際進度見[目前狀態](current-state.md)。

## 整體

```mermaid
flowchart LR
    U1[Customer / Seller] --> F1[Customer + Seller 前端<br/>Next.js]
    U2[Admin] --> F2[Admin 前端<br/>Next.js]
    F1 -->|API| B[後端<br/>FastAPI]
    F2 -->|API| B
    B --> D[(PostgreSQL)]
    B --> G[Google 登入]
    B --> P[付款服務]
```

| 部分 | 負責 | 不負責 |
|---|---|---|
| 前端（Next.js） | 畫面、呼叫 API | 業務規則、直接連資料庫 |
| 後端（FastAPI） | 業務規則、權限、交易一致性 | 畫面 |
| PostgreSQL | 保存所有需要持久化的狀態 | |

瀏覽器只連到 Next.js，`/api/...` 由它原封不動轉給後端，見 [ADR 0016](decisions/0016-api-through-nextjs.md)。

初期部署在一台機器。後端是**模組化單體**：只有一個後端程式，內部再依業務分模組。

## 後端模組

| 模組 | 負責 |
|---|---|
| `identity` | 登入、角色、賣家身分 |
| `catalog` | 商品、庫存 |
| `orders` | 購物車、結帳、出貨、退貨 |
| `payments` | 付款、退款 |
| `audit` | Admin 操作紀錄 |

```mermaid
flowchart TD
    orders --> catalog
    orders --> payments
    orders --> identity
    catalog --> identity
```

箭頭表示「誰呼叫誰」。`audit` 沒有畫出來，需要留下紀錄的模組都可以呼叫它。

- 每張表只屬於一個模組，其他模組透過它的 service 使用。
- 依賴只能單向。結帳、付款成功和退款的流程都由 `orders` 指揮，`payments` 和 `catalog` 不會回頭呼叫它。

理由請看 [ADR 0014](decisions/0014-backend-modules.md)。

## 一個請求怎麼被處理

以賣家修改商品為例：

1. 前端呼叫 API，帶上 Access Token。
2. 後端驗證 token，知道他是誰。
3. 檢查他的角色能不能修改商品（權限）。
4. 檢查商品是不是他的（擁有權）。
5. 執行業務規則，寫入資料庫。

第 3、4 步放在 service 層，所以不管請求來自網頁還是未來的 Agent，都會經過同樣的檢查。詳見 [ADR 0003](decisions/0003-authorization.md)。

## 登入

```mermaid
sequenceDiagram
    participant B as 瀏覽器
    participant A as 後端
    participant G as Google
    participant D as PostgreSQL
    B->>A: 按下登入
    A-->>B: 轉到 Google，並存下 state 和 nonce（cookie）
    B->>G: 使用者同意登入
    G-->>B: 轉回我們的網站，帶著一次性的授權碼
    B->>A: 授權碼和 state
    A->>G: 用授權碼和 Client Secret 換 ID Token
    A->>A: 驗證 ID Token
    A->>D: 找到或建立使用者，存 refresh token 的 hash
    A-->>B: Refresh Token cookie，轉回首頁
    B->>A: 首頁用 cookie 換 Access Token
```

| 保護 | 防止什麼 |
|---|---|
| `state` | 別人把自己的登入結果塞給你 |
| `nonce` | 拿以前的 ID Token 重複使用 |
| PKCE（`code_verifier`） | 授權碼被攔截後，被別人拿去換 token |

## 結帳

```mermaid
sequenceDiagram
    participant F as 前端
    participant B as 後端
    participant D as PostgreSQL
    participant P as 付款服務
    F->>B: 結帳（商品、看到的價格、Idempotency Key）
    rect rgba(128, 128, 128, 0.15)
        Note over B,D: 同一個 transaction
        B->>D: 建立訂單，狀態 pending_payment
        B->>D: 檢查價格和上架狀態
        B->>D: 用條件式 UPDATE 扣庫存
        B->>D: 建立 seller_orders 和商品快照
    end
    B->>P: 建立付款
    P-->>B: 通知付款成功
    rect rgba(128, 128, 128, 0.15)
        Note over B,D: 同一個 transaction
        B->>D: 付款改成 succeeded
        B->>D: 訂單改成 paid
    end
```

圖上是順利付款的情況。重複的結帳請求會在建立訂單時被認出來，直接回傳原本的訂單。重複付款或訂單已取消時，改為建立退款。

Transaction 裡任何一步失敗，全部都會取消。相關決策：

- [0005：結帳與庫存](decisions/0005-checkout-and-stock.md)
- [0007：付款期限與退款](decisions/0007-payment-expiry-and-refunds.md)
- [0008：防止重複下單](decisions/0008-checkout-idempotency.md)
- [0010：先建立訂單，再扣庫存](decisions/0010-insert-order-before-stock.md)
- [0011：付款通知](decisions/0011-payment-notification.md)
- [0012：賣家何時看到訂單](decisions/0012-seller-order-visibility.md)

## 背景程式

以下工作不是由使用者的請求觸發：

- `orders`：取消逾期未付款的訂單，包含 `seller_orders`，並恢復庫存。
- `payments`：處理等待中的退款，失敗時重試。

使用什麼工具執行還沒決定。

## 之後的 AI 功能

Agent 架構還沒設計。目前只有專案一開始就訂下的原則：

- Agent 不直接操作資料庫，要透過 Tool 或 API 使用後端的業務邏輯。
- 業務規則留在後端，不寫進 prompt。
- Workflow 的狀態存在資料庫，不只依靠 LLM 的記憶。
