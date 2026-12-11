# 第14週期末專題展示：CutTrack Pro v2.0 — 全端營養與高強度訓練追蹤系統

- **班級 / 學號 / 姓名**：資工二 / 11141230 / 宋明輝
- **展示日期**：2026 年 12 月 11 日

## 1. 專題目標與完成項目 (All 4 Phases Completed)
CutTrack Pro 是一套免訂閱、本機優先（Local-First）的全端網頁應用，整合每日熱量赤字、巨量營養素（蛋白質/碳水/脂肪）、日常步數 (NEAT)、晨間體重趨勢，以及 Mike Mentzer / Dorian Yates 風格的 **高強度訓練 (HIT)** 力竭頂組紀錄。

- [x] **Phase 1**：Flask REST API + SQLite3 資料庫 + 暗黑模式互動儀表板
- [x] **Phase 2**：`pytest` 自動化單元與 API 整合測試（涵蓋 CRUD、趨勢統計、CSV 匯出）
- [x] **Phase 3**：**7 天熱量與體重雙軸趨勢圖（原生 SVG，無外部 CDN 相依）** 與 **一鍵匯出 CSV**
- [x] **Phase 4**：`Dockerfile` 容器化設定與內建 Demo 範例資料

## 2. 系統架構與檔案結構
- `14/app.py`：完整 Flask 後端、SQLite3 Schema、RESTful API 與暗黑模式前端儀表板
- `14/test_app.py`：`pytest` 自動化測試套件
- `14/Dockerfile`：Docker 容器部署檔

### API 端點總覽
| Method | Endpoint | 功能說明 |
| :--- | :--- | :--- |
| `GET` | `/api/day?date=YYYY-MM-DD` | 讀取指定日期的飲食、訓練、步數、體重與營養總計 |
| `POST / DELETE` | `/api/meals` | 新增 / 刪除餐點（支援一鍵常吃食物快捷鍵） |
| `POST / DELETE` | `/api/workouts` | 新增 / 刪除 HIT 高強度訓練組數（重量、次數、RPE） |
| `POST` | `/api/metrics` | 更新當日步數與體重 |
| `GET` | `/api/trends` | 取得近 7 天熱量與體重變化趨勢 |
| `GET` | `/api/export/csv` | 匯出所有飲食紀錄為 `.csv` 報表 |

## 3. 快速啟動與驗證指令
1. 安裝套件：`pip install flask pytest`
2. 執行自動化測試：`pytest 14/test_app.py -v`
3. 啟動專題伺服器：`python 14/app.py` 並開啟 `http://127.0.0.1:5000`
4. Docker 建置與執行：`docker build -t cuttrack-pro ./14 && docker run -p 5000:5000 cuttrack-pro`

## 4. 第14週上課展示筆記與心得
透過這學期軟體工程課程的逐步演進，我從單純能跑的原型（第 8 週），進化到補齊規格文件（第 11 週）、自動化測試、趨勢視覺化與容器化打包（第 14 週完整版）。在與 AI 協作開發時，寫出可重複執行的 `pytest` 測試是確保每次迭代不把舊功能改壞的關鍵。
