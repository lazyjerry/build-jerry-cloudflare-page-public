# Jerry UI 元件索引

版本：2.1.0

引用元件時寫編號，例如「卡片用 C2、結果區用 F6」。編號固定不重用；元件移除時標「停用」，不讓別的元件接手同一個編號。

## 套用邊界

- **適用**：用 `build-jerry-cloudflare-page` 建立或修改的頁面：瀏覽器內運算的工具頁、App 介紹頁、使用教學、隱私權政策。
- **不適用**：已有自己設計系統的專案、後台管理介面、需要深色主題的頁面。

## 檔案

| 檔案 | 內容 | 用法 |
|---|---|---|
| [jerry-ui.css](jerry-ui.css) | token 與全部元件樣式 | 整檔複製，不在專案內修改 |
| [jerry-ui.js](jerry-ui.js) | 對話框、分頁切換、數字增減器、`JerryUI.setResult()`／`setStatus()`／`setMeter()` | 整檔複製，`defer` 載入 |
| [snippets.html](snippets.html) | 每個元件的 HTML 規格：結構、欄位（slot）、示範值，是元件結構的唯一來源 | 不直接複製；用 `jerry-ui.py snippet` 產生 |
| [components.html](components.html) | 元件總表：每個規格以示範值產生，可直接用瀏覽器開來目視 | `jerry-ui.py build` 產生，不手改 |
| [page-tool.html](page-tool.html) | P1 工具頁骨架 | `jerry-ui.py init <目錄> --page tool` |
| [page-intro.html](page-intro.html) | P2 介紹頁骨架 | `jerry-ui.py init <目錄> --page intro` |

腳本：

- [../scripts/jerry-ui.py](../scripts/jerry-ui.py)：`snippet` 產生元件、`init` 複製樣板、`check` 檢查專案頁面、`build` 產生總表、`selftest` 檢查元件庫本身。只用標準函式庫。
- [../scripts/jerry-ui-visual.py](../scripts/jerry-ui-visual.py)：在瀏覽器裡驗證開關圓鈕位置、選項切換、增減器上下限、對話框開關、手機首屏高度等。需要 Playwright。

## 產生元件

頁面上的元件一律用 `jerry-ui.py snippet` 產生，不手寫、不從總表或參考站複製。產生器只讓你填欄位，標籤、class、子元素順序與 JS 掛勾屬性都來自規格，所以同一個元件在每一頁都長得一樣。

```sh
jerry-ui.py snippet                       # 列出全部元件
jerry-ui.py snippet F4 --info             # 看 F4 的欄位與示範值
jerry-ui.py snippet F4 --set id=dark-mode --set label=深色模式 --set checked=true
jerry-ui.py snippet A5 --json '{"legend":"統計對象","name":"target","options":[{"value":"out","text":"結果","checked":true},{"value":"src","text":"原文"}]}'
jerry-ui.py snippet C1 --set accent=accent-blue --set variant=is-roomy --set content="$(jerry-ui.py snippet F4 --demo)" --indent 3
```

- 欄位名後的 `?` 表示可省略、`[]` 表示清單（用 `--json`）。必填欄位沒給、給了不存在的欄位，都會直接報錯不輸出。
- 可以放其他元件的欄位（例如 C1 的 `content`、L4 的 `cards`）收原始 HTML；放進去的元件也會在產生時檢查結構，有些欄位限定只能放特定元件（例如 L4 只收 C1）。
- 產生後只改欄位能改的東西：文字、id、`is-*` 狀態、`accent-*` 重點色、專案自訂的 `app-*` class。其他部分要改，代表規格不夠用，走「改元件庫」。
- `check` 的 E24 會拿頁面上每個元件和規格比對，手改結構會被擋下。

## 頁型

兩種頁型共用同一套外觀，只差首屏與容器寬度。依頁面「主要內容是什麼」選，不依喜好選。

