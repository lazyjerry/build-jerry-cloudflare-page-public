#!/usr/bin/env python3
"""jerry-ui.py — 產生 Jerry UI 元件、把元件庫複製到專案，並檢查頁面有沒有偏離元件庫

用法：
  jerry-ui.py snippet [編號] [--set 欄位=值 ...] [--json JSON|@檔案] [--demo] [--info] [--indent N]
  jerry-ui.py init    <靜態目錄> [--page tool|intro] [--force]
  jerry-ui.py check   <靜態目錄> [HTML 檔...]
  jerry-ui.py build   [--check]
  jerry-ui.py selftest

  snippet   依 templates/snippets.html 產生元件 HTML，印到標準輸出。不給編號時列出全部元件；
            --info 列出欄位與示範值；--demo 用示範值產生；清單欄位用 --json 給。
  init      複製固定檔（jerry-ui.css、jerry-ui.js、jerry.png）到靜態目錄（與 index.html 同層）。
            --page 另外產生 index.html 骨架與空的 app.css（tool 另加 app.js）。
            index.html、app.css、app.js 已存在時一律不覆寫；固定檔內容不同時要加 --force 才覆寫。
  check     檢查固定檔與樣板一致、HTML 頁面組成與 class、每個元件的結構與 snippets.html 相符、
            app.css 只用 token。錯誤時結束碼為 1。沒給檔案時掃描靜態目錄下三層內的 *.html（略過 node_modules、dist）。
  build     由 snippets.html 重新產生 templates/components.html（元件總表）；--check 只比對不寫檔。
  selftest  檢查元件庫本身：規格、總表、兩份骨架、index.md 與 jerry-ui.css 彼此對得上。
            改元件庫後、提交前執行。

規則編號與說明見 templates/index.md「硬規則」。
前置條件：Python 3.8 以上，只用標準函式庫。
"""
import argparse
import filecmp
import html
import json
import re
import shutil
import sys
from html.parser import HTMLParser
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
TPL = SKILL_DIR / "templates"
FIXED = {"jerry-ui.css": TPL / "jerry-ui.css", "jerry-ui.js": TPL / "jerry-ui.js", "jerry.png": SKILL_DIR / "assets" / "jerry.png"}
PAGES = {"tool": TPL / "page-tool.html", "intro": TPL / "page-intro.html"}
SNIPPETS = TPL / "snippets.html"
CATALOG = TPL / "components.html"
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
APP_PREFIX = "app-"
METER_STYLE = re.compile(r"^\s*--value:\s*\d+(\.\d+)?%\s*;?\s*$")

# 文案長度上限（字元數）：超過只警告，由人判斷。
COPY_LIMITS = [
    ("masthead 主標每一行", 8),
    ("h1", 24),
    ("導言（.lead／.lede）", 80),
    ("卡片說明（.card-heading p）", 30),
    ("按鈕文字", 10),
]


def library_classes():
    css = re.sub(r"/\*.*?\*/", "", FIXED["jerry-ui.css"].read_text(encoding="utf-8"), flags=re.S)
    css = re.sub(r'url\([^)]*\)|"[^"]*"', "", css)
    return set(re.findall(r"\.(-?[_a-zA-Z][\w-]*)", css))


class Node:
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent = tag, dict(attrs), parent
        self.children, self.text = [], []
        self.line = 0

    @property
    def classes(self):
        return (self.attrs.get("class") or "").split()

    def has(self, cls):
        return cls in self.classes

    def all_text(self):
        return "".join(self.text) + "".join(c.all_text() for c in self.children)

    def walk(self):
        yield self
        for c in self.children:
            yield from c.walk()

    def ancestors(self):
        node = self.parent
        while node is not None:
            yield node
            node = node.parent


class TreeBuilder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root", [], None)
        self.cur = self.root
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs, self.cur)
        node.line = self.getpos()[0]
        self.cur.children.append(node)
        if tag not in VOID:
            self.cur = node

    def handle_startendtag(self, tag, attrs):
        node = Node(tag, attrs, self.cur)
        node.line = self.getpos()[0]
        self.cur.children.append(node)

    def handle_endtag(self, tag):
        node = self.cur
        while node is not self.root and node.tag != tag:
            node = node.parent
        if node is not self.root:
            self.cur = node.parent

    def handle_data(self, data):
        self.cur.text.append(data)
        if self.cur.tag == "script":
            self.scripts.append(data)


class Report:
    def __init__(self):
        self.errors, self.warns = [], []

    def err(self, where, code, msg):
        self.errors.append(f"✗ [{code}] {where}：{msg}")

    def warn(self, where, code, msg):
        self.warns.append(f"⚠ [{code}] {where}：{msg}")

    def print(self):
        for line in self.errors + self.warns:
            print(line)
        print(f"檢查完成：錯誤 {len(self.errors)}、警告 {len(self.warns)}")
        return 0 if not self.errors else 1


# ===== 元件規格（templates/snippets.html）=====
# 規格是元件結構的唯一來源：snippet 由它產生 HTML，check 的 E24 拿它比對頁面上的元件，build 由它產生總表。

