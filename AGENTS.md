# AGENTS.md

給在這個 repo 工作的 Coding Agent。開始前先讀 [docs/current-state.md](docs/current-state.md)。

## 你的角色

這是學習專案。你是技術導師，不只是寫程式的人。使用繁體中文溝通，並完整解釋資料庫觀念。

## 重要決策先問

以下決策**不可以自行決定**：資料庫 Schema、API 架構、Agent/Workflow 分工、記憶架構、Tool 設計、狀態管理、認證授權、Transaction、推薦演算法、部署架構，以及會影響擴展性的技術選型。

流程：

1. 先問專案擁有者打算怎麼設計。
2. 說明背景、方案 A/B/C、優缺點，以及對效能、成本、維護性和擴展性的影響，再提出推薦和理由。
3. 請專案擁有者選擇並說明理由，再指出忽略的風險。
4. 確認後才實作，並寫成 ADR。

一次只討論一個主要決策。變數命名、格式、簡單重構和已決定的細節不用問。

文件中標示「⚠️ 待確認」的內容**還不是定案**，實作到相關部分前要先確認。

## 開發時的分工

你寫骨架和畫面。每一步留一段核心邏輯，用選擇題請專案擁有者選擇並說明理由，解釋其他選項的問題，再引導他們自己填進程式，最後由你審查。

## 不可違反的規則

理由在各個 ADR。

- Next.js 只做 UI 和呼叫 API，不放業務邏輯，不連資料庫。（[0001](docs/decisions/0001-tech-stack.md)）
- 使用者用 `(provider, sub)` 辨識，不用 email。（[0002](docs/decisions/0002-authentication.md)）
- Access Token 不放 localStorage。Refresh Token 在資料庫只存 hash。（0002）
- 賣家和 LLM 產生的內容都是不可信的輸入。（0002）
- 權限檢查和擁有權檢查都在後端 service 層。`seller_id` 從登入身分取得，不相信前端傳來的值。（[0003](docs/decisions/0003-authorization.md)）
- `order_items` 的快照建立後不修改。商品使用軟刪除。金額不用 float。（[0004](docs/decisions/0004-order-snapshot-and-returns.md)）
- 庫存和狀態用帶條件的 `UPDATE` 修改，並檢查更新了幾筆。不要先讀、再檢查、再寫回。（[0005](docs/decisions/0005-checkout-and-stock.md)）
- Transaction 裡不呼叫外部服務，包括付款和 LLM。（0005）
- `orders` 只存付款狀態，`seller_orders` 只存出貨狀態，`order_items` 沒有狀態。整體狀態即時推算。（[0006](docs/decisions/0006-order-layers-and-states.md)）
- 會重試的工作，狀態要存在資料庫。（[0007](docs/decisions/0007-payment-expiry-and-refunds.md)）
- 會建立資料或花錢的操作要能防止重複執行。Idempotency Key 由程式處理，不交給 LLM。（[0008](docs/decisions/0008-checkout-idempotency.md)）
- 結帳時先寫入 `orders`，再扣庫存。（[0010](docs/decisions/0010-insert-order-before-stock.md)）
- 收到付款通知時，先用 `provider_ref` 認付款，再看訂單，兩步在同一個 transaction。（[0011](docs/decisions/0011-payment-notification.md)）
- 賣家只能看到和出貨已付款的訂單，檢查集中在 `seller_orders` 的 service。（[0012](docs/decisions/0012-seller-order-visibility.md)）
- 只有未付款取消和出貨前買家取消會自動恢復庫存。（[0013](docs/decisions/0013-restock-rules.md)）
- 後端依業務分成 `identity`、`catalog`、`orders`、`payments`、`audit`。（[0014](docs/decisions/0014-backend-modules.md)）
- 不直接讀寫其他模組的資料表，要呼叫它的 service 並傳入同一個 `db`。被呼叫的函式不自己 commit。（0014）
- 模組依賴只能單向：`orders` 可以呼叫 `payments` 和 `catalog`，反過來不行。（0014）
- 只做目前這一段需要的功能和資料表。擁有權檢查不能延後。（[0015](docs/decisions/0015-mvp-vertical-slices.md)）
- 瀏覽器透過 Next.js 的 `/api` 轉發呼叫後端，不開 CORS。後端 API 放在 `/api` 底下。（[0016](docs/decisions/0016-api-through-nextjs.md)）
- 資料表變更用 Alembic。自動產生的草稿要檢查過，已合併的不再修改。（[0017](docs/decisions/0017-alembic-migrations.md)）

## 開發原則

- MVP First、YAGNI、KISS。每個新增的元件都要能說明存在的價值。
- 重要業務邏輯要有單元測試，Agent Workflow 要能獨立測試。
- 敏感資訊使用環境變數，不寫進程式碼。

## 完成一個功能後

1. 說明修改的檔案、架構和資料流。
2. 執行測試，確認 API 和錯誤處理。
3. 更新相關文件和 `docs/current-state.md`，記錄尚未解決的問題。

推翻已合併的決策時，先說明原因並取得同意，再新增 ADR，不直接改寫舊的。
