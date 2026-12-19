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

Agent 可以根據執行環境自行選擇技術，
並生成所需的臨時程式碼。

不預先限制程式語言、AI 模型、
資料庫、儲存格式或 UI Framework。

程式碼可以是執行過程中的產物，
而不一定是專案的主要維護資產。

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

原始論文是演算法的主要依據。

作者的補充說明用於還原論文未記載的工程決策。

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

### Phase 1 — Document Extraction

1. 確認資料夾中的原始論文 PDF。
2. 調查 GitHub 上具有一定使用量及維護活躍度的
   PDF 解析工具或相關 Agent Skills。
3. 比較其對中文論文、數學公式、表格、
   虛擬碼及流程圖的處理能力。
4. 推薦合適的工具，與作者確認後進行解析。
5. 將論文轉換為適合 Agent 閱讀的結構化知識，
   保留原始頁碼及圖表對應關係。
6. 標記解析錯誤、不確定內容及缺失資訊。

### Phase 2 — Research Understanding

1. 閱讀並理解完整論文。
2. 整理演算法、資料結構、系統架構及實驗結果。
3. 區分原始研究貢獻與可由現代技術替代的部分。
4. 識別論文中未明確記載的實作細節。
5. 不自行假設或修改原始演算法。

### Phase 3 — Design Discussion

調查並使用 Matt Pocock 的 Agent Skills，
透過 grill-me 或其他適合的 Skills 與作者進行討論。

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

使用實際影片驗證 Agent 是否能夠僅依據 Skills，
自主完成影片分析、物件資料生成、
視訊濃縮及互動式 Dashboard 的建立。

不以固定程式碼的多寡衡量成果，
而以 Skills 是否能穩定傳遞知識、
引導 Agent 產出符合規格的結果為準。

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
- Technology-agnostic.
- 不依賴專案作者提供的雲端運算服務。
- 不以商業化或大型監控系統為目標。
- 優先保持簡單、可移植及可探索性。
- 避免不必要的固定技術架構。
- 尊重原始研究，避免 AI 自行補造研究內容。

## First Action

目前只執行 Phase 1。

請先確認原始論文 PDF，
推薦適合解析本論文的 GitHub 開源工具或 Skills，
說明推薦理由及取捨，與我確認後再開始解析。

不要直接進入產品實作。

## Project Motto

Don't fast-forward time. Fold it.