# Jerry 風格視覺參考

**外觀、class 與數值一律以 [../templates/](../templates/index.md) 元件庫為準。** 本目錄是已上線網站的快照，只用來看「內容怎麼組織」：一頁放哪些區塊、工具怎麼分卡片、說明怎麼寫。不從快照複製 class、色碼或數值；快照的外觀與元件庫不同的地方，照元件庫。

## 參考網站

| 網站 | 頁型 | 網址 | 快照 | 看什麼 |
|---|---|---|---|---|
| 時間日期換算器 | P1 工具頁 | https://time-date-converter.<workers-subdomain>.workers.dev/ | [HTML](time-date-converter.html)、[CSS](time-date-converter.css) | 多張編號工具卡、一卡兩組表單 |
| 密碼健檢 | P1 工具頁 | https://password-checkup-tw.lazyjerry.chatgpt.site/ | [HTML](password-checkup.html)、[CSS](password-checkup.css)、[TSX](password-checkup.tsx) | 單卡雙欄、即時檢核、React 寫法 |
| 注音鍵位密碼轉換器 | P1 工具頁 | https://zhuyin-keymap.<custom-domain>/ | [HTML](zhuyin-keymap.html)、[CSS](zhuyin-keymap.css) | 頁首導覽、結果區附複製鈕、數據格、逐字對應、App 推廣橫幅 |
| BOX CLOCK 網頁版 | P1 工具頁 | https://box-clock.<custom-domain>/ | [HTML](box-clock.html)、[CSS](box-clock.css) | 選項卡、單位輸入、數字增減器、說明對話框、全螢幕計時畫面、附圖安裝步驟 |
| 注音密碼 | P2 介紹頁 | https://zhuyin-keymap-app.<custom-domain>/ | [首頁](zhuyin-keymap-app.html)、[操作說明](zhuyin-keymap-app-guide.html)、[CSS](zhuyin-keymap-app.css)、[JS](zhuyin-keymap-app.js) | 首屏截圖、分頁切換、教學影片配步驟 |
| BOX CLOCK | P2 介紹頁 | https://boxclock-app.<custom-domain>/ | [首頁](boxclock-app.html)、[使用教學](boxclock-app-guide.html)、[CSS](boxclock-app.css) | 功能卡開對話框、模式方塊、截圖繞排 |

公開頁面可能更新；使用者要求精準比對時，重新讀取網址確認。

## 設計理由

元件庫已把下列規則寫成固定樣式，這裡只記「為什麼」，供改元件庫時判斷。

- **紙張與墨色**：方格紙底（24px 淡格線）、暖白卡片、深海軍藍墨色。只有亮色，不做深色主題。
- **印刷感**：框線只有 2px 墨色一種、陰影只有墨色實心硬陰影一種、直角、卡片頂邊 7px 重點色。不用漸層光暈、玻璃擬態、大圓角。
- **有限色票**：珊瑚紅為主，紫、藍、綠輔助；一張卡片只選一個重點色。
- **對比**：珊瑚紅當文字只有 2.9:1，文字一律用加深版 `--coral-ink`；`--muted` 在紙色底上不到 4.5:1，紙色底上的次要文字用 `--ink-2`。
- **兩種首屏依頁型分工**：使用者要在頁面上操作的工具頁，用雙層大標建立工具感；使用者要閱讀的介紹頁，用卡片內標題把篇幅留給內容。
- **中文主標行高至少 1**：中文字形撐滿 em box，行高 `.77`／`.82` 與 `-.06em` 字距會讓兩行疊在一起。
- **手機首屏**：眉題＋主標＋導言的底部不超過視窗高度 1/3，以 375×667 驗證；導言改靠右、重點色邊線移到右側。
- **系統字型、單一斷點**：不載入外部字體；斷點只有 760px，少一個斷點就少一處會漂移的地方。
- **漸進增強**：對話框、分頁切換沒有 JS 也能讀；不支援 `<dialog>` 時對話框退回頁內區塊。

## 使用邊界

- 沿用內容組織方式，不複製參考頁的工具名稱、欄位或說明文字。
- 依實際資訊量決定卡片數量；單一工具不需要刻意湊多張卡片。
- 不加入與任務無關的插圖、照片、漸層光暈或玻璃擬態效果。