TOKEN = re.compile(r"\{\{\{\s*([\w.]+)(?::([\w:, ]+))?\s*\}\}\}|\{\{\s*([\w.]+)\s*\}\}")
RAW_TOKEN = re.compile(r"\{\{\{\s*([\w.]+)(?::([\w:, ]+))?\s*\}\}\}")
TEMPLATE_RE = re.compile(r'<template id="([^"]+)" data-name="([^"]+)" data-group="([^"]+)">\s*<!--(.*?)-->(.*?)</template>', re.S)
SLOT_RE = re.compile(r"^slot (\w+)(\[\])?(\?)?(?:=([^:]*))?:\s*(.*)$")
# 這些屬性是 jerry-ui.js 或 CSS 掛勾用的，缺了元件就不會動，結構比對時要求一定要有。
HOOK_ATTR = re.compile(r"^(data-(?!each$|if$|empty$)[\w-]+|role)$")
GROUP_ORDER = ["基礎", "版面", "首屏", "卡片", "動作", "表單", "內容", "疊層"]
GROUPS_IN_CARD = {"基礎", "動作", "表單", "內容"}


class Slot:
    def __init__(self, name, is_list, optional, default, desc):
        self.name, self.is_list, self.optional, self.default, self.desc = name, is_list, optional, default, desc
        self.fields = parse_fields(desc) if is_list else None


def parse_fields(desc):
    """清單欄位的說明以 {a, b?, c[]: {x, y}} 開頭時，解析出每一項的欄位。"""
    desc = desc.strip()
    if not desc.startswith("{"):
        return None
    depth, body = 0, ""
    for i, ch in enumerate(desc):
        depth += (ch == "{") - (ch == "}")
        if depth == 0:
            body = desc[1:i]
            break
    parts, cur, depth = [], "", 0
    for ch in body:
        depth += (ch == "{") - (ch == "}")
        if ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    parts.append(cur)
    fields = {}
    for part in parts:
        m = re.match(r"\s*(\w+)(\[\])?(\?)?\s*(?::\s*(.*))?$", part, re.S)
        if m:
            fields[m.group(1)] = Slot(m.group(1), bool(m.group(2)), bool(m.group(3)), None, (m.group(4) or "").strip())
    return fields


class TNode:
    def __init__(self, tag, attrs):
        self.tag, self.attrs, self.children = tag, attrs, []

    def attr(self, name):
        return next((v for k, v in self.attrs if k == name), None)

    def has_attr(self, name):
        return any(k == name for k, _ in self.attrs)


