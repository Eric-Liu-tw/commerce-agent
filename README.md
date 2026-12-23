# commerce-agent

一個具備 AI 功能的電商平台，也是學習系統設計的專案。使用者分成三種角色：

- **Customer**：瀏覽商品、下單、退貨
- **Seller**：管理自己的商品和訂單
- **Admin**：管理平台、審查商品

目標是從單機的模組化單體（Modular Monolith）開始，完成電商核心功能，再逐步加入推薦系統、AI Agent 和容器化部署。

## 目前狀態

**Phase 1 第 1 段進行中，正在加入 Google 登入。** 網頁會顯示登入狀態，以及後端和資料庫的連線狀態，啟動方式見[在自己的電腦上啟動](#在自己的電腦上啟動)。

技術棧使用 Next.js、FastAPI 和 PostgreSQL。第 1 段的目標是從登入、上架商品、購買到出貨都能操作。進度與還沒決定的事情，請看 [docs/current-state.md](docs/current-state.md)。

## 文件

建議依照這個順序閱讀：

1. [系統架構](docs/architecture.md)：系統有哪些部分，各自負責什麼
2. [資料庫設計](docs/database.md)：有哪些資料表，彼此如何關聯
3. [架構決策紀錄](docs/decisions/README.md)：每個決定的理由和代價
4. [目前狀態](docs/current-state.md)：進度和還沒決定的事項
5. [開發規劃](docs/roadmap.md)：接下來的階段

[AGENTS.md](AGENTS.md) 是給 Coding Agent 的開發規範。

API、Agent、Workflow 和推薦系統的文件還沒建立，等開始設計時再寫。

## 在自己的電腦上啟動

需要 Docker（含 Compose）、[uv](https://docs.astral.sh/uv/getting-started/installation/) 和 Node.js 20.9 以上。

**1. 資料庫**，在專案根目錄執行：

```bash
docker compose up -d --wait
```

**2. 後端**，開第二個終端機：

```bash
cd backend
cp .env.example .env   # 第一次才需要，再依照下面的說明填入密鑰
uv sync
uv run alembic upgrade head   # 建立或更新資料表
uv run uvicorn app.main:app --reload
```

`.env` 需要 Google 的 Client ID 等密鑰，取得方式見[設定 Google 登入](docs/google-login-setup.md)。

API 文件在 <http://127.0.0.1:8000/docs>。

**3. 前端**，開第三個終端機：

```bash
cd web
npm ci
npm run dev
```

打開 <http://localhost:3000>，會看到後端和資料庫的連線狀態。

執行後端測試（需要先啟動資料庫。測試使用另一個資料庫 `commerce_test`，不會動到開發資料）：

```bash
cd backend
uv run pytest
```

停止資料庫用 `docker compose down`，資料會保留。加上 `-v` 會**連資料一起刪除**。

如果 5432 port 已經被占用，把 `compose.yaml` 的 `127.0.0.1:5432:5432` 改成 `127.0.0.1:5433:5432`，並把 `backend/.env` 的 `5432` 改成 `5433`。

| 資料夾 | 內容 |
|---|---|
| `backend/` | FastAPI 後端 |
| `web/` | Customer 和 Seller 的 Next.js 前端 |
