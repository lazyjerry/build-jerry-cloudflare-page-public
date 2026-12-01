#!/usr/bin/env python3
"""jerry-ui-visual.py — 在真的瀏覽器裡驗證 Jerry UI 元件的外觀位置與互動

用法：
  jerry-ui-visual.py [HTML 檔...] [--shots 目錄]

  不給檔案時測元件庫本身：templates/components.html 與兩份頁面骨架。
  給檔案時測專案頁面（例如 public/index.html），頁面上有哪些元件就測哪些。
  每個頁面以 1280×900 與 375×667 各開一次，檢查：
    - 沒有 JavaScript 錯誤、沒有水平捲動
    - F4 開關：圓鈕在軌道內，點了會切換，開啟時圓鈕貼右側、關閉時貼左側
    - A5 分段切換、A6 選項卡：點了會選中，選中與未選中的底色不同
    - F12 數字增減器：到上下限時對應按鈕停用，數值不超出範圍
    - F5 滑桿：拖動後 output 同步
    - F7 量表：JerryUI.setMeter() 後寬度符合百分比
    - A4 分頁切換：點了只顯示對應面板
    - D1 對話框：開啟鈕能開、× 與遮罩能關
    - F6 複製鈕：按了寫入剪貼簿
    - H1 工具頁大標：375×667 時底部不超過視窗高度 1/3，兩行主標不重疊
  --shots 指定目錄時另存整頁截圖。任一項失敗時結束碼為 1。

前置條件：Python 3.8 以上與 Playwright（第三方套件，只有這支腳本需要）：
  python3 -m pip install playwright && python3 -m playwright install chromium
"""
import argparse
import sys
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sys.exit("錯誤：需要 Playwright。安裝：python3 -m pip install playwright && python3 -m playwright install chromium")

TPL = Path(__file__).resolve().parent.parent / "templates"
DEFAULT_PAGES = [TPL / "components.html", TPL / "page-tool.html", TPL / "page-intro.html"]
VIEWPORTS = [(1280, 900), (375, 667)]

# 每個檢查回傳失敗訊息清單；在頁面內執行，避免逐一往返。
SWITCH_JS = """() => [...document.querySelectorAll('label.switch')].map((label, i) => {
  const input = label.querySelector('input'), track = label.querySelector('i');
  if (!input || !track) return {i, error: '缺少 input 或 i'};
  const knob = () => {
    const s = getComputedStyle(track, '::after');
    const m = new DOMMatrixReadOnly(s.transform === 'none' ? undefined : s.transform);
    const left = parseFloat(s.left) + m.m41;
    return {left, right: left + parseFloat(s.width), inner: track.clientWidth, gap: parseFloat(s.left)};
  };
  const lr = label.getBoundingClientRect(), tr = track.getBoundingClientRect();
  return {i, id: input.id, checked: input.checked, knob: knob(),
          trackAtEnd: Math.abs(lr.right - tr.right) <= 1, trackW: tr.width, labelVisible: lr.width > 0};
})"""

KNOB_JS = """(i) => {
  const label = document.querySelectorAll('label.switch')[i], input = label.querySelector('input'), track = label.querySelector('i');
  const s = getComputedStyle(track, '::after');
  const m = new DOMMatrixReadOnly(s.transform === 'none' ? undefined : s.transform);
  const left = parseFloat(s.left) + m.m41;
  return {checked: input.checked, left, right: left + parseFloat(s.width), inner: track.clientWidth, gap: parseFloat(s.left)};
}"""


def check_switches(page, fail):
    for sw in page.evaluate(SWITCH_JS):
        name = f"F4 開關 #{sw['i']}（{sw.get('id') or '無 id'}）"
        if sw.get("error"):
            fail(f"{name}：{sw['error']}")
            continue
        if not sw["labelVisible"]:
            continue
        if not sw["trackAtEnd"]:
            fail(f"{name}：軌道沒有貼在開關右側")
        for _ in range(2):
            k = page.evaluate(KNOB_JS, sw["i"])
            if k["left"] < k["gap"] - 0.5 or k["right"] > k["inner"] - k["gap"] + 0.5:
                fail(f"{name}：圓鈕超出軌道（{k['left']:.1f}–{k['right']:.1f}，軌道內寬 {k['inner']}）")
            elif k["checked"] and abs(k["inner"] - k["right"] - k["gap"]) > 0.5:
                fail(f"{name}：開啟時圓鈕沒有貼右側（右緣 {k['right']:.1f}，應為 {k['inner'] - k['gap']:.1f}）")
            elif not k["checked"] and abs(k["left"] - k["gap"]) > 0.5:
                fail(f"{name}：關閉時圓鈕沒有貼左側（左緣 {k['left']:.1f}）")
            before = k["checked"]
            page.locator("label.switch").nth(sw["i"]).click()
            if page.evaluate(KNOB_JS, sw["i"])["checked"] == before:
                fail(f"{name}：點了沒有切換")
                break


