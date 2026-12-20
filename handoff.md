# Project Handoff — TimeFold

## Project Identity

- Project Name: TimeFold
- GitHub Repository: timefold
- Tagline: Don't fast-forward time. Fold it.
- Description:
  Turn videos into interactive, searchable, and temporally
  reimagined scenes with AI Agent Skills.

## Background

本專案基於我在 2015 年完成的碩士論文：

「基於三維空間軌跡投影分群及物件分類之視訊濃縮技術」

Based on 3D Trajectory Projection Object Grouping
and Classification for Video Synopsis

原始程式碼已遺失，目前僅保留論文 PDF，
存放於本專案docs/。

## Project Vision

TimeFold 不只是一個視訊濃縮工具，
而是一套讓 AI 能夠理解、分解及重新組織影片時間的能力。

不侷限於傳統監控影像的應用，
也可以用於街景、交通、自然觀察、寵物、
運動紀錄及其他具有探索性或娛樂性的場景。

專案以開源、實驗及探索為目的，
不追求商業化，也不需要刻意尋找市場。

## Core Philosophy

本專案受到 IKEA The Prompted Catalogue 的設計思想啟發：

不要求使用者進入作者所建立的 AI 平台，
而是將專業知識帶入使用者既有的 AI 環境。

TimeFold 提供的是知識、演算法及操作方法，
使用者則提供自己的 AI Agent、影片及運算資源。

最終交付物是一套 Agent Skills Set，
而非具有固定技術架構的傳統應用程式。

Skills 應描述：

- 專業知識與演算法。
- 資料語義與資料契約。
- 處理流程及約束條件。
- 預期行為與驗收標準。

技術選擇分為兩個階段：

- 討論期：作者與 AI 一起比較並決定演算法及技術，
  不預先限制程式語言、AI 模型、資料庫、儲存格式或 UI Framework。
- 定案後（handoff 完成時）：演算法與關鍵技術選擇固定寫入 Skills。
  安裝者的 Agent 依規格執行，不自行替換。

依規格當場寫程式，是作者與 AI 在開發期的工作方式；
一旦定案，實作就固定下來，隨 Skills 一起發布（參考實作 + 驗證腳本），
安裝者的 Agent 負責安裝環境、執行、驗證與處理錯誤，不每次重寫程式。
否則上線後變數太大，無法穩定重現。（2026-12-20 Phase 3 修正）

## Expected User Experience

使用者只需要提供本機影片的路徑，例如：

"Use TimeFold to explore ~/Movies/street.mp4"

Agent 自主完成：

1. 確認執行環境。
2. 分析影片。
3. 擷取前景物件及建立物件串列。
4. 建立可獨立存取的物件資料。
5. 執行視訊濃縮及時域排列。
6. 生成本機互動式 Dashboard。
7. 啟動服務並開啟操作介面。

使用者後續可直接操作 Dashboard，
不需要每次調整都透過 Prompt。

## Expected Capabilities

- 影片背景與前景物件分離。
- 物件串列建立與分群。
- 基於原始論文的時域排列演算法。
- 即時調整濃縮比例及排列規則。
- 物件資料的獨立儲存及隨機存取。
- 物件特性篩選及互動操作。
- 從濃縮結果回溯原始影片。
- 在本機生成並啟動互動式 Dashboard。

## Data Philosophy

影片不應只是由連續 Frame 組成的單一檔案，
而可以被轉換成具有獨立資訊的物件資料集合。

最終產物不應只是一段濃縮後的 MP4，
而應包含一份可重複利用、查詢及動態呈現的資料資產。

資料內容可能包括：

- 背景影像。
- 物件彩色影像及遮罩。
- 物件串列及分群關係。
- 空間座標及軌跡。
- 原始時間及濃縮時間。
- 物件特性。
- 時域排列資訊。

不強制使用資料庫。

應根據資料特性、讀取方式、效能及可移植性，
討論並決定適當的儲存架構。

原始論文的實作曾採用二進位影像儲存，
搭配起始及結束位置進行隨機存取。

此資訊可作為設計參考，但不代表必須沿用。

## Source of Truth

演算法以「原始論文 + 作者確認」為準。

原始論文提供系統邏輯與演算法的起點；
論文中的數學式為研究所時期所寫，考證較薄弱，
只作為討論起點，不視為定論。
演算法細節由作者與 AI 一問一答確認後定案。

作者的補充說明用於還原論文未記載的工程決策，
以及修正論文中不嚴謹之處。

特別注意以下原始研究內容：

- 3D Trajectory Projection Object Grouping
- Minimum Overlap (MO)
- Global Temporal Shifting (GTS)
- Attributes Search

應區分：

1. 原始論文已明確定義的內容。
2. 作者補充的實作經驗。
3. 可由現代技術替代的周邊處理。
4. 尚未確認的設計決策。

