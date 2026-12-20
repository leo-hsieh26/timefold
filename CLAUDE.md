# CLAUDE.md

## 開始工作前先讀（Phase 2–3 暫時規則）

每次開新對話，先把下面三份文件完整讀完，再開始工作：

1. `handoff.md`：專案目標、Source of Truth、Workflow、限制與目前狀態。
2. `docs/thesis/issues.md`：抽取限制（A）、論文不一致（B）、作者說明（C1–C19，已定案）、Phase 3 設計決定（D）、原型回饋（E）。
3. `docs/thesis/knowledge/overview.md`：論文理解初稿，標有〔論文〕〔AI 解讀〕〔待確認〕。

`docs/thesis/` 只存在本機，不納入 git。

`prototype/` 是驗證概念的原型，不是參考實作；執行方式見 `handoff.md`「Phase 3 成果」與「前景比較實驗」。
樣本影片、產生的資料資產與含影片畫面的截圖都不可公開（已列入 `.gitignore`）。

## Agent skills

### Issue tracker

Issues live in GitHub Issues for `leo-hsieh26/timefold` (public repo), managed with the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

Uses the five default labels: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.