def check_choices(page, fail):
    for kind, selector in (("A5 分段切換", "fieldset.segmented"), ("A6 選項卡", "fieldset.options")):
        for n in range(page.locator(selector).count()):
            group = page.locator(selector).nth(n)
            labels = group.locator("label")
            if labels.count() < 2:
                continue
            labels.nth(1).click()
            state = page.evaluate(
                """([sel, n]) => {
                  const g = document.querySelectorAll(sel)[n];
                  return [...g.querySelectorAll('label')].map(l => ({checked: l.querySelector('input').checked,
                    bg: getComputedStyle(l.querySelector('input + span')).backgroundColor}));
                }""",
                [selector, n],
            )
            if not state[1]["checked"]:
                fail(f"{kind} #{n}：點第二個選項沒有選中")
            elif state[0]["bg"] == state[1]["bg"]:
                fail(f"{kind} #{n}：選中與未選中的底色相同")


def check_steppers(page, fail):
    for n in range(page.locator(".stepper").count()):
        st = page.locator(".stepper").nth(n)
        inp, down, up = st.locator("input"), st.locator("[data-step='-1']"), st.locator("[data-step='1']")
        lo, hi = inp.get_attribute("min"), inp.get_attribute("max")
        for button, limit, word in ((up, hi, "上限"), (down, lo, "下限")):
            if limit is None:
                continue
            for _ in range(200):
                if button.is_disabled():
                    break
                button.click()
            value = float(inp.input_value())
            if value != float(limit):
                fail(f"F12 數字增減器 #{n}：按到{word}後數值是 {value}，應為 {limit}")
            if not button.is_disabled():
                fail(f"F12 數字增減器 #{n}：到{word}時按鈕沒有停用")


def check_ranges(page, fail):
    for n in range(page.locator(".range input[type=range]").count()):
        result = page.evaluate(
            """(n) => {
              const input = document.querySelectorAll('.range input[type=range]')[n];
              input.value = input.max; input.dispatchEvent(new Event('input', {bubbles: true}));
              const out = input.closest('.range').querySelector('output');
              return {want: input.value, got: out ? out.value : null};
            }""",
            n,
        )
        if result["got"] != result["want"]:
            fail(f"F5 滑桿 #{n}：output 是 {result['got']}，應為 {result['want']}")


def check_meters(page, fail):
    for n in range(page.locator(".meter").count()):
        ratio = page.evaluate(
            """async (n) => {
              const m = document.querySelectorAll('.meter')[n];
              JerryUI.setMeter(m, 25);
              await new Promise(r => setTimeout(r, 350));
              return m.querySelector('span').getBoundingClientRect().width / m.clientWidth;
            }""",
            n,
        )
        if abs(ratio - 0.25) > 0.02:
            fail(f"F7 量表 #{n}：setMeter(25) 後寬度是 {ratio:.0%}")


def check_tabs(page, fail):
    for n in range(page.locator("[data-tabs]").count()):
        box = page.locator("[data-tabs]").nth(n)
        tabs = box.locator("[data-tab]")
        if tabs.count() < 2:
            continue
        tabs.nth(1).click()
        key = tabs.nth(1).get_attribute("data-tab")
        state = page.evaluate(
            """([n, key]) => {
              const box = document.querySelectorAll('[data-tabs]')[n];
              return {pressed: box.querySelector(`[data-tab="${key}"]`).getAttribute('aria-pressed'),
                      shown: [...box.querySelectorAll('[data-tab-panel]')].filter(p => !p.hidden).map(p => p.dataset.tabPanel)};
            }""",
            [n, key],
        )
        if state["pressed"] != "true" or state["shown"] != [key]:
            fail(f"A4 分頁切換 #{n}：點「{key}」後 aria-pressed={state['pressed']}，顯示的面板 {state['shown']}")