避免將 AI 的推測誤認為原始研究內容。

## Workflow

### Phase 1 — Document Extraction（已完成）

以 poppler 將論文逐頁抽成文字與頁面影像，建立頁碼對照與問題清單。
不還原數學式排版：演算法改由作者確認定案（見 Source of Truth）。

### Phase 2 — Research Understanding（已完成，2026-12-20）

1. 閱讀全文，整理系統流程、演算法、資料結構與實驗指標。
2. 區分原始研究貢獻與可由現代技術替代的部分。
3. 把論文沒寫清楚、可能有誤，或需要現代化的地方列為問題（`issues.md` C 節）。
4. 與作者一問一答逐一確認；關鍵決定寫成 ADR（`docs/adr/`）。
5. 不自行假設或修改原始演算法。

### Phase 3 — Design Discussion（下一步）

使用 Matt Pocock Skills（https://github.com/mattpocock/skills）：
以 `/grill-with-docs` 與作者討論，過程中同步更新 `GLOSSARY.md` 與 `docs/adr/`。

討論範圍包括：

- Skills 的責任及拆分粒度。
- 物件資料模型及儲存方式。
- 資料契約及持久化策略。
- 演算法的執行流程。
- 互動式 Dashboard 的行為。
- Agent 自主決策的範圍。
- 驗收標準及測試方法。
- MVP 的範圍與限制。

在規格尚未達成共識前，不急於實作。

### Phase 4 — Planning and Issues

使用 Matt Pocock Skills 中適合的工作流程：

1. 將討論結果整理成專案規格。
2. 定義 MVP 及 Milestones。
3. 將工作拆分成可獨立驗證的 Issues。
4. 確認依賴關係及驗收條件。
5. 與作者確認後，建立 GitHub Issues。

### Phase 5 — Skills Development

根據已確認的規格建立 Skills Set。
開發期使用 pstack（https://github.com/cursor/plugins/tree/main/pstack），
以 `/pstack:poteto-mode` 進行實作與驗證。

使用實際影片驗證 Agent 是否能夠僅依據 Skills，
自主完成影片分析、物件資料生成、
視訊濃縮及互動式 Dashboard 的建立。

以 Skills 是否能穩定傳遞知識、
引導 Agent 以附帶的實作產出符合規格的結果為準。

### Phase 6 — Open Source

整理適合公開的：

- README
- Skills Set
- Reference Documents
- Data Contracts
- Usage Examples
- Demonstration Videos
- License

確認論文、素材及相關研究資產的公開授權。

README 應優先展示使用方式及實際成果，
而非要求使用者理解底層技術。

## Constraints

- Local-first.
- Agent-agnostic.
- 討論期不預設技術；定案後，演算法與關鍵技術選擇固定寫入 Skills，
  安裝者的 Agent 依規格執行，不自行替換。
- 不依賴專案作者提供的雲端運算服務。
- 不以商業化或大型監控系統為目標。
- 優先保持簡單、可移植及可探索性。
- 避免不必要的固定技術架構。
- 尊重原始研究，避免 AI 自行補造研究內容。

## Definition of Done（最終目標）

作者在其他機器上，或其他人在自己的機器上，
能以安裝的方式取得 TimeFold Skills，並成功執行 demo。

因此需要滿足：

1. 一行安裝：以 Agent Skills 格式發布（每個 skill 是一個含 `SKILL.md` 的資料夾），
   可透過例如 Claude Code 的 `/plugin marketplace add leo-hsieh26/timefold` 安裝。
   repo 結構（例如 `skills/` 與 plugin 設定檔）應在 Phase 4 定案。
2. 不依賴論文 PDF：PDF 不在 repo 中。
   從論文整理出的演算法、數學式及資料結構，
   須濃縮成 Skills 內附的參考文件，並保留原文頁碼作為出處。
   原始素材為 `docs/thesis/`（本機、不納入 git）；
   公開的是抽象化後的內容（ADR、GLOSSARY、Skills 參考文件）。
   引用論文內容涉及學校論文授權，須在 Phase 6 前確認。
3. 穩定重現：Skills 須包含環境檢查（例如 Python、ffmpeg）、
   明確的資料契約，以及 Agent 可自行判斷成敗的驗收標準。
4. 公開 demo 影片：使用可以開放授權釋出的影片，
   並附預期結果（例如物件數量、濃縮後長度）供比對。
5. 最低硬體：僅有 CPU 的一般筆電須能跑完 demo，GPU 只作為加速選項。
6. 驗收方式：在乾淨的環境（另一台機器、全新帳號或容器）實測，
   最好再加上另一種 Agent。
   只依靠 Skills，從安裝一路完成到 Dashboard 開啟，才算完成。
   此為 Phase 5 的正式驗收標準。

