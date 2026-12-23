# 設定 Google 登入

每個人在自己的電腦開發時，都要做一次。完成後會得到兩個值：

| 名稱 | 是什麼 | 能公開嗎 |
|---|---|---|
| Client ID | 我們網站在 Google 的編號 | 可以，它會出現在登入網址裡 |
| Client Secret | 證明「我真的是這個網站」的密碼 | **不行**。只能放在 `backend/.env` |

Google 的畫面可能改版，按鈕名稱以實際看到的為準。

## 1. 建立專案

打開 [Google Cloud Console](https://console.cloud.google.com/projectcreate)，建立一個專案，名稱例如 `commerce-agent`。只用登入功能不需要綁信用卡。

## 2. 填寫 App 資料

打開 [Google Auth Platform](https://console.cloud.google.com/auth/overview)，確認上方選到剛才的專案，按 **Get started**：

1. **App information**：App 名稱填 `commerce-agent`，支援信箱選自己的。
2. **Audience**：選 **External**，任何 Google 帳號都可以登入。
3. **Contact information**：填自己的信箱。
4. 同意條款，完成建立。

接著到 [Audience](https://console.cloud.google.com/auth/audience)，在 **Test users** 加入你要用來登入的 Google 帳號。App 還在測試狀態時，只開放給這些帳號。

## 3. 建立 OAuth Client

打開 [Clients](https://console.cloud.google.com/auth/clients)，按 **Create client**：

1. **Application type** 選 **Web application**，名稱填 `local`。
2. **Authorized JavaScript origins** 留空。
3. **Authorized redirect URIs** 加入下面這行，一個字都不能差：

   ```text
   http://localhost:3000/api/auth/google/callback
   ```

4. 按 **Create**。

Redirect URI 是登入後 Google 把瀏覽器送回來的地方。Google 只會送到清單上的網址，所以別人無法把登入結果導到自己的網站。

**Client Secret 只會完整顯示這一次**，先不要關掉視窗。弄丟的話可以再產生一個新的。

## 4. 填進 `backend/.env`

先產生簽 token 用的密鑰：

```bash
openssl rand -hex 32
```

這會產生一串 64 個字元的亂數。用編輯器打開 `backend/.env`，加入這幾行：

```text
PUBLIC_URL=http://localhost:3000
GOOGLE_CLIENT_ID=剛才的 Client ID
GOOGLE_CLIENT_SECRET=剛才的 Client Secret
JWT_SECRET=剛才產生的亂數
```

`backend/.env` 已經列在 `.gitignore`，不會被 commit。**不要把 Client Secret 或 `JWT_SECRET` 貼到聊天、Issue 或截圖裡。**

## 常見問題

| 看到什麼 | 原因 |
|---|---|
| `redirect_uri_mismatch` | Google 裡填的 Redirect URI 和上面不同，常見的是多了 `/` 或寫成 `https` |
| `access_denied`，說 App 還在測試 | 這個帳號沒有加到 Test users |
| 後端啟動時出現 `google_client_id` 或 `jwt_secret` 的錯誤 | `backend/.env` 少填了值 |
| 登入後又回到「登入失敗」 | 確認網址列是 `localhost:3000`，不是 `127.0.0.1:3000`。對瀏覽器來說這是兩個網站，cookie 不共用 |
