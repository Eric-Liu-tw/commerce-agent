# commerce-agent

一個具備 AI 功能的電商平台，也是學習系統設計的專案。使用者分成三種角色：

- **Customer**：瀏覽商品、下單、退貨
- **Seller**：管理自己的商品和訂單
- **Admin**：管理平台、審查商品

目標是從單機的模組化單體（Modular Monolith）開始，完成電商核心功能，再逐步加入推薦系統、AI Agent 和容器化部署。

## 目前狀態

**Phase 0（系統設計）的決策已完成。還沒有程式碼，所以沒有啟動方式。**

技術棧使用 Next.js、FastAPI 和 PostgreSQL。下一步是做出第 1 段：從登入、上架商品、購買到出貨。進度與還沒決定的事情，請看 [docs/current-state.md](docs/current-state.md)。

## 文件

建議依照這個順序閱讀：

1. [系統架構](docs/architecture.md)：系統有哪些部分，各自負責什麼
2. [資料庫設計](docs/database.md)：有哪些資料表，彼此如何關聯
3. [架構決策紀錄](docs/decisions/README.md)：每個決定的理由和代價
4. [目前狀態](docs/current-state.md)：進度和還沒決定的事項
5. [開發規劃](docs/roadmap.md)：接下來的階段

[AGENTS.md](AGENTS.md) 是給 Coding Agent 的開發規範。

API、Agent、Workflow 和推薦系統的文件還沒建立，等開始設計時再寫。