## Current Status（2026-12-20）

### 溝通

- 一律使用繁體中文回覆。技術名詞與程式識別字維持原文。
- CLAUDE.md 已建立：記錄 Agent skills 設定；Phase 2–3 期間另有「開始工作前先讀」暫時規則，下個階段刪除。

### Repository 與公開範圍

- GitHub: https://github.com/leo-hsieh26/timefold （公開）
- 不納入 git：論文 PDF（`docs/*.pdf`）與原始抽取結果（`docs/thesis/`）。
- 只有抽象化後的內容上 GitHub：`docs/adr/`、`GLOSSARY.md`、Skills 等。
- 論文與引用內容的公開授權留待 Phase 6 確認。

### 本機素材（`docs/thesis/`，不納入 git）

```
docs/thesis/
  pages/p001.md …     # 逐頁原文（pdftotext -layout），標註 PDF 頁與印刷頁
  page-images/        # 逐頁影像（110 dpi），供看圖解讀
  page-map.md         # PDF 頁 ↔ 印刷頁 ↔ 章節 ↔ 演算法／數學式／表／圖
  knowledge/overview.md  # 論文理解初稿（標註〔論文〕〔AI 解讀〕〔待確認〕）
  issues.md           # A 抽取限制、B 論文不一致、C 待作者說明（C1–C19，全部已定案）
```

作者提供的 2015 年實作輸出（本機，不納入 git，已列入 `.gitignore`）：

```
orignail_video/       # 4 個場景的原始影片前 30 秒（Dusky、Sidewalk、Square、Two-way）
proposed/             # 2015 年實作的濃縮結果（3 段 τ0，1 段滑桿 50%）
```

分析結果見 `knowledge/overview.md` §6。

頁碼規則：正文印刷頁 = PDF 頁 − 13。

### 工具

- 前期（Phase 2–4）：mattpocock/skills，主要使用 `/grill-with-docs`。
- 開發期（Phase 5）：pstack，主要使用 `/pstack:poteto-mode`。

### Phase 2 成果

C1–C19 全部定案，關鍵決定寫成 ADR，術語整理在 `GLOSSARY.md`：

| ADR | 內容 | 和論文的關係 |
|---|---|---|
| 0001 | MO：依原始開始時間逐一放置，bbox 重疊，最早的最小值 | 照論文，修正虛擬碼筆誤 |
| 0002 | GTS：所有 Tube 共用疏密比例 k，滑桿代表疏密 | 偏離論文的每 Tube 權重 W；已知問題待 Phase 5 實測 |
| 0003 | 透明化貼合用遮罩重疊數當分母 | 修正論文 bbox 分母造成的矩形痕跡 |
| 0004 | 前景用混合做法（背景濾除 + 實例分割）；保留多背景 | 取代 MCB |
| 0005 | Tube 由多目標追蹤組成，不確定時才合併；不保留 TG | 取代軌跡投影分群（核心貢獻之一） |
| 0006 | 資料資產：拼貼圖 + JSON，放在影片旁邊，瀏覽器即時合成 | 延續 bin 檔 + offset 的概念 |
| 0007 | Attributes：11 個基本色名、新增類別；點擊回溯原始影片 | 顏色偏離論文；類別為新增 |

### 留到 Phase 3 討論（與 Definition of Done 有關）

1. 至少要支援並實測哪些 Agent：只支援 Claude Code，
   或 Codex、Gemini CLI 等也要實測。
2. ~~實際程式碼~~：已定案（D3）——規格 + 參考實作 + 驗證腳本。
3. 程式語言與套件是否一併固定（例如 Python + OpenCV + ffmpeg）。
4. Demo 影片：是否有作者自行拍攝、可以公開的影片。

### 留到 Phase 3 的技術選擇（ADR 中標明延後）

- 背景濾除方法、實例分割模型（含授權，例如 Ultralytics 為 AGPL-3.0）、多目標追蹤器（ADR 0004、0005）。
- 拼貼圖的圖檔格式，建議 WebP（ADR 0006）。

### 留到 Phase 4 的細節

- 資料契約的檔名與欄位（ADR 0006）。
- 大小的定義（bbox 或遮罩面積）、方向角度的定義（ADR 0007）。

### 留到 Phase 5 實測

- 各項門檻值：背景時段切換、追蹤斷開接回／交纏／碎片、顏色分類（以標記樣本驗收）。
- ADR 0002 已知問題：k = 0 時開頭擁擠，用廣場場景比較兩種方案後定案。

### Next Action

1. 進入 Phase 3：以 `/grill-with-docs` 討論 Workflow 中 Phase 3 的範圍，
   以及上面「留到 Phase 3」的兩組問題。

## Project Motto

Don't fast-forward time. Fold it.