#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 reports/ 下的 Markdown 报告转成手机可看的静态站点，输出到 site/。

行为：
1. 先复制 .pages-archive/reports/ 里已有的历史 html（由 workflow 从 gh-pages 分支拉取）
2. 再转换本次 reports/ 下的 .md（同名覆盖，等于更新当天报告）
3. 生成 site/index.html 报告列表（按修改时间倒序），手机浏览友好
"""
import html
import shutil
import sys
from datetime import datetime
from pathlib import Path

try:
    import markdown
except ImportError:
    sys.exit("缺少依赖，请先执行: pip install markdown")

ROOT = Path(__file__).resolve().parent
REPORTS_DIR = ROOT / "reports"
ARCHIVE_DIR = ROOT / ".pages-archive"
SITE_DIR = ROOT / "site"

CSS = """
:root { color-scheme: light dark; }
* { box-sizing: border-box; }
body { margin:0; padding:16px; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;
       line-height:1.7; color:#1f2328; background:#ffffff; }
@media (prefers-color-scheme: dark) { body { color:#e6edf3; background:#0d1117; } }
.container { max-width:860px; margin:0 auto; }
h1 { font-size:22px; border-bottom:2px solid #2f81f7; padding-bottom:8px; }
h2 { font-size:18px; margin-top:28px; }
a { color:#2f81f7; text-decoration:none; }
a:hover { text-decoration:underline; }
ul.list { list-style:none; padding:0; }
ul.list li { display:flex; justify-content:space-between; align-items:center; gap:12px;
             padding:12px 14px; margin-bottom:8px; border:1px solid #d0d7de; border-radius:8px; }
@media (prefers-color-scheme: dark) { ul.list li { border-color:#30363d; } }
ul.list li .date { color:#57606a; font-size:13px; white-space:nowrap; }
@media (prefers-color-scheme: dark) { ul.list li .date { color:#8b949e; } }
table { border-collapse:collapse; width:100%; margin:16px 0; }
th, td { border:1px solid #d0d7de; padding:8px 10px; text-align:left; font-size:14px; }
@media (prefers-color-scheme: dark) { th, td { border-color:#30363d; } }
th { background:#f6f8fa; }
@media (prefers-color-scheme: dark) { th { background:#161b22; } }
pre { background:#f6f8fa; padding:12px; border-radius:8px; overflow-x:auto; }
@media (prefers-color-scheme: dark) { pre { background:#161b22; } }
code { font-family:ui-monospace,SFMono-Regular,Menlo,monospace; }
blockquote { border-left:4px solid #2f81f7; margin:12px 0; padding:4px 14px; opacity:.9; }
.back { display:inline-block; margin-bottom:16px; font-size:14px; }
.empty { color:#57606a; padding:20px 0; }
"""


def page(title: str, body: str) -> str:
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title><style>{CSS}</style></head>
<body><div class="container">{body}</div></body></html>"""


def main() -> None:
    out = SITE_DIR / "reports"
    out.mkdir(parents=True, exist_ok=True)

    # 1) 恢复历史报告 HTML
    archived = ARCHIVE_DIR / "reports"
    restored = 0
    if archived.is_dir():
        for f in archived.glob("*.html"):
            shutil.copy2(f, out / f.name)
            restored += 1
    print(f"恢复历史报告 {restored} 篇")

    # 2) 转换本次生成的 Markdown 报告
    converted = 0
    if REPORTS_DIR.is_dir():
        for md in sorted(REPORTS_DIR.rglob("*.md"), key=lambda p: p.stat().st_mtime):
            try:
                text = md.read_text(encoding="utf-8", errors="replace")
            except OSError as exc:
                print(f"跳过 {md}: {exc}")
                continue
            body_html = markdown.markdown(
                text, extensions=["tables", "fenced_code", "nl2br", "sane_lists"]
            )
            stamp = datetime.fromtimestamp(md.stat().st_mtime).strftime("%Y%m%d-%H%M")
            rel = md.relative_to(REPORTS_DIR)
            base = str(rel.with_suffix("")).replace("/", "_").replace("\\", "_")
            name = f"{stamp}_{base}.html"
            (out / name).write_text(page(md.stem, body_html), encoding="utf-8")
            converted += 1
    print(f"本次转换 {converted} 篇报告")

    # 3) 生成首页索引
    files = sorted(out.glob("*.html"), key=lambda p: p.stat().st_mtime, reverse=True)
    if files:
        items = []
        for f in files:
            stamp = datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
            items.append(
                f'<li><a href="reports/{html.escape(f.name)}">{html.escape(f.stem)}</a>'
                f'<span class="date">{stamp}</span></li>'
            )
        listing = '<ul class="list">' + "".join(items) + "</ul>"
    else:
        listing = '<p class="empty">暂无报告。去 Actions 手动触发一次分析吧。</p>'

    index = page(
        "股票复盘报告",
        "<h1>股票复盘报告</h1>"
        "<p>每天收盘后自动生成，点开任意一篇查看 AI 分析结论。</p>"
        + listing,
    )
    (SITE_DIR / "index.html").write_text(index, encoding="utf-8")
    print(f"站点已生成: {SITE_DIR}（共 {len(files)} 篇）")


if __name__ == "__main__":
    main()
