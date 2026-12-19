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

程式碼可以是執行過程中的產物，
而不一定是專案的主要維護資產。
是否在 repo 附上參考實作或驗證腳本，留待 Phase 3 討論。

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
   `docs/thesis/knowledge/` 是這些參考文件的原始素材。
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

## First Action

目前只執行 Phase 1。

請先確認原始論文 PDF，
推薦適合解析本論文的 GitHub 開源工具或 Skills，
說明推薦理由及取捨，與我確認後再開始解析。

不要直接進入產品實作。

## Current Status（2026-12-20）

### 溝通

- 一律使用繁體中文回覆。技術名詞與程式識別字維持原文。
- CLAUDE.md 等討論完成後再製作。

### Repository

- GitHub: https://github.com/leo-hsieh26/timefold （公開）
- 論文 PDF 列入 `.gitignore`，不納入版本控制。
  需自行將 PDF 放到 `docs/` 才能進行 Phase 1。
- 論文 PDF 的公開授權留待 Phase 6 確認。

### Phase 1 — PDF 檢查結果

檔案：`docs/基於三維空間軌跡投影分群及物件分類之視訊濃縮技術.pdf`

- Word 2013 直接輸出，Tagged PDF，共 106 頁，非掃描檔，不需要 OCR。
- 中文內文（標楷體、新細明體）帶有 Unicode，可正確抽出。
- 數學式為 Word 方程式（Cambria Math）：符號可抽出，
  但分數、Σ 上下限、下標的排版會亂掉（例：式 3.10）。
- 虛擬碼（演算法 3-x）為文字，可抽出，但縮排與下標需整理。
- 約 330 張嵌入圖片；流程圖與示意圖的內容須看圖解讀。
- 頁碼有偏移：論文印刷第 59 頁 = PDF 第 72 頁，需建立對照表。
- 誌謝日期為「2014/7/30」，封面為「民國 104 年（2015）7 月 30 日」。
  依原文記錄，標記為待確認。

### Phase 1 — 推薦方案（待作者確認）

混合式三層架構：

1. 原文層：poppler（`pdftotext`、`pdfimages`、`pdftoppm`，本機已安裝）。
   逐頁原文，不經 AI 模型，作為「論文明確記載內容」的依據。
2. 結構層：MinerU。擅長中文學術文件、數學式（轉 LaTeX）與表格，
   並保留每個區塊的頁碼。取捨：模型數 GB；AGPL，但只使用轉換結果。
3. 驗證層：核心數學式與演算法（MO、GTS、三維軌跡投影分群、
   Attributes Search）逐一與頁面影像比對。
   AI 看圖解讀的內容標註「AI 解讀」。

備案：Docling（MIT、較輕量）。
不採用：Marker（中文與數學式佐證較少、GPL 與權重限制）、
Anthropic `pdf` skill（通用抽取，數學式與結構較弱）、
只用 poppler（過度依賴 AI 解讀）。

尚未找到針對中文論文數學式的獨立評測，
因此先在數學式較多的 PDF 第 72–76 頁試跑，比對後再處理全文。

### 預期產出

```
docs/thesis/
  pages/p001.md …        # 原文層（PDF 頁碼＋論文印刷頁碼）
  structured/            # MinerU 輸出（Markdown + LaTeX + content_list.json）
  figures/               # 圖片（依圖號與頁碼命名）
  knowledge/             # 依章節整理（Phase 2 使用）
  page-map.md            # PDF 頁 ↔ 印刷頁 ↔ 章節 ↔ 圖表
  issues.md              # 解析錯誤、不確定內容、缺失資訊（主要給作者審閱）
```

另外會產出：

- 整合版論文 Markdown：數學式可正常顯示、圖片放回原位、每段附原文頁碼。
  此檔為唯一的正本，討論後的修正都寫回這裡。
- 整合版論文 HTML：由 Markdown 產生。
  - KaTeX 打包進檔案，離線可用。
  - 依來源區分內容：論文原文、作者補充、AI 解讀、待確認。
  - 附章節目錄；可選擇點頁碼顯示原始 PDF 頁面影像。

### 時間預估（Apple M2、16 GB）

- MinerU 安裝與模型下載：15–40 分鐘。
- 試跑第 72–76 頁：5–10 分鐘。
- MinerU 處理全文：約 10–30 分鐘。
- 整理與驗證（以第 3 章為主）：約 3–4 小時。
- HTML 版：再加 30–60 分鐘。
- 作者審閱 `issues.md` 的時間另計，視待確認項目多寡而定。

### 待作者決定

1. 工具組合：採用混合方案（poppler＋MinerU＋頁面影像比對），
   或改用 Docling，或只用 poppler。
2. MinerU 安裝位置：專案內 `.venv`（不納入 git）或專案外。
3. 輸出結構：`docs/thesis/` 的結構是否可行。
4. HTML 交付方式：本機檔案（`docs/thesis/thesis.html`）、
   私人網頁連結，或兩者都要。
5. 是否需要原始 PDF 頁面與抽取結果左右並排的 HTML 對照頁。

以下與 Definition of Done 有關，可留到 Phase 3 討論：

6. 至少要支援並實測哪些 Agent：只支援 Claude Code，
   或 Codex、Gemini CLI 等也要實測。
7. 實際程式碼：只附規格，每次由 Agent 依規格產生；
   或附參考實作或驗證腳本（例如檢查輸出是否符合資料契約）。
8. 程式語言與套件是否一併固定（例如 Python + OpenCV + ffmpeg）。
9. Demo 影片：是否有作者自行拍攝、可以公開的影片。

### Next Action

取得作者確認後，安裝 MinerU，並試跑 PDF 第 72–76 頁。

## Project Motto

Don't fast-forward time. Fold it.