| 編號 | 頁型 | 主要內容 | 容器 | 首屏 | 頁尾 | 骨架 |
|---|---|---|---|---|---|---|
| P1 | 工具頁 | 使用者在頁面上操作：輸入→運算→結果、計時、轉換 | `.wrap.is-wide` | H1 `.masthead` | L3 `.site-foot.is-mono` | page-tool.html |
| P2 | 介紹頁 | 使用者在頁面上閱讀：App 介紹、使用教學、隱私權政策、條款 | `.wrap` | 首頁 H2 `.card.hero`；其他頁 main 第一張 C1 放 h1 | L3 `.site-foot` | page-intro.html |

區塊順序固定，`check` 會檢查（E16）：

```text
body
├─ a.skip-link（B2）
├─ div.wrap
│  ├─ header.top（L2）
│  ├─ header.masthead（H1，只有 P1）
│  ├─ main#main
│  │  └─ 卡片、提示框、特點列、推廣橫幅…（P2 的第一張是 .card.hero 或放 h1 的 .card）
│  └─ footer.site-foot（L3）
├─ section.stage（D2，只有需要全螢幕執行畫面的 P1，預設 hidden）
└─ img.jerry-mark（M1）
```

## 硬規則

`jerry-ui.py check` 檢查，錯誤就不算完成。

| 代號 | 規則 |
|---|---|
| E01 | `jerry-ui.css`、`jerry-ui.js`、`jerry.png` 與 skill 內的樣板逐位元組相同 |
| E10 | `<html lang="zh-Hant-TW">`（`en/`、`zh-hans/` 子目錄除外） |
| E11 | 載入 `jerry-ui.css` 與 `jerry-ui.js`；`app.css` 在 `jerry-ui.css` 之後 |
| E12 | 不載入其他樣式表、CSS 框架或外部字體 |
| E13 | 不寫 `<style>` |
| E14 | 不寫 `style` 屬性；唯一例外是量表 `.meter > span` 的 `style="--value: 60%"` |
| E15 | class 只能是元件庫的 class，或專案自訂的 `.app-*` |
| E16 | 頁面組成照上方「頁型」：區塊順序、容器寬度、首屏、頁尾 |
| E17 | 一頁只有一個 h1 |
| E18 | 有 `<img class="jerry-mark" src="…/jerry.png" width="1" height="1" alt="" aria-hidden="true">` |
| E19 | 用到 `<dialog>` 時，`<head>` 放 `has-dialog` 內嵌腳本 |
| E20 | 沒有未替換的 `{{…}}` 佔位 |
| E22 | 每個 input、select、textarea 都有 label 或 aria-label |
| E23 | `.result` 加 `aria-live="polite"` |
| E24 | 每個元件的標籤、class、子元素順序、input 的 type 與 JS 掛勾屬性（`data-*`、`role`）和 [snippets.html](snippets.html) 的規格相同；文字、`is-*`、`accent-*`、`app-*` 不比 |
| A01 | `app.css` 不寫色碼（hex、rgb、hsl、color-mix） |
| A02 | `app.css` 不用 `!important` |
| A04 | `app.css` 的顏色、框線、陰影、圓角、字型、字級、字重、行高、字距只用 token（`var(--…)`） |
| A05 | `app.css` 的選擇器以 `.app-*` 為主體，不覆寫元件庫 class，也不直接改元素樣式 |
| A06 | `app.css` 的斷點只能用 `(max-width: 760px)` 與 `(prefers-reduced-motion: reduce)` |

`app.css` 只用來排專案獨有的版面（例如某個工具的特殊排列），外觀一律來自元件庫。需要新外觀時走下方「改元件庫」流程。

## 文案規則

標題與說明寫得直接：講用途與結果，不寫形容詞、口號或「輕鬆」「一鍵」這類行銷語。`check` 對長度發警告（W），由人判斷。

