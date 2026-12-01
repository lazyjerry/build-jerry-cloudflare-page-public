---
name: build-jerry-cloudflare-page
description: 建立 Jerry 風格的網站或網頁（方格紙、印刷感卡片的繁體中文單頁工具或 App 介紹頁，套用固定元件庫），並發布至 Cloudflare Pages。僅限使用者主動呼叫，不要自動載入。
disable-model-invocation: true
metadata:
  author: "LazyJerry"
---

# Build Jerry Cloudflare Page

建立繁體中文、台灣用語的單頁工具網站或 App 介紹頁，套用 Jerry UI 元件庫，完成後發布至 Cloudflare Pages 相容環境。

## 執行流程

1. 讀取 [templates/index.md](templates/index.md)（元件索引），依「頁型」選 P1 工具頁或 P2 介紹頁，列出要用的元件編號。需要參考內容怎麼組織時才讀 [references/style-guide.md](references/style-guide.md) 與參考站快照；外觀不從快照取。
2. 確認工具的輸入、輸出、限制與錯誤狀態；需求清楚時直接實作。
3. 用 `scripts/jerry-ui.py init <靜態目錄> --page tool|intro` 複製固定檔（`jerry-ui.css`、`jerry-ui.js`、`jerry.png`）與頁面骨架，不手動複製。
4. 元件一律用 `scripts/jerry-ui.py snippet <編號>` 產生後貼進頁面（用法見 index.md「產生元件」），只填欄位，不手寫、不從 [templates/components.html](templates/components.html) 或參考站複製結構。文案照 index.md「文案規則」。`app.css` 只排專案獨有的版面，規則見 index.md「硬規則」；索引沒有的元件照「改元件庫」流程處理，不在專案裡自創外觀。
5. 優先建立純前端、無資料保存的單頁工具。只有使用者明確要求時才加入後端、資料庫、登入或追蹤。
6. 使用繁體中文與台灣用語。HTML 語系設為 `zh-Hant-TW`。
7. 依工具內容調整章節數量、重點色與欄位排列。不要逐字複製參考頁內容。
8. 所有表單提供 `label`、鍵盤操作、清楚的錯誤訊息與 `aria-live` 結果區；行動裝置版面不得產生水平捲動。
9. 本機執行建置與核心功能驗證。檢查寬螢幕與窄螢幕的資訊層級，並跑 `scripts/jerry-ui.py check <靜態目錄>` 與 `scripts/jerry-ui-visual.py <靜態目錄>/*.html`（需要 Playwright，安裝指令在腳本檔頭）。
10. 使用可用的 Sites／Cloudflare 發布流程上線。若發布權限缺少，交付可直接部署的成品與必要步驟。
11. 回覆公開網址、原始碼位置與實際完成的功能；不宣稱未驗證的瀏覽器或裝置相容性。

## 內容原則

- 標題直接說明工具用途，副標題用一句話交代可完成的工作；長度與寫法照 index.md「文案規則」。
- 一張卡片只承載一組相關操作；多組工具以 `01`、`02` 編號區隔。
- 計算與格式轉換預設在瀏覽器完成，不傳送輸入內容。
- README 預設使用繁體中文，包含線上網址、功能、隱私、本機開發、建置與專案結構。
- 專案公開時，避免把憑證、權杖、環境機密或使用者資料提交至 repository。

## Jerry 標記圖

每個建立的頁面都要放一張 1px 的標記圖，來源是 skill 內的 [assets/jerry.png](assets/jerry.png)（原圖 128×128）。

- 由 `scripts/jerry-ui.py init` 複製到與 `index.html` 同層，檔名固定 `jerry.png`。
- 在頁面 `<body>` 結尾前放 `<img class="jerry-mark" src="/jerry.png" width="1" height="1" alt="" aria-hidden="true">`（元件 M1）；子路徑部署時改用相對路徑。
- 圖片只作標記，不可影響版面、不可被讀屏器唸出，也不要改檔名或重新下載。

## 完成標準

- 建置輸出內含 `jerry.png`，頁面有 1px 的 `jerry.png` 圖片。
- 正式建置成功。
- 所有主要輸入流程可操作，錯誤狀態不會靜默失敗。
- `scripts/jerry-ui.py check` 沒有錯誤（E、A 開頭）；文案與間距警告（W 開頭）已修正或在回覆裡說明理由。
- `scripts/jerry-ui-visual.py` 全部通過；環境沒有 Playwright 時，在回覆裡說明未執行。
- 網頁與 README 使用繁體中文、台灣用語。
- 已發布時，公開網址可正常回應。