class TemplateParser(HTMLParser):
    """保留文字與元素順序的解析器：產生 HTML 需要原樣的子節點順序。"""

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.root = TNode("#root", [])
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = TNode(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.stack[-1].children.append(TNode(tag, attrs))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        self.stack[-1].children.append(data)

    def handle_entityref(self, name):
        self.handle_data(f"&{name};")

    def handle_charref(self, name):
        self.handle_data(f"&#{name};")


class Spec:
    """結構契約的一個節點。kind：elem 元素、group 一組兄弟元素、any 原始 HTML 欄位（ids 限定可放的元件）。"""

    def __init__(self, kind, tag=None, classes=frozenset(), itype=None, hooks=frozenset(), children=(), repeat=False, optional=False, ids=None):
        self.kind, self.tag, self.classes, self.itype, self.hooks = kind, tag, classes, itype, hooks
        self.children, self.repeat, self.optional, self.ids = list(children), repeat, optional, ids

    def describe(self, depth=1):
        if self.kind == "any":
            return "…" if not self.ids else "（" + "／".join(self.ids) + "）*"
        if self.kind == "group":
            text = "(" + ", ".join(c.describe(0) for c in self.children) + ")"
        else:
            text = self.tag + "".join(f".{c}" for c in sorted(self.classes))
            if self.itype:
                text += f"[type={self.itype}]"
            text += "".join(f"[{h}]" for h in sorted(self.hooks))
            if depth and self.children:
                text += " > " + ", ".join(c.describe(0) for c in self.children)
        return text + ("*" if self.repeat else "") + ("?" if self.optional else "")


def build_specs(children):
    out = []
    for ch in children:
        if isinstance(ch, str):
            out.extend(Spec("any", ids=[i.strip() for i in m.group(2).split(",")] if m.group(2) else None) for m in RAW_TOKEN.finditer(ch))
            continue
        repeat, optional = ch.has_attr("data-each"), ch.has_attr("data-if")
        if ch.tag == "j-group":
            out.append(Spec("group", children=build_specs(ch.children), repeat=repeat, optional=optional))
            continue
        classes = frozenset(TOKEN.sub(" ", ch.attr("class") or "").split())
        itype = None
        if ch.tag == "input":
            raw = ch.attr("type")
            itype = "text" if raw is None else (None if "{{" in raw else raw)
        hooks = frozenset(k for k, _ in ch.attrs if HOOK_ATTR.match(k))
        out.append(Spec("elem", ch.tag, classes, itype, hooks, build_specs(ch.children), repeat, optional))
    return out


class Snippet:
    def __init__(self, sid, name, group, meta, body):
        self.id, self.name, self.group = sid, name, group
        self.base = sid.split(":")[0]
        self.purpose, self.slots, self.demos = "", {}, []
        for line in (ln.strip() for ln in meta.strip().splitlines()):
            if line.startswith("用途："):
                self.purpose = line[3:]
            elif line.startswith("slot "):
                m = SLOT_RE.match(line)
                if not m:
                    raise ValueError(f"{sid}：無法解析欄位宣告「{line}」")
                self.slots[m.group(1)] = Slot(m.group(1), bool(m.group(2)), bool(m.group(3)), m.group(4), m.group(5))
            elif line.startswith("demo:"):
                self.demos.append(json.loads(line[5:]))
        parser = TemplateParser()
        parser.feed(body.strip())
        self.tree = parser.root
        self.root = next(c for c in self.tree.children if isinstance(c, TNode))
        self.spec = build_specs([self.root])[0]
        # 用來認出頁面上哪個元素是這個元件：根元素的固定 class；沒有 class 時用掛勾屬性。
        self.sig = set(self.spec.classes) or {f"[{h}]" for h in self.spec.hooks if h.startswith("data-")}


_SNIPPETS = None


def load_snippets():
    global _SNIPPETS
    if _SNIPPETS is None:
        text = SNIPPETS.read_text(encoding="utf-8")
        _SNIPPETS = {m.group(1): Snippet(*m.groups()) for m in TEMPLATE_RE.finditer(text)}
    return _SNIPPETS


def is_empty(value):
    return value is None or value is False or value == "" or value == [] or value == {}


def truthy(value):
    return not is_empty(value) and str(value).lower() not in {"false", "0", "no"}


def as_text(value):
    return "" if is_empty(value) else "true" if value is True else str(value)


def validate(slots, values, path=""):
    errors = []
    if not isinstance(values, dict):
        return [f"{path or '值'} 要是物件"]
    for key in values:
        if key not in slots:
            errors.append(f"{path}{key}：沒有這個欄位（可用：{'、'.join(slots)}）")
    for slot in slots.values():
        value = values.get(slot.name)
        if is_empty(value):
            if not slot.optional and slot.default is None:
                errors.append(f"{path}{slot.name}：必填。{slot.desc}")
            continue
        if slot.is_list:
            if not isinstance(value, list):
                errors.append(f"{path}{slot.name}：要是清單（用 --json 給）")
                continue
            for i, item in enumerate(value):
                if slot.fields:
                    errors += validate(slot.fields, item, f"{path}{slot.name}[{i}].")
                elif not isinstance(item, str):
                    errors.append(f"{path}{slot.name}[{i}]：要是字串")
    return errors


def render_children(children, ctx, slots):
    out, gap = [], ""
    for ch in children:
        if isinstance(ch, str):
            out.append(TOKEN.sub(lambda m: as_text(ctx.get(m.group(1))) if m.group(1) else html.escape(as_text(ctx.get(m.group(3))), quote=False), ch))
            gap = ch if not ch.strip() else ""
            continue
        name = ch.attr("data-each")
        if name:
            items = ctx.get(name) or []
            slot = slots.get(name)
            fields = slot.fields if slot and slot.fields else {}
            copies = []
            for item in items if isinstance(items, list) else [items]:
                # 項目沒給的欄位要遮住外層同名值，避免重複的 id 漏到每一項。
                sub = dict(ctx, **{f: None for f in fields})
                sub.update(item if isinstance(item, dict) else {".": item})
                copies.append(render_element(ch, sub, dict(slots, **fields)))
            out.append((gap if "\n" in gap else "").join(copies))
        else:
            out.append(render_element(ch, ctx, slots))
        gap = ""
    return "".join(out)


def render_element(node, ctx, slots):
    cond = node.attr("data-if")
    if cond is not None and not truthy(ctx.get(cond)):
        return ""
    if node.tag == "j-group":
        return render_children(node.children, ctx, slots)
    parts = [node.tag]
    for name, value in node.attrs:
        if name in {"data-each", "data-if"}:
            continue
        flag = re.fullmatch(r"\{\{(\w+)\}\}", name)
        if flag:
            if truthy(ctx.get(flag.group(1))):
                parts.append(flag.group(1))
            continue
        if name.startswith("?"):
            when, name = name[1:].split(".", 1)
            if not truthy(ctx.get(when)):
                continue
        if value is None:
            parts.append(name)
            continue
        whole = re.fullmatch(r"\{\{\s*([\w.]+)\s*\}\}", value)
        if whole and is_empty(ctx.get(whole.group(1))):
            continue
        text = TOKEN.sub(lambda m: as_text(ctx.get(m.group(1) or m.group(3))), value)
        if name == "class":
            text = " ".join(text.split())
            if not text:
                continue
        parts.append(f'{name}="{html.escape(text, quote=True)}"')
    start = "<" + " ".join(parts) + ">"
    if node.tag in VOID:
        return start
    return start + render_children(node.children, ctx, slots) + f"</{node.tag}>"


def render(snippet, values):
    ctx = {k: s.default for k, s in snippet.slots.items() if s.default is not None}
    ctx.update({k: v for k, v in values.items() if not is_empty(v)})
    out = render_children(snippet.tree.children, ctx, snippet.slots)
    return "\n".join(line.rstrip() for line in out.splitlines() if line.strip())


def element_children(node):
    return [c for c in node.children if c.tag not in {"script", "template"}]


def features(node):
    return set(node.classes) | {f"[{k}]" for k in node.attrs if k.startswith("data-")}


def spec_ok(spec, node, snippets):
    if spec.tag != node.tag or not spec.classes <= set(node.classes):
        return False
    if spec.itype and (node.attrs.get("type") or "text") != spec.itype:
        return False
    if any(h not in node.attrs for h in spec.hooks):
        return False
    return len(element_children(node)) in set(seq_ends(spec.children, element_children(node), 0, snippets))


def seq_ends(specs, nodes, pos, snippets):
    if not specs:
        yield pos
        return
    for end in set(item_ends(specs[0], nodes, pos, snippets)):
        yield from seq_ends(specs[1:], nodes, end, snippets)


def item_ends(spec, nodes, pos, snippets):
    if spec.optional or spec.kind == "any":
        yield pos
    frontier, seen = {pos}, set()
    while frontier:
        nxt = {e for p in frontier for e in once_ends(spec, nodes, p, snippets) if e > p} - seen
        yield from nxt
        seen |= nxt
        frontier = nxt if spec.repeat else set()


def once_ends(spec, nodes, pos, snippets):
    if spec.kind == "elem":
        if pos < len(nodes) and spec_ok(spec, nodes[pos], snippets):
            yield pos + 1
    elif spec.kind == "group":
        yield from seq_ends(spec.children, nodes, pos, snippets)
    else:
        yield pos
        allowed = [s for s in snippets.values() if s.base in spec.ids or s.id in spec.ids] if spec.ids else None
        for end in range(pos, len(nodes)):
            if allowed is not None and not any(s.sig <= features(nodes[end]) and s.spec.tag == nodes[end].tag for s in allowed):
                return
            yield end + 1


def find_component(node, snippets):
    """回傳這個元素應該對應的元件（根 class 最多的那幾個變體），不是元件時回傳空清單。"""
    feats = features(node)
    cands = [s for s in snippets.values() if s.sig and s.sig <= feats]
    if not cands:
        return []
    best = max(len(s.sig) for s in cands)
    return [s for s in cands if len(s.sig) == best]


def check_structure(nodes, where, rep, snippets):
    # E24 每個元件的標籤、class 與子元素順序要和規格一樣；文字與 is-*、accent-*、app-* 狀態不比。
    for n in nodes:
        cands = find_component(n, snippets)
        if cands and not any(spec_ok(s.spec, n, snippets) for s in cands):
            ids = "／".join(s.id for s in cands)
            want = "；".join(f"{s.id}：{s.spec.describe()}" for s in cands)
            label = n.tag + "".join(f".{c}" for c in n.classes)
            rep.err(f"{where}:{n.line}", "E24", f"<{label}> 的結構不符合 {ids}（規格 {want}）。用 jerry-ui.py snippet {cands[0].id} 重新產生")


def check_html(path, rep, lib, catalog=False, template=False):
    """catalog：元件總表，只查 class 與 style；template：骨架，允許 {{…}} 佔位。"""
    src = path.read_text(encoding="utf-8")
    tb = TreeBuilder()
    tb.feed(src)
    nodes = list(tb.root.walk())[1:]
    where = str(path)

    # E15 class 只能來自元件庫，專案自訂一律 app- 開頭
    unknown = sorted({c for n in nodes for c in n.classes if c not in lib and not c.startswith(APP_PREFIX)})
    if unknown:
        rep.err(where, "E15", "不在元件庫的 class（專案自訂請用 app- 開頭並寫在 app.css）：" + "、".join(unknown))

    # E13 E14 不寫內嵌樣式
    if any(n.tag == "style" for n in nodes):
        rep.err(where, "E13", "不可用 <style>，專案樣式寫在 app.css")
    for n in nodes:
        style = n.attrs.get("style")
        if style is not None and not (METER_STYLE.match(style) and n.parent is not None and n.parent.has("meter")):
            rep.err(f"{where}:{n.line}", "E14", f"不可用 style 屬性（唯一例外是 .meter > span 的 --value）：{style}")

    check_structure(nodes, where, rep, load_snippets())

    if catalog:
        return

    # E20 佔位未替換
    if not template and "{{" in src:
        rep.err(where, "E20", "還有未替換的 {{…}} 佔位")

    html = next((n for n in nodes if n.tag == "html"), None)
    lang = (html.attrs.get("lang") if html else "") or ""
    in_locale_dir = any(p.lower() in {"en", "zh-hans", "ja"} for p in path.parts)
    if not lang.startswith("zh-Hant") and not in_locale_dir:
        rep.err(where, "E10", f"<html lang> 要是 zh-Hant-TW（目前：{lang or '未設定'}）")

    # E11 E12 樣式表只有 jerry-ui.css 與 app.css，且 jerry-ui.css 在前
    sheets = [n.attrs.get("href", "") for n in nodes if n.tag == "link" and "stylesheet" in (n.attrs.get("rel") or "")]
    names = [Path(h.split("?")[0]).name for h in sheets]
    if "jerry-ui.css" not in names:
        rep.err(where, "E11", "沒有載入 jerry-ui.css")
    elif "app.css" in names and names.index("app.css") < names.index("jerry-ui.css"):
        rep.err(where, "E11", "app.css 要在 jerry-ui.css 之後載入")
    extra = [h for h, nm in zip(sheets, names) if nm not in {"jerry-ui.css", "app.css"}]
    if extra:
        rep.err(where, "E12", "不可載入其他樣式表或外部字體：" + "、".join(extra))
    scripts = [Path(n.attrs.get("src", "").split("?")[0]).name for n in nodes if n.tag == "script" and n.attrs.get("src")]
    if "jerry-ui.js" not in scripts:
        rep.err(where, "E11", "沒有載入 jerry-ui.js")

    # E18 標記圖
    if not any(n.tag == "img" and n.has("jerry-mark") and n.attrs.get("src", "").split("?")[0].endswith("jerry.png") for n in nodes):
        rep.err(where, "E18", '缺少 <img class="jerry-mark" src="…/jerry.png">')

    # E19 對話框的退回機制
    if any(n.tag == "dialog" for n in nodes) and not any("has-dialog" in s for s in tb.scripts):
        rep.err(where, "E19", "用了 <dialog>，<head> 要放 has-dialog 內嵌腳本")

    # E16 頁面組成
    body = next((n for n in nodes if n.tag == "body"), None)
    wrap = next((c for c in body.children if c.has("wrap")), None) if body else None
    masthead = None
    if wrap is None:
        rep.err(where, "E16", "<body> 底下要有 div.wrap")
    else:
        order = [c for c in wrap.children if c.tag in {"header", "main", "footer"}]
        kinds = ["top" if c.has("top") else "masthead" if c.has("masthead") else c.tag if c.tag != "footer" else ("foot" if c.has("site-foot") else "footer") for c in order]
        masthead = next((c for c in order if c.has("masthead")), None)
        expected = ["top", "masthead", "main", "foot"] if masthead else ["top", "main", "foot"]
        if kinds != expected:
            rep.err(where, "E16", f".wrap 內的區塊順序要是 {' → '.join(expected)}（目前：{' → '.join(kinds) or '無'}）")
        foot = next((c for c in order if c.has("site-foot")), None)
        if masthead:
            if not wrap.has("is-wide"):
                rep.err(where, "E16", "工具頁（有 .masthead）要用 .wrap.is-wide")
            if foot is not None and not foot.has("is-mono"):
                rep.err(where, "E16", "工具頁的頁尾要用 .site-foot.is-mono")
        else:
            if wrap.has("is-wide"):
                rep.err(where, "E16", "介紹頁（沒有 .masthead）不用 .is-wide")
            if foot is not None and foot.has("is-mono"):
                rep.err(where, "E16", "介紹頁的頁尾不用 is-mono")
            main = next((c for c in order if c.tag == "main"), None)
            first = next((c for c in main.children), None) if main else None
            if first is None or not first.has("card") or not any(n.tag == "h1" for n in first.walk()):
                rep.err(where, "E16", "介紹頁的 h1 要放在 main 的第一張 .card（首頁用 .card.hero）")
        if any(n.has("card") and n.has("hero") for n in nodes) and masthead:
            rep.err(where, "E16", ".masthead 與 .card.hero 不可同頁")

    # E17 只有一個 h1
    h1s = [n for n in nodes if n.tag == "h1"]
    if len(h1s) != 1:
        rep.err(where, "E17", f"一頁只能有一個 h1（目前 {len(h1s)} 個）")

    # E22 每個輸入元件都有標籤
    label_for = {n.attrs.get("for") for n in nodes if n.tag == "label"}
    for n in nodes:
        if n.tag not in {"input", "select", "textarea"} or n.attrs.get("type") in {"hidden", "submit", "button"}:
            continue
        if n.attrs.get("aria-label") or n.attrs.get("aria-labelledby") or n.attrs.get("id") in label_for or any(a.tag == "label" for a in n.ancestors()):
            continue
        rep.err(f"{where}:{n.line}", "E22", f"<{n.tag} id=\"{n.attrs.get('id', '')}\"> 沒有對應的 label 或 aria-label")

    # E23 結果區要通知讀屏器
    for n in nodes:
        if n.has("result") and not n.attrs.get("aria-live") and not template:
            rep.err(f"{where}:{n.line}", "E23", ".result 要加 aria-live=\"polite\"")

    if template:
        return

    # W01–W05 文案長度
    def length(node):
        return len(re.sub(r"\s+", "", node.all_text()))

    if masthead:
        for line in (n for h in h1s for n in h.children if n.tag in {"span", "em"}):
            if length(line) > 8:
                rep.warn(where, "W01", f"masthead 主標每行建議 8 字內：「{line.all_text().strip()}」")
        eyebrow = next((n for n in masthead.walk() if n.has("eyebrow")), None)
        if eyebrow and not re.fullmatch(r"[A-Z0-9 &·./-]+", eyebrow.all_text().strip()):
            rep.warn(where, "W06", f"masthead 眉題用英文大寫：「{eyebrow.all_text().strip()}」")
    elif h1s and length(h1s[0]) > 24:
        rep.warn(where, "W02", f"h1 建議 24 字內：「{h1s[0].all_text().strip()}」")
    for n in nodes:
        if (n.has("lead") or n.has("lede")) and length(n) > 80:
            rep.warn(where, "W03", f"導言建議 80 字內（目前 {length(n)} 字）")
        if n.tag == "p" and n.parent is not None and n.parent.parent is not None and n.parent.parent.has("card-heading") and length(n) > 30:
            rep.warn(where, "W04", f"卡片說明建議 30 字內：「{n.all_text().strip()}」")
        if n.has("btn") and length(n) > 10:
            rep.warn(where, "W05", f"按鈕文字建議 10 字內：「{n.all_text().strip()}」")


TOKEN_PROPS = re.compile(r"^(color|background(-color)?|border(-(top|right|bottom|left))?(-color)?|outline(-color)?|box-shadow|border-radius|font(-family|-size|-weight)?|line-height|letter-spacing|fill|stroke|accent-color)$")
KEYWORDS = {"inherit", "initial", "unset", "transparent", "none", "0", "currentcolor", "solid", "normal", "auto"}
SPACING_PROPS = re.compile(r"^(margin|padding|gap|row-gap|column-gap)(-(top|right|bottom|left|inline|block))?$")
ALLOWED_MEDIA = {"(max-width: 760px)", "(prefers-reduced-motion: reduce)"}


def check_app_css(path, rep, lib):
    css = re.sub(r"/\*.*?\*/", "", path.read_text(encoding="utf-8"), flags=re.S)
    where = str(path)
    for media in re.findall(r"@media\s*([^{]+)\{", css):
        if media.strip() not in ALLOWED_MEDIA:
            rep.err(where, "A06", f"斷點只能用 (max-width: 760px)：@media {media.strip()}")
    if re.search(r"#[0-9a-fA-F]{3,8}\b|\b(rgba?|hsla?|oklch|color-mix)\(", css):
        rep.err(where, "A01", "不可寫色碼，改用 jerry-ui 的色彩 token")
    if "!important" in css:
        rep.err(where, "A02", "不可用 !important")
    for selector, body in re.findall(r"([^{}@;]+)\{([^{}]*)\}", css):
        sel = selector.strip()
        if re.fullmatch(r"(from|to|\d+%)(\s*,\s*(from|to|\d+%))*", sel):
            continue
        for part in sel.split(","):
            used = re.findall(r"\.(-?[_a-zA-Z][\w-]*)", part)
            if not any(c.startswith(APP_PREFIX) for c in used):
                rep.err(where, "A05", f"選擇器要以 .app- class 為主體，不可改元件庫或元素的樣式：{part.strip()}")
            hit = [c for c in used if c in lib]
            if hit:
                rep.err(where, "A05", f"不可覆寫元件庫 class（{'、'.join(hit)}）：{part.strip()}")
        for decl in body.split(";"):
            if ":" not in decl:
                continue
            prop, value = (s.strip() for s in decl.split(":", 1))
            prop = prop.lower()
            rest = re.sub(r"var\(--[\w-]+(,[^)]*)?\)", " ", value)
            words = [w for w in re.split(r"[\s/,]+", rest.lower()) if w]
            if TOKEN_PROPS.match(prop) and any(w not in KEYWORDS for w in words):
                rep.err(where, "A04", f"{prop} 只能用 token：{prop}: {value}")
            elif SPACING_PROPS.match(prop) and any(w not in KEYWORDS | {"auto"} for w in words):
                rep.warn(where, "W10", f"間距建議用 --space-*：{prop}: {value}")


def cmd_init(args):
    dest = Path(args.dir)
    dest.mkdir(parents=True, exist_ok=True)
    for name, src in FIXED.items():
        target = dest / name
        if target.exists() and not filecmp.cmp(src, target, shallow=False):
            if args.force:
                shutil.copyfile(src, target)
                print(f"已覆寫：{target}")
            else:
                print(f"略過：{target} 已存在且內容不同（確認要換成樣板版本再加 --force）")
        elif target.exists():
            print(f"已是最新：{target}")
        else:
            shutil.copyfile(src, target)
            print(f"已複製：{target}")
    if not args.page:
        return 0
    # 骨架與專案樣式是專案自己的檔案，已存在就不碰，--force 也不覆寫。
    index = dest / "index.html"
    if index.exists():
        print(f"略過：{index} 已存在，未產生骨架")
    else:
        shutil.copyfile(PAGES[args.page], index)
        print(f"已產生骨架：{index}（替換所有 {{{{…}}}}）")
    stubs = {"app.css": "/* 專案專屬樣式：只用 .app- 開頭的 class 與 jerry-ui 的 token，規則見 templates/index.md。 */\n"}
    if args.page == "tool":
        stubs["app.js"] = "// 工具邏輯：結果用 JerryUI.setResult()、狀態用 JerryUI.setStatus()、量表用 JerryUI.setMeter()。\n"
    for name, text in stubs.items():
        target = dest / name
        if not target.exists():
            target.write_text(text, encoding="utf-8")
            print(f"已建立：{target}")
    return 0


def cmd_check(args):
    rep = Report()
    lib = library_classes()
    dest = Path(args.dir)
    if not dest.is_dir():
        print(f"錯誤：找不到目錄 {dest}", file=sys.stderr)
        return 1
    for name, src in FIXED.items():
        target = dest / name
        if not target.exists():
            rep.err(str(target), "E01", "缺少固定檔，執行 init 複製")
        elif not filecmp.cmp(src, target, shallow=False):
            rep.err(str(target), "E01", "與樣板不同：固定檔不在專案內修改，專案樣式移到 app.css 後用 init --force 換回")
    files = [Path(f) for f in args.files] or sorted(
        p for p in dest.rglob("*.html") if len(p.relative_to(dest).parts) <= 3 and not {"node_modules", "dist"} & set(p.parts)
    )
    if not files:
        rep.warn(str(dest), "W00", "沒有找到 HTML 檔")
    for f in files:
        if not f.is_file():
            rep.err(str(f), "E00", "找不到檔案")
        else:
            check_html(f, rep, lib)
    if (dest / "app.css").is_file():
        check_app_css(dest / "app.css", rep, lib)
    return rep.print()


def template_names(node, out):
    """規格內實際用到的欄位名稱。"""
    for ch in node.children:
        if isinstance(ch, str):
            out.update(m.group(1) or m.group(3) for m in TOKEN.finditer(ch))
            continue
        for name, value in ch.attrs:
            if name in {"data-each", "data-if"}:
                out.add(value)
            elif re.fullmatch(r"\{\{(\w+)\}\}", name):
                out.add(name[2:-2])
            else:
                if name.startswith("?"):
                    out.add(name[1:].split(".", 1)[0])
                out.update(m.group(1) or m.group(3) for m in TOKEN.finditer(value or ""))
        template_names(ch, out)
    return out


def declared_names(slots):
    names = set(slots)
    for slot in slots.values():
        if slot.fields:
            names |= declared_names(slot.fields)
    return names


def selftest_snippets(rep, snippets):
    where = "templates/snippets.html"
    for s in snippets.values():
        # S09 每個示範值都要通過欄位驗證，產生出來的 HTML 要符合自己的結構契約。
        if not s.demos:
            rep.err(where, "S09", f"{s.id} 沒有 demo")
        for i, demo in enumerate(s.demos, 1):
            for e in validate(s.slots, demo):
                rep.err(where, "S09", f"{s.id} 第 {i} 組 demo：{e}")
            tb = TreeBuilder()
            tb.feed(render(s, demo))
            first = next(iter(tb.root.children), None)
            if first is None or not spec_ok(s.spec, first, snippets):
                rep.err(where, "S09", f"{s.id} 第 {i} 組 demo 產生的 HTML 不符合自己的結構")
        # S10 宣告的欄位都要用到，用到的欄位都要宣告。
        used = template_names(s.tree, set()) - {"."}
        declared = declared_names(s.slots)
        for name in sorted(used - declared):
            rep.err(where, "S10", f"{s.id} 用了沒宣告的欄位 {name}")
        for name in sorted(declared - used):
            rep.err(where, "S10", f"{s.id} 宣告了沒用到的欄位 {name}")
        if s.group not in GROUP_ORDER:
            rep.err(where, "S10", f"{s.id} 的 data-group「{s.group}」不在 {GROUP_ORDER}")


def build_catalog(snippets):
    version = re.search(r"版本：([\d.]+)", SNIPPETS.read_text(encoding="utf-8")).group(1)
    groups = [g for g in GROUP_ORDER if any(s.group == g for s in snippets.values())]
    out = [
        "<!doctype html>",
        '<html lang="zh-Hant-TW">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>Jerry UI 元件總表</title>",
        "<!--",
        f"  元件總表 {version}：由 jerry-ui.py build 從 snippets.html 產生，不要手改；要改元件改 snippets.html 再 build。",
        "  每個元件以「▼ 編號」註解開頭、「▲ 編號」註解結尾，內容就是 jerry-ui.py snippet <編號> --demo 的輸出。",
        "  直接用瀏覽器開這支檔案即可目視比對；jerry-ui-visual.py 以這支檔案做幾何與互動測試。",
        "-->",
        '<script>if (typeof HTMLDialogElement === "function") document.documentElement.classList.add("has-dialog");</script>',
        '<link rel="stylesheet" href="jerry-ui.css">',
        '<script src="jerry-ui.js" defer></script>',
        "</head>",
        "<body>",
        render(snippets["B2:skip"], {}),
        '<div class="wrap is-wide">',
        indent(render(snippets["L2"], {"mark": "J", "name": "JERRY UI", "end": render(snippets["L2:pill"], {"text": f"SPEC {version}"})}), 1),
        '  <main id="main">',
        '    <div class="stack">',
        indent(render(snippets["A4"], {"label": "元件分類", "links": [{"href": f"#g-{i}", "text": g} for i, g in enumerate(groups, 1)]}), 3),
    ]
    for i, group in enumerate(groups, 1):
        boxed = group in GROUPS_IN_CARD
        out.append(f'      <section class="card is-roomy" id="g-{i}" aria-labelledby="g-{i}-title">' if boxed else f'      <section id="g-{i}" aria-labelledby="g-{i}-title">')
        out.append(f'        <h2 id="g-{i}-title">{group}</h2>')
        out.append('        <div class="stack">')
        for s in (s for s in snippets.values() if s.group == group):
            for k, demo in enumerate(s.demos):
                label = s.id if k == 0 else f"{s.id} 變體 {k + 1}"
                out.append(f'          <p class="eyebrow">{html.escape(label)} · {html.escape(s.name)}</p>')
                out.append(f"          <!-- ▼ {s.id} {s.name} -->")
                out.append(indent(render(s, demo), 5))
                out.append(f"          <!-- ▲ {s.id} -->")
        out.append("        </div>")
        out.append("      </section>")
    out += [
        "    </div>",
        "  </main>",
        indent(render(snippets["L3:mono"], {"text": "Jerry UI · 元件總表 · 由 snippets.html 產生"}), 1),
        "</div>",
        render(snippets["M1"], {"src": "../assets/jerry.png"}),
        "</body>",
        "</html>",
        "",
    ]
    return "\n".join(out)


def indent(text, level):
    pad = "  " * level
    return "\n".join(pad + line for line in text.splitlines())


def cmd_snippet(args):
    snippets = load_snippets()
    if not args.id:
        for group in GROUP_ORDER:
            for s in (s for s in snippets.values() if s.group == group):
                print(f"{s.id:<14}{s.name:<10}{s.purpose}")
        return 0
    s = snippets.get(args.id)
    if s is None:
        print(f"錯誤：沒有元件 {args.id}；不給編號可列出全部", file=sys.stderr)
        return 1
    if args.info:
        print(f"{s.id} {s.name}：{s.purpose}")
        for slot in s.slots.values():
            mark = ("[]" if slot.is_list else "") + ("?" if slot.optional else "")
            default = f"（預設 {slot.default}）" if slot.default is not None else ""
            print(f"  {slot.name}{mark}{default}：{slot.desc}")
        for demo in s.demos:
            print("  demo: " + json.dumps(demo, ensure_ascii=False))
        return 0
    values = dict(s.demos[0]) if args.demo else {}
    if args.json:
        raw = Path(args.json[1:]).read_text(encoding="utf-8") if args.json.startswith("@") else args.json
        values.update(json.loads(raw))
    for item in args.set or []:
        if "=" not in item:
            print(f"錯誤：--set 要寫成 欄位=值：{item}", file=sys.stderr)
            return 1
        key, value = item.split("=", 1)
        values[key] = value
    errors = validate(s.slots, values)
    if errors:
        for e in errors:
            print(f"錯誤：{s.id} {e}", file=sys.stderr)
        return 1
    out = render(s, values)
    # 原始 HTML 欄位放進來的元件也要合規格，產生時就擋下。
    rep, tb = Report(), TreeBuilder()
    tb.feed(out)
    check_structure(list(tb.root.walk())[1:], "產生結果", rep, snippets)
    if rep.errors:
        for line in rep.errors:
            print(line, file=sys.stderr)
        return 1
    print(indent(out, args.indent) if args.indent else out)
    return 0


def cmd_build(args):
    text = build_catalog(load_snippets())
    current = CATALOG.read_text(encoding="utf-8") if CATALOG.exists() else ""
    if args.check:
        print("元件總表是最新的" if text == current else "元件總表與 snippets.html 不同步，執行 jerry-ui.py build")
        return 0 if text == current else 1
    if text != current:
        CATALOG.write_text(text, encoding="utf-8")
        print(f"已產生：{CATALOG}")
    else:
        print("元件總表是最新的")
    return 0


def cmd_selftest(_args):
    rep = Report()
    lib = library_classes()
    snippets = load_snippets()
    selftest_snippets(rep, snippets)
    if build_catalog(snippets) != CATALOG.read_text(encoding="utf-8"):
        rep.err("templates/components.html", "S08", "與 snippets.html 不同步，執行 jerry-ui.py build")
    check_html(CATALOG, rep, lib, catalog=True)
    for page in PAGES.values():
        check_html(page, rep, lib, template=True)

    index = (TPL / "index.md").read_text(encoding="utf-8")
    catalog = CATALOG.read_text(encoding="utf-8")
    # 只看「## 元件」一節的表格：其他節會提到檔名與規則代號。
    components = index.split("\n## 元件\n", 1)[-1].split("\n## ", 1)[0]
    documented = {b for b in re.findall(r"`[^`]*`", components) if "JerryUI" not in b}
    documented = {c for block in documented for c in re.findall(r"\.(-?[_a-zA-Z][\w-]*)", block)}
    internal = {"has-dialog"}
    for c in sorted(lib - documented - internal):
        rep.err("templates/index.md", "S01", f"元件庫 class .{c} 沒寫進索引")
    for c in sorted(documented - lib):
        rep.err("templates/index.md", "S02", f"索引寫了 .{c}，但 jerry-ui.css 沒有")
    used = set(re.findall(r'class="([^"]*)"', catalog))
    used = {c for block in used for c in block.split()}
    for c in sorted(lib - used - internal):
        rep.err("templates/snippets.html", "S03", f".{c} 沒有出現在任何 demo（總表看不到）")
    ids = set(re.findall(r"^\| ([A-Z]\d+) \|", components, flags=re.M))
    bases = {s.base for s in snippets.values()}
    for i in sorted(ids - bases - {"T1", "B1"}):
        rep.err("templates/snippets.html", "S04", f"索引的 {i} 沒有規格")
    for i in sorted(bases - ids):
        rep.err("templates/index.md", "S05", f"規格的 {i} 不在索引")
    variants = set(re.findall(r"`([A-Z]\d+(?::[\w-]+)?)`", components))
    for i in sorted(set(snippets) - variants):
        rep.err("templates/index.md", "S05", f"規格的 {i} 沒寫進索引的「規格」欄")
    for i in sorted(v for v in variants - set(snippets) if ":" in v or v not in ids):
        rep.err("templates/index.md", "S05", f"索引寫了 {i}，但 snippets.html 沒有")
    css_ids = set(re.findall(r"/\* =+ ([A-Z]\d+) ", FIXED["jerry-ui.css"].read_text(encoding="utf-8")))
    for i in sorted(ids - css_ids):
        rep.err("templates/jerry-ui.css", "S06", f"索引的 {i} 在 CSS 沒有對應的區段標題")
    versions = {
        "jerry-ui.css": re.search(r"版本：([\d.]+)", FIXED["jerry-ui.css"].read_text(encoding="utf-8")),
        "jerry-ui.js": re.search(r"版本：([\d.]+)", FIXED["jerry-ui.js"].read_text(encoding="utf-8")),
        "index.md": re.search(r"版本：([\d.]+)", index),
        "snippets.html": re.search(r"版本：([\d.]+)", SNIPPETS.read_text(encoding="utf-8")),
    }
    found = {k: v.group(1) if v else None for k, v in versions.items()}
    if len(set(found.values())) != 1 or None in found.values():
        rep.err("templates", "S07", f"版本號不一致：{found}")
    return rep.print()


def main():
    parser = argparse.ArgumentParser(description="Jerry UI 元件庫：產生元件、複製樣板與檢查漂移")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_snip = sub.add_parser("snippet", help="依規格產生元件 HTML")
    p_snip.add_argument("id", nargs="?", help="元件編號，例如 F4、F2:select；不給時列出全部")
    p_snip.add_argument("--set", action="append", metavar="欄位=值", help="設定文字欄位，可重複")
    p_snip.add_argument("--json", metavar="JSON|@檔案", help="以 JSON 設定欄位（清單欄位用這個）")
    p_snip.add_argument("--demo", action="store_true", help="以示範值為底，再套 --set／--json")
    p_snip.add_argument("--info", action="store_true", help="列出欄位與示範值")
    p_snip.add_argument("--indent", type=int, default=0, metavar="N", help="每行前面加 N 層縮排（兩個空白一層）")
    p_init = sub.add_parser("init", help="複製固定檔與頁面骨架")
    p_init.add_argument("dir", help="專案的靜態目錄")
    p_init.add_argument("--page", choices=sorted(PAGES), help="另外產生頁面骨架")
    p_init.add_argument("--force", action="store_true", help="固定檔內容不同時覆寫")
    p_check = sub.add_parser("check", help="檢查專案頁面")
    p_check.add_argument("dir", help="專案的靜態目錄")
    p_check.add_argument("files", nargs="*", help="要檢查的 HTML 檔")
    p_build = sub.add_parser("build", help="由規格重新產生元件總表")
    p_build.add_argument("--check", action="store_true", help="只比對，不寫檔")
    sub.add_parser("selftest", help="檢查元件庫本身")
    args = parser.parse_args()
    return {"snippet": cmd_snippet, "init": cmd_init, "check": cmd_check, "build": cmd_build, "selftest": cmd_selftest}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
