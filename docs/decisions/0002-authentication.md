# 0002：登入與登入狀態

- 狀態：已決定
- 日期：2026-12-16
- 部分修改：[0018](0018-refresh-token-grace.md)（⚠️ 待確認）調整了「作廢的 token 再出現就視為被偷」

## 決策

1. 使用者用 **Google 登入**（OIDC）。
2. 後端用 `(provider, sub)` 辨識使用者，**不用 email**。
3. 後端驗證 Google 的 ID Token 後，簽發**自己的** Access Token 和 Refresh Token。

| | Access Token | Refresh Token |
|---|---|---|
| 用途 | 呼叫 API 時證明身分 | 換新的 Access Token |
| 效期 | 短，約 15 分鐘 | 長，約 7～30 天（實作時決定） |
| 放在哪裡 | **瀏覽器**的 JS 變數（記憶體） | HttpOnly、Secure、SameSite cookie |
| 後端存嗎 | 不存，只驗證簽章 | 存 hash，所以可以撤銷 |

Refresh Token 每次使用後都換一個新的（rotation）。如果有人拿已作廢的 token 來用，就視為被偷，撤銷該使用者所有的 Refresh Token。

## 背景

這裡有兩件不同的事：

- **你是誰（Authentication）**：交給 Google 處理，我們不用保管密碼。
- **登入後怎麼記住你**：這是我們系統自己的責任。

```mermaid
sequenceDiagram
    participant B as 瀏覽器
    participant G as Google
    participant A as 後端
    B->>G: 登入
    G-->>A: ID Token（內含 sub）
    A->>A: 驗證，用 provider + sub 找到或建立使用者
    A-->>B: Access Token + Refresh Token cookie
    B->>A: 呼叫 API，帶上 Access Token
    B->>A: Access Token 過期時，用 cookie 換新的
```

> 這張圖省略了瀏覽器轉址的細節，只表示誰負責什麼。

不用 email 當識別，是因為 email 可能變更，也可能被回收後給別人使用。

## 考慮過的方案

### A. Server-side Session

- 優點：可以立刻撤銷，JS 讀不到憑證。
- 缺點：每個請求都要查一次 session。前後端在不同網域時，cookie 設定較麻煩。

### B. 短效 Access Token + 可撤銷的 Refresh Token（選擇）

- 優點：一般請求不用查資料庫。之後拆分服務或加入 Agent 時，憑證容易傳遞。Refresh Token 存在 DB，仍然可以撤銷。
- 缺點：已發出的 Access Token 在過期前仍然有效，這個空檔由 [0003](0003-authorization.md) 處理。實作細節較多。

### C. 現成方案（Auth.js、Keycloak、Supabase Auth 等）

- 優點：省時間，由成熟的專案處理安全細節。
- 缺點：學不到原理。Auth.js 會把認證放進 Next.js，違反 [0001](0001-tech-stack.md) 的限制。Keycloak 對單機 MVP 太重。

## 後果

### XSS：惡意 JS 在我們的網頁上執行

HttpOnly 只能讓 JS **讀不到** cookie。惡意 JS 仍然可以直接呼叫換發 token 的 API，瀏覽器會自動帶上 cookie，攻擊者就能趁使用者開著網頁時冒用身分。所以 token 的存放方式只能降低損害，真正的防線是不讓惡意 JS 執行：

- 不使用 `dangerouslySetInnerHTML`。
- 商品描述若支援格式，後端要用白名單過濾。**AI 產生的描述同樣視為不可信的輸入。**
- 設定 CSP，限制網頁能載入的 script。

### CSRF：別的網站偽造請求

瀏覽器會自動帶上 cookie，所以要設定 `SameSite` 和 `Secure`，換發 token 的 API 也只接受 POST。前後端最好放在同一個主網域下。

### 其他

- `user_identities` 獨立成一張表，以後加入其他登入方式時不用改 `users`。
- 登入依賴 Google，Google 登入故障時使用者無法登入。

## 還沒決定

- Agent 代替使用者操作時，要用誰的身分，留到 Phase 3。
- 高風險操作是否要求重新登入或輸入驗證碼。
