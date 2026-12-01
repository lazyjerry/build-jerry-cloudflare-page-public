# build-jerry-cloudflare-page

AI agent skill：用固定的 Jerry UI 元件庫（方格紙、印刷感卡片）建立繁體中文單頁工具網站或 App 介紹頁，並發布到 Cloudflare Pages。

## 範例網站

以下是用這套元件庫做出來的網站。前四個在 `references/` 收了頁面快照；除了 MCP 閘道，截圖都取自 [Vibe Portfolio](https://crazyjerry.studio/vibe-portfolio/)。

### 注音鍵位密碼轉換器（P1 工具頁）

![注音鍵位密碼轉換器](docs/screenshots/zhuyin-keymap.jpg)

原始碼：[lazyjerry/zhuyin-keymap](https://github.com/lazyjerry/zhuyin-keymap)

### BOX CLOCK 網頁版（P1 工具頁）

![BOX CLOCK 網頁版](docs/screenshots/box-clock.jpg)

原始碼：[lazyjerry/box-clock-crossfit-timer](https://github.com/lazyjerry/box-clock-crossfit-timer)

### 注音密碼 App 介紹頁（P2 介紹頁）

![注音密碼 App 介紹頁](docs/screenshots/zhuyin-keymap-app.jpg)

### BOX CLOCK App 介紹頁（P2 介紹頁）

![BOX CLOCK App 介紹頁](docs/screenshots/boxclock-app.jpg)

### 吃過筆記（PWA）

![吃過筆記](docs/screenshots/foods.jpg)

原始碼：[lazyjerry/foods](https://github.com/lazyjerry/foods)

### 花錢事件簿（PWA）

![花錢事件簿](docs/screenshots/spendbook.jpg)

原始碼：[lazyjerry/spendbook](https://github.com/lazyjerry/spendbook)

### 書籤收藏櫃（PWA）

![書籤收藏櫃](docs/screenshots/bookmark-shelf.jpg)

原始碼：[lazyjerry/bookmark-shelf](https://github.com/lazyjerry/bookmark-shelf)

### MCP 閘道

跑在 Cloudflare Workers 的 MCP 閘道，網頁介面也用這套元件庫。

![MCP 閘道授權頁](docs/screenshots/mcp-gateway.jpg)

原始碼：[lazyjerry/mcp-gateway](https://github.com/lazyjerry/mcp-gateway)

## 目錄結構

| 路徑 | 內容 |
|---|---|
| `SKILL.md` | 執行流程、內容原則、完成標準 |
| `templates/` | 元件庫：元件索引 `index.md`、`jerry-ui.css`、`jerry-ui.js`、頁面骨架與元件片段 |
| `scripts/jerry-ui.py` | 產生元件、複製固定檔到專案、檢查頁面有沒有偏離元件庫 |
| `scripts/jerry-ui-visual.py` | 用 Playwright 做寬窄螢幕的視覺檢查 |
| `references/` | 已上線網站的快照，只看內容怎麼組織 |
| `assets/jerry.png` | 每頁都要放的 1px 標記圖 |
| `docs/screenshots/` | README 用的範例網站截圖 |
| `agents/openai.yaml` | Codex 介面設定 |

## 作者

[Jerry Lin](https://crazyjerry.studio/)

## 授權

[MIT](LICENSE)
