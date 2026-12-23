# 0017：用 Alembic 管理資料表變更

- 狀態：已決定
- 日期：2026-12-23

## 決策

每次改變資料表，都用 Alembic 產生一份 Migration，放在 `backend/migrations/versions/`。

```bash
uv run alembic revision --autogenerate --rev-id 0002 -m "add products"  # 產生草稿
uv run alembic upgrade head                                            # 執行還沒做過的
```

## 背景

開發電腦、測試環境和正式主機的資料表要一致，而且修改時不能弄丟已有的資料。Migration 是一步一步的變更紀錄，資料庫會記住自己做到第幾步（存在 `alembic_version` 表）。

## 考慮過的方案

### A. Alembic（選擇）

- 優點：會比對 Python 的定義和實際的資料庫，自動產生草稿。
- 缺點：草稿不一定正確。例如欄位改名會變成「刪掉舊的、新增一個」，資料會不見。

### B. 自己寫 SQL 檔

- 優點：最能練 SQL，執行什麼一清二楚。
- 缺點：同一張表要在 Python 和 SQL 各寫一次，也要自己記錄做到第幾步。

### C. 啟動時自動建表（`create_all`）

- 優點：一行就好。
- 缺點：不會修改已經存在的表，之後加欄位要刪表重建。

## 後果

- **每份草稿都要看過才能執行。**
- 已經合併的 Migration 不再修改，要改就新增一份。
- 新增模組時，要在 `migrations/env.py` 匯入它的 `models`，Alembic 才看得到。
- 測試會用真正的 Migration 建立 `commerce_test` 資料庫，所以 Migration 本身也被測到。