| 位置 | 寫法 | 長度 |
|---|---|---|
| `<title>` | `名稱｜一句話用途` | — |
| H1 masthead 眉題 | 英文大寫，產品或類別名，例如 `KEYMAP DEV TOOL` | 英文大寫（W06） |
| H1 masthead 主標 | 兩行：實心行講對象，描邊行講動作或結果 | 每行 8 字內（W01） |
| H2 或 P2 的 h1 | 一句話說明用途，不加句號 | 24 字內（W02） |
| `.lede`／`.lead` | 能完成什麼＋資料在哪裡處理，一到兩句 | 80 字內（W03） |
| C2 卡片說明 | 這張卡片的範圍，一句 | 30 字內（W04） |
| 按鈕 | 動詞開頭，說出會發生什麼，例如「換算分鐘」「複製結果」 | 10 字內（W05） |
| 結果區預設文字 | 「結果會顯示於此」或說明會出現什麼 | — |
| 錯誤訊息 | 哪裡錯＋怎麼改，例如「請輸入 24 小時制時間，例如 09:30」 | — |
| App 內按鈕名稱 | 用 B2 `.ui` 標示並加「」 | — |

## 元件

「規格」欄是 snippet 指令用的編號；同一個元件的不同結構寫成 `編號:變體`。

### 基礎

| 編號 | 名稱 | 規格 | class | 規則 |
|---|---|---|---|---|
| T1 | Token | — | `:root` 變數 | 色彩、字級、間距、框線 `--line`、陰影 `--shadow`、`--shadow-sm`。重點色當文字一律用 `-ink` 版 |
| B1 | 基礎排版 | — | 元素選擇器 | 方格紙背景、系統字型、h1–h3、連結色、`:focus-visible` 外框 |
| B2 | 文字輔助 | `B2:skip` `B2:eyebrow` `B2:lead` `B2:meta` `B2:tag` `B2:ui` `B2:keys` | `.eyebrow` `.lead` `.meta` `.tag` `.ui` `.keys` `.visually-hidden` `.skip-link` | `.skip-link` 每頁第一個元素，連到 `#main` |

### 版面

| 編號 | 名稱 | 規格 | class | 規則 |
|---|---|---|---|---|
| L1 | 容器 | `L1` | `.wrap`、`.wrap.is-wide` | P1 用 `is-wide`（1200px），P2 不用（1040px） |
| L2 | 頁首 | `L2` `L2:icon` `L2:nav` `L2:pill` | `.top` `.brand` `.brand-mark` `.top-end` `.site-nav` `.pill` | 品牌在左；右側 `.top-end` 依序放 `.site-nav`、`.pill`、語言切換（A4）、`.btn.is-sm` |
| L3 | 頁尾 | `L3` `L3:mono` | `.site-foot`、`.site-foot.is-mono` | P1 用 `is-mono` 一行；P2 放連結列與版權 |
| L4 | 卡片格線 | `L4` | `.card-grid`、`.card.is-wide` | 寬螢幕兩欄；需要整列寬的卡片加 `is-wide` |
| L5 | 垂直堆疊 | `L5` | `.stack` | 區塊內元素的固定間距；取代手寫 margin |

### 首屏

| 編號 | 名稱 | 規格 | class | 規則 |
|---|---|---|---|---|
| H1 | 工具頁大標 | `H1` | `.masthead` `.masthead-grid` `.lede` | 只用於 P1。眉題＋實心／描邊雙行主標＋導言。手機首屏底部 ≤ 視窗高度 1/3 |
| H2 | 介紹頁首屏卡 | `H2` | `.card.hero` `.hero-media`、`.hero-media.is-icon` | 只用於 P2 首頁。文字＋商店鈕在左，App 圖示或直式截圖在右 |

### 卡片