def check_dialogs(page, fail):
    if not page.evaluate("typeof HTMLDialogElement === 'function'"):
        return
    seen = set()
    for n in range(page.locator("[data-dialog-open]").count()):
        opener = page.locator("[data-dialog-open]").nth(n)
        target = (opener.get_attribute("href") or "").lstrip("#")
        if not target or target in seen or not opener.is_visible():
            continue
        seen.add(target)
        dialog = page.locator(f"dialog#{target}")
        opener.click()
        if not dialog.evaluate("d => d.open"):
            fail(f"D1 對話框 #{target}：開啟鈕點了沒有打開")
            continue
        dialog.locator(".sheet-x").click()
        if dialog.evaluate("d => d.open"):
            fail(f"D1 對話框 #{target}：按 × 沒有關閉")
            continue
        opener.click()
        page.mouse.click(3, 3)
        if dialog.evaluate("d => d.open"):
            fail(f"D1 對話框 #{target}：點遮罩沒有關閉")
            dialog.evaluate("d => d.close()")


def check_copy(page, fail):
    for n in range(page.locator("[data-copy]").count()):
        button = page.locator("[data-copy]").nth(n)
        target = button.get_attribute("data-copy")
        text = page.evaluate("(id) => (document.getElementById(id)?.textContent || '').trim()", target)
        if not text:
            continue
        button.click()
        got = page.evaluate("navigator.clipboard.readText()")
        if got != text:
            fail(f"F6 複製鈕 #{n}：剪貼簿是「{got}」，應為「{text}」")


def check_masthead(page, fail, width, height):
    info = page.evaluate(
        """() => {
          const m = document.querySelector('.wrap > .masthead');
          if (!m) return null;
          const s = m.querySelector('h1 span'), e = m.querySelector('h1 em');
          return {bottom: m.getBoundingClientRect().bottom,
                  overlap: !!(s && e) && s.getBoundingClientRect().bottom > e.getBoundingClientRect().top + 0.5};
        }"""
    )
    if not info:
        return
    if info["overlap"]:
        fail("H1 工具頁大標：兩行主標重疊")
    if width <= 375 and info["bottom"] > height / 3 + 0.5:
        fail(f"H1 工具頁大標：手機首屏底部在 {info['bottom']:.0f}px，超過視窗高度 1/3（{height / 3:.0f}px）")


CHECKS = [check_switches, check_choices, check_steppers, check_ranges, check_meters, check_tabs, check_dialogs, check_copy]


def run(browser, path, width, height, shots):
    failures = []
    context = browser.new_context(viewport={"width": width, "height": height}, reduced_motion="reduce")
    context.grant_permissions(["clipboard-read", "clipboard-write"])
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(path.resolve().as_uri())
    page.wait_for_load_state("load")
    fail = failures.append
    check_masthead(page, fail, width, height)
    scroll = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    if scroll > 0:
        fail(f"出現水平捲動（多出 {scroll}px）")
    if shots:
        page.screenshot(path=str(Path(shots) / f"{path.stem}-{width}.png"), full_page=True)
    for check in CHECKS:
        check(page, fail)
    failures += [f"JavaScript 錯誤：{e}" for e in errors]
    context.close()
    return failures


def main():
    parser = argparse.ArgumentParser(description="在瀏覽器裡驗證 Jerry UI 元件的外觀位置與互動")
    parser.add_argument("files", nargs="*", help="要測的 HTML 檔；不給時測元件庫本身")
    parser.add_argument("--shots", metavar="目錄", help="另存整頁截圖")
    args = parser.parse_args()
    files = [Path(f) for f in args.files] or DEFAULT_PAGES
    missing = [str(f) for f in files if not f.is_file()]
    if missing:
        sys.exit("錯誤：找不到檔案 " + "、".join(missing))
    if args.shots:
        Path(args.shots).mkdir(parents=True, exist_ok=True)
    total = 0
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for path in files:
            for width, height in VIEWPORTS:
                failures = run(browser, path, width, height, args.shots)
                total += len(failures)
                mark = "✓" if not failures else "✗"
                print(f"{mark} {path.name} @ {width}×{height}")
                for f in failures:
                    print(f"    ✗ {f}")
        browser.close()
    print(f"視覺與互動檢查完成：失敗 {total}")
    return 0 if total == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