| 編號 | 名稱 | 規格 | class | 規則 |
|---|---|---|---|---|
| C1 | 卡片 | `C1` | `.card`、`.card.is-roomy`、`.accent-coral` `.accent-violet` `.accent-blue` `.accent-green` | 一張卡一組相關操作、只選一個重點色。P1 的工具卡用 `is-roomy` |
| C2 | 編號卡片標題 | `C2` | `.card-heading` `.index-badge` | P1 的每張工具卡都有，`01` 起依序編號 |
| C3 | 小方塊 | `C3` | `.tiles` `.tile` | 模式、方案並列說明（只讀）；可選擇的用 A6 |
| C4 | 功能卡 | `C4` | `.feature-cards` `.feature-card` `.feature-thumb` `.feature-text` `.more` | 整張可點，開 D1 |
| C5 | 提示框 | `C5` | `.note`、`.note.is-warn` `.note-icon` | 隱私聲明（綠）放 main 最後；注意事項（琥珀）放相關卡片之後 |
| C6 | 推廣橫幅 | `C6` | `.card.promo` | P1 推 App 版：圖示＋文案＋商店鈕 |
| C7 | 特點列 | `C7` | `.feature-strip` | 三到四個技術特點，編號＋粗體＋一句 |

### 動作

| 編號 | 名稱 | 規格 | class | 規則 |
|---|---|---|---|---|
| A1 | 按鈕 | `A1` `A1:link` | `.btn`、`.secondary`、`.is-block`、`.btn-arrow`、`.is-sm`、`.is-link` | 表單送出 `is-block`（可加 `.btn-arrow` 箭頭）；頁首與結果區旁用 `is-sm`；恢復預設用 `is-link` |
| A2 | 按鈕列 | `A2` | `.actions` | 多顆按鈕橫排 |
| A3 | 商店下載鈕 | `A3` | `.stores` `.store` | `target="_blank" rel="noopener"` |
| A4 | 標籤鈕 | `A4` `A4:buttons` `A4:label` `A4:tabs` | `.chips` `.chip` `.chips-label`、`[data-tabs]` `[data-tab]` `[data-tab-panel]` | 語言切換、段落跳轉、分頁切換、快速套用；選中用 `aria-pressed`／`aria-current` |
| A5 | 分段切換 | `A5` | `.segmented` | 2–4 個互斥選項，切換「看什麼」；用 radio |
| A6 | 選項卡 | `A6` | `.options` `.option-grid` `.option` | 主要模式選擇，選中變墨色＋硬陰影；用 radio |
| A7 | 說明鈕 | `A7` | `.icon-btn` | 圓形「?」，連到 D1 `.sheet.is-narrow` |

### 表單

| 編號 | 名稱 | 規格 | class | 規則 |
|---|---|---|---|---|
| F1 | 表單面板 | `F1` `F1:title` `F1:section` | `.panel` `.panel-title` `.panel-section` | 卡片內一組輸入→輸出；`.panel-section` 是面板內加上框線的分段 |
| F2 | 欄位 | `F2` `F2:select` `F2:textarea` `F2:control` `F2:group` `F2:row` | `.field` `.field-label` `.field-row`、`.field-row.is-3` `.hint` `.field.is-invalid` `.num` | 欄位並排用 `field-row`；數字欄加 `.num` |
| F3 | 輸入框附按鈕 | `F3` | `.input-group` | 輸入框右側附一顆按鈕，放在 `F2:control` |
| F4 | 開關 | `F4` `F4:list` | `.switches` `.switch` | 文字、checkbox、`<i>` 的順序固定：CSS 靠 `input:checked + i` 移動圓鈕 |
| F5 | 滑桿 | `F5` | `.range` `.scale` | 數值用 `<output>`，拖動時由 jerry-ui.js 同步 |
| F6 | 結果區 | `F6` `F6:head` | `.result-head` `.result`、`.is-code`、`.is-success` `.is-warn` `.is-error` | 狀態用 `JerryUI.setResult()`；程式值、密碼用 `is-code`；複製鈕 `[data-copy]` 由 jerry-ui.js 處理 |
| F7 | 量表 | `F7` `F7:head` | `.meter-head` `.meter`、`.is-mid` `.is-good` | 進度用 `JerryUI.setMeter()` |
| F8 | 檢核清單 | `F8` | `.checklist`、`.is-pass` `.is-fail` | 規則逐條打勾 |
| F9 | 雙欄操作區 | `F9` | `.split` | 左輸入右結果／設定；窄螢幕上下排 |
| F10 | 狀態訊息 | `F10` | `.status`、`.is-ok` `.is-error` | 表單下方一行；錯誤加 `role="alert"`，用 `JerryUI.setStatus()` |
| F11 | 單位輸入 | `F11` `F11:time` | `.unit-input`、`.unit-input.is-time` | 數字＋單位；分秒用 `is-time` |
| F12 | 數字增減器 | `F12` | `.stepper` | `button[data-step="-1"／"1"]` 依 input 的 step、min、max 增減，到上下限自動停用 |
| F13 | 徽章列 | `F13` | `.badges` `.badge`、`.is-pass` `.is-fail` | 已符合的項目摘要 |

### 內容

| 編號 | 名稱 | 規格 | class | 規則 |
|---|---|---|---|---|
| X1 | 範例展示 | `X1` | `.example` | 輸入 → 輸出一行示範，輸出用 `.keys` |
| X2 | 步驟 | `X2` `X2:illustrated` | `.steps`、`.steps.is-illustrated` | 純文字步驟；附示意圖的步驟用 `is-illustrated` |
| X3 | 截圖與影片 | `X3` `X3:video` `X3:row` `X3:demo` | `.shot`、`.is-device`、`.is-float`、`.shot-row`、`.demo`、`.clearfix` | 手機截圖加 `is-device`；繞排圖加 `is-float`，所在卡片加 `clearfix`；影片 `preload="none"`；縮圖連原圖 |
| X4 | 逐項對應 | `X4` | `.tokens` `.src` `.out`、`.is-alt` `.is-error` | 逐字拆解，多種可能 `is-alt`、無法對應 `is-error` |
| X5 | 數據格 | `X5` | `.stats` `.stat`、`.stat.is-total` | `<dl>` 結構，總計放第一格 |
| X6 | 名詞說明 | `X6` | `.def-list` | `<dl>`，`dt` 內 `<small>` 放一句副標 |

### 疊層與標記

| 編號 | 名稱 | 規格 | class | 規則 |
|---|---|---|---|---|
| D1 | 對話框 | `D1` | `.sheet`、`.sheet.is-narrow` `.sheet-body` `.sheet-head` `.sheet-x` `.sheet-foot`、`[data-dialog-open]` `[data-dialog-close]` | 開啟鈕是 `href="#對話框id"` 的連結；不支援 `<dialog>` 時退回頁內區塊 |
| D2 | 全螢幕執行畫面 | `D2` | `.stage` `.stage-top` `.stage-main` `.stage-label` `.stage-value` `.stage-progress` `.stage-sub` `.stage-note` `.stage-controls`、`.btn.is-primary` `.btn.is-done` | 計時、播放類工具執行中的畫面；墨色底，與設定畫面切換顯示 |
| M1 | Jerry 標記圖 | `M1` | `.jerry-mark` | `<body>` 結尾前一張 |

## 改元件庫

缺元件或要改外觀時，不在專案裡做，改 skill 內的元件庫：

1. 先在 `app.css` 用 `.app-*` 與 token 做出來，確認需求，回報使用者列為入庫候選。
2. 使用者同意後，改 `jerry-ui.css`（加區段標題 `/* ===== 編號 名稱 ===== */`）、`snippets.html`（加或改 `<template>`，欄位與 demo 一起寫；每個狀態 class 都要有 demo 用到）與本表，再執行 `jerry-ui.py build` 重新產生 `components.html`。
3. 四個檔案的版本號一起升（`jerry-ui.css`、`jerry-ui.js`、`snippets.html` 檔頭與本檔開頭）。
4. `jerry-ui.py selftest` 沒有錯誤，`jerry-ui-visual.py` 全部通過。
5. 專案裡把 `.app-*` 換成新元件（用 `snippet` 重新產生），執行 `jerry-ui.py init <目錄> --force` 更新固定檔，再跑 `check`。
