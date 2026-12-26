#!/usr/bin/env python3
"""Build the full EPUB 3 package from Markdown sources.

The book is organised as front matter, weekly groups (each containing daily
chapters), bonus chapters, and appendices.  The EPUB navigation document keeps
three levels: week -> chapter -> section.
"""

from __future__ import annotations

import argparse
import html
import re
import shutil
import uuid
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
BUILD = ROOT / "build"
DIST = ROOT / "dist"
OEBPS = BUILD / "_oebps"

TITLE = "HCIP-Datacom 30 天学习手册"
BOOK_ID = "urn:uuid:" + str(uuid.uuid5(uuid.NAMESPACE_OID, "hcip-datacom-30-day-study-guide-full-v1"))
LANGUAGE = "zh-CN"
EPUB_FILENAME = "hcip-datacom-study-guide.epub"
EPUB = DIST / EPUB_FILENAME

OPEN_RE = re.compile(r"^:::([A-Za-z][\w-]*)(?:[ \t]+(.+?))?[ \t]*$")
BOX_TYPES = {"key", "note", "warn", "exam", "tip", "info"}


@dataclass(frozen=True)
class Doc:
    id: str
    title: str
    src: str
    kind: str  # front | day | quiz | bonus | appendix
    target_han: int


@dataclass(frozen=True)
class Group:
    title: str
    docs: tuple[Doc, ...]


FRONT_DOCS: tuple[Doc, ...] = (
    Doc("preface", "前言 · 如何使用这本手册", "00-front/preface.md", "front", 2100),
    Doc("month-map", "全月地图", "00-front/month-map.md", "front", 2300),
)

GROUPS: tuple[Group, ...] = (
    Group(
        "第 1 周 · 基础强化",
        (
            Doc("day-01", "Day 1 · 网络模型与数据转发", "week-1/day-01.md", "day", 7200),
            Doc("day-02", "Day 2 · 子网划分与 IP 规划", "week-1/day-02.md", "day", 7200),
            Doc("day-03", "Day 3 · 交换基础：VLAN", "week-1/day-03.md", "day", 7200),
            Doc("day-04", "Day 4 · 生成树 STP / RSTP / MSTP", "week-1/day-04.md", "day", 7200),
            Doc("day-05", "Day 5 · 路由基础与静态路由", "week-1/day-05.md", "day", 7200),
            Doc("day-06", "Day 6 · ACL / NAT / DHCP / IPv6 基础", "week-1/day-06.md", "day", 7200),
            Doc("day-07", "Day 7 · 第 1 周周测与复盘", "week-1/day-07.md", "quiz", 5800),
        ),
    ),
    Group(
        "第 2 周 · OSPF 与 IS-IS",
        (
            Doc("day-08", "Day 8 · OSPF 基础", "week-2/day-08.md", "day", 7700),
            Doc("day-09", "Day 9 · OSPF LSA 详解", "week-2/day-09.md", "day", 7700),
            Doc("day-10", "Day 10 · OSPF 特殊区域与汇总", "week-2/day-10.md", "day", 7700),
            Doc("day-11", "Day 11 · OSPF 故障排查", "week-2/day-11.md", "day", 7700),
            Doc("day-12", "Day 12 · IS-IS 基础", "week-2/day-12.md", "day", 7700),
            Doc("day-13", "Day 13 · IS-IS 进阶", "week-2/day-13.md", "day", 7700),
            Doc("day-14", "Day 14 · 第 2 周周测与复盘", "week-2/day-14.md", "quiz", 5800),
        ),
    ),
    Group(
        "第 3 周 · BGP 与路由控制",
        (
            Doc("day-15", "Day 15 · BGP 基础", "week-3/day-15.md", "day", 7700),
            Doc("day-16", "Day 16 · BGP 属性", "week-3/day-16.md", "day", 7700),
            Doc("day-17", "Day 17 · BGP 选路原则", "week-3/day-17.md", "day", 7700),
            Doc("day-18", "Day 18 · 路由反射器与联邦", "week-3/day-18.md", "day", 7700),
            Doc("day-19", "Day 19 · 路由策略", "week-3/day-19.md", "day", 7700),
            Doc("day-20", "Day 20 · BGP 综合实验", "week-3/day-20.md", "day", 7700),
            Doc("day-21", "Day 21 · 第 3 周周测与复盘", "week-3/day-21.md", "quiz", 5800),
        ),
    ),
    Group(
        "第 4 周 · 广域与进阶",
        (
            Doc("day-22", "Day 22 · 组播基础", "week-4/day-22.md", "day", 7600),
            Doc("day-23", "Day 23 · MPLS 与 LDP", "week-4/day-23.md", "day", 7300),
            Doc("day-24", "Day 24 · MPLS VPN", "week-4/day-24.md", "day", 7800),
            Doc("day-25", "Day 25 · IPv6 进阶", "week-4/day-25.md", "day", 7800),
            Doc("day-26", "Day 26 · VXLAN 与 EVPN", "week-4/day-26.md", "day", 7800),
            Doc("day-27", "Day 27 · 网络自动化入门", "week-4/day-27.md", "day", 7800),
            Doc("day-28", "Day 28 · 第 4 周周测与全月复盘", "week-4/day-28.md", "quiz", 6200),
        ),
    ),
    Group(
        "冲刺阶段 · 综合与收官",
        (
            Doc("day-29", "Day 29 · 综合大实验：企业网全流程", "sprint/day-29.md", "day", 7800),
            Doc("day-30", "Day 30 · 总复盘与下一步规划", "sprint/day-30.md", "day", 5800),
        ),
    ),
    Group(
        "加餐",
        (
            Doc("bonus-a", "加餐 A · HCIA 补漏五讲", "bonus/bonus-a.md", "bonus", 10500),
            Doc("bonus-b", "加餐 B · 补丁课七讲", "bonus/bonus-b.md", "bonus", 9500),
        ),
    ),
    Group(
        "附录",
        (
            Doc("appendix-a", "附录 A · 术语总表", "appendix/appendix-a.md", "appendix", 7500),
            Doc("appendix-b", "附录 B · 易混对比", "appendix/appendix-b.md", "appendix", 5800),
            Doc("appendix-c", "附录 C · 命令速查", "appendix/appendix-c.md", "appendix", 6800),
            Doc("appendix-d", "附录 D · 高频易错点与复习路线", "appendix/appendix-d.md", "appendix", 5200),
            Doc("appendix-e", "附录 E · 考前速览", "appendix/appendix-e.md", "appendix", 5200),
        ),
    ),
)

ALL_DOCS: tuple[Doc, ...] = FRONT_DOCS + tuple(doc for group in GROUPS for doc in group.docs)
DOCS_BY_ID = {doc.id: doc for doc in ALL_DOCS}

ASSET_MEDIA = {
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".css": "text/css",
}


def preprocess_containers(text: str) -> str:
    lines = text.splitlines()
    out: list[str] = []
    i = 0
    while i < len(lines):
        m = OPEN_RE.match(lines[i])
        if not m:
            out.append(lines[i])
            i += 1
            continue
        kind, title = m.group(1), (m.group(2) or "").strip()
        j = i + 1
        while j < len(lines) and lines[j].strip() != ":::":
            j += 1
        if j >= len(lines):
            raise ValueError(f"Unclosed container ::: {kind} near line {i + 1}")
        body = "\n".join(lines[i + 1:j]).strip("\n")
        if kind == "term":
            if "|" not in title:
                raise ValueError(f"term container needs 'ABBR | Full Name': {title!r}")
            abbr, full = [x.strip() for x in title.split("|", 1)]
            block = (
                '<div class="term-card" markdown="1">\n'
                f'<div class="term-head"><span class="term-abbr">{html.escape(abbr)}</span>'
                f'<span class="term-sep"> = </span>'
                f'<span class="term-full">{html.escape(full)}</span></div>\n\n'
                f"{body}\n</div>"
            )
        elif kind in BOX_TYPES:
            title_html = f'<div class="box-title">{html.escape(title)}</div>\n\n' if title else ""
            block = (
                f'<aside class="box {kind}" markdown="1">\n'
                f"{title_html}{body}\n</aside>"
            )
        else:
            raise ValueError(f"Unknown container type: {kind}")
        out.append(block)
        i = j + 1
    return "\n".join(out)


HEADING_TABLE_RE = re.compile(
    r'(<h([23])(?:\s[^>]*)?>[^\n]*?</h\2>\s*)(<table>.*?</table>)',
    flags=re.DOTALL,
)
MAX_KEEP_TOGETHER_ROWS = 12


def wrap_heading_tables(body: str) -> str:
    """Keep a section heading together with a small table directly below it.

    Long tables must remain splittable across pages, so only tables with at
    most MAX_KEEP_TOGETHER_ROWS rows are wrapped.
    """

    def replace(match: re.Match[str]) -> str:
        heading, table = match.group(1), match.group(3)
        rows = table.count("<tr")
        if rows > MAX_KEEP_TOGETHER_ROWS:
            return match.group(0)
        return f'<div class="keep-together">\n{heading}{table}\n</div>'

    return HEADING_TABLE_RE.sub(replace, body)


TABLE_RE = re.compile(r"<table>(.*?)</table>", flags=re.DOTALL)
THEAD_RE = re.compile(r"<thead>(.*?)</thead>", flags=re.DOTALL)
TBODY_RE = re.compile(r"<tbody>(.*?)</tbody>", flags=re.DOTALL)
TH_RE = re.compile(r"<th[^>]*>(.*?)</th>", flags=re.DOTALL)
TD_RE = re.compile(r"<td>")


def clean_cell_text(cell: str) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", "", cell))
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > 18:
        text = text[:17] + "…"
    return html.escape(text, quote=True)


def add_table_labels(body: str) -> str:
    """Attach data-label attributes to table cells for the narrow-screen card layout."""

    def process_table(match: re.Match[str]) -> str:
        table_inner = match.group(1)
        thead_match = THEAD_RE.search(table_inner)
        if not thead_match:
            return match.group(0)
        labels = [clean_cell_text(c) for c in TH_RE.findall(thead_match.group(1))]
        if not labels:
            return match.group(0)

        def process_tbody(tbody_match: re.Match[str]) -> str:
            index = 0

            def repl_td(_td_match: re.Match[str]) -> str:
                nonlocal index
                label = labels[index % len(labels)]
                index += 1
                return f'<td data-label="{label}">'

            return "<tbody>" + TD_RE.sub(repl_td, tbody_match.group(1)) + "</tbody>"

        new_inner = TBODY_RE.sub(process_tbody, table_inner)
        return f"<table>{new_inner}</table>"

    return TABLE_RE.sub(process_table, body)


def inject_navigation_links(body: str) -> str:
    """Add quiz back-links and a return-to-TOC footer.

    Question paragraphs get id="qN" and answer paragraphs get id="aN" plus a
    link back to the matching question. A small footer links back to nav.xhtml.
    """

    body = re.sub(
        r'<p><strong>(\d+)\.【(单选|多选)】</strong>',
        r'<p id="q\1"><strong>\1.【\2】</strong>',
        body,
    )
    body = re.sub(
        r'<p>(<strong>(\d+)\. 答案：[^<]*</strong>.*?)</p>',
        lambda m: f'<p id="a{m.group(2)}">{m.group(1)} '
        f'<a class="back-link" href="#q{m.group(2)}">返回第 {m.group(2)} 题</a></p>',
        body,
        flags=re.DOTALL,
    )
    body += '\n<p class="back-nav"><a href="nav.xhtml#toc">返回目录</a></p>'
    return body


def markdown_to_html(md_text: str) -> tuple[str, list[dict]]:
    md = markdown.Markdown(
        extensions=["extra", "sane_lists", "md_in_html", "toc", "attr_list"],
        extension_configs={"toc": {"permalink": False, "toc_depth": "2-3"}},
        output_format="xhtml",
    )
    body = wrap_heading_tables(md.convert(preprocess_containers(md_text)))
    body = add_table_labels(body)
    body = inject_navigation_links(body)
    return body, md.toc_tokens


def xhtml_page(title: str, body: str, body_class: str | None = None) -> str:
    cls = f' class="{body_class}"' if body_class else ""
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        "<!DOCTYPE html>\n"
        '<html xmlns="http://www.w3.org/1999/xhtml" '
        'xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="zh-CN" lang="zh-CN">\n'
        "<head>\n"
        '  <meta charset="utf-8"/>\n'
        f"  <title>{html.escape(title)}</title>\n"
        '  <link rel="stylesheet" type="text/css" href="style.css"/>\n'
        "</head>\n"
        f"<body{cls}>\n{body}\n</body>\n"
        "</html>\n"
    )


def h2_tokens(tokens: list[dict]) -> list[dict]:
    result: list[dict] = []
    for token in tokens:
        if token.get("level") == 2:
            result.append(token)
        result.extend(h2_tokens(token.get("children", [])))
    return result


def clean_toc_name(name: str) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", "", name))
    return html.escape(text.strip())


def nav_link(href: str, name: str) -> str:
    return f'<a href="{html.escape(href, quote=True)}">{clean_toc_name(name)}</a>'


def build_nav(entries: list[dict], first_body_href: str) -> str:
    """entries: front docs + group entries with chapter/section children."""
    lines: list[str] = []
    lines.append(f'      <li><a href="cover.xhtml">封面</a></li>')
    for entry in entries:
        if entry["type"] == "doc":
            doc = entry["doc"]
            lines.append(f'      <li>{nav_link(doc["href"], doc["nav_title"])}</li>')
            continue
        chapters: list[str] = []
        for doc in entry["docs"]:
            if doc["toc"]:
                sections = "\n".join(
                    f'                <li>{nav_link(doc["href"] + "#" + t["id"], t["name"])}</li>'
                    for t in doc["toc"]
                )
                chapters.append(
                    f'          <li>{nav_link(doc["href"], doc["nav_title"])}\n'
                    "            <ol>\n"
                    f"{sections}\n"
                    "            </ol>\n"
                    "          </li>"
                )
            else:
                chapters.append(
                    f'          <li>{nav_link(doc["href"], doc["nav_title"])}</li>'
                )
        lines.append(
            f'      <li><span class="toc-part">{html.escape(entry["title"])}</span>\n'
            "        <ol>\n"
            + "\n".join(chapters)
            + "\n        </ol>\n"
            "      </li>"
        )
    toc = "\n".join(lines)
    body = f"""    <nav epub:type="toc" id="toc">
      <h1>目录</h1>
      <ol>
{toc}
      </ol>
    </nav>
    <nav epub:type="landmarks" id="landmarks" hidden="">
      <h2>导航</h2>
      <ol>
        <li><a epub:type="cover" href="cover.xhtml">封面</a></li>
        <li><a epub:type="toc" href="nav.xhtml#toc">目录</a></li>
        <li><a epub:type="bodymatter" href="{html.escape(first_body_href, quote=True)}">正文</a></li>
      </ol>
    </nav>"""
    return xhtml_page("目录", body)


def build_ncx(entries: list[dict]) -> str:
    counter = {"order": 0, "point": 0}

    def next_point() -> tuple[str, int]:
        counter["order"] += 1
        counter["point"] += 1
        return f"navPoint-{counter['point']}", counter["order"]

    def point(label: str, href: str, children: list[str]) -> str:
        point_id, order = next_point()
        inner = ""
        if children:
            inner = "\n" + "\n".join(children) + "\n    "
        return (
            f'    <navPoint id="{point_id}" playOrder="{order}">\n'
            f"      <navLabel><text>{clean_toc_name(label)}</text></navLabel>\n"
            f'      <content src="{html.escape(href, quote=True)}"/>{inner}</navPoint>'
        )

    points: list[str] = [point("封面", "cover.xhtml", [])]
    for entry in entries:
        if entry["type"] == "doc":
            doc = entry["doc"]
            points.append(point(doc["nav_title"], doc["href"], []))
            continue
        chapter_points: list[str] = []
        for doc in entry["docs"]:
            section_points = [
                point(t["name"], doc["href"] + "#" + t["id"], [])
                for t in doc["toc"]
            ]
            chapter_points.append(point(doc["nav_title"], doc["href"], section_points))
        first = entry["docs"][0]
        points.append(point(entry["title"], first["href"], chapter_points))
    nav_map = "\n".join(points)
    return f"""<?xml version="1.0" encoding="utf-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1" xml:lang="{LANGUAGE}">
  <head>
    <meta name="dtb:uid" content="{BOOK_ID}"/>
    <meta name="dtb:depth" content="3"/>
    <meta name="dtb:totalPageCount" content="0"/>
    <meta name="dtb:maxPageNumber" content="0"/>
  </head>
  <docTitle><text>{html.escape(TITLE)}</text></docTitle>
  <navMap>
{nav_map}
  </navMap>
</ncx>
"""


def build_opf(manifest_items: list[tuple[str, str, str, str]], spine_items: list[tuple[str, str]]) -> str:
    manifest = "\n".join(
        f'    <item id="{item_id}" href="{href}" media-type="{media_type}"'
        + (f' properties="{props}"' if props else "")
        + "/>"
        for item_id, href, media_type, props in manifest_items
    )
    spine = "\n".join(
        f'    <itemref idref="{item_id}"'
        + (f' linear="{linear}"' if linear else "")
        + "/>"
        for item_id, linear in spine_items
    )
    modified = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return f"""<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="book-id" xml:lang="{LANGUAGE}">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="book-id">{BOOK_ID}</dc:identifier>
    <dc:title>{html.escape(TITLE)}</dc:title>
    <dc:language>{LANGUAGE}</dc:language>
    <dc:description>面向零基础读者的 HCIP-Datacom 30 天学习手册：术语逐个讲、机制从来历讲起、每天配实验与自测。</dc:description>
    <dc:subject>计算机网络</dc:subject>
    <dc:subject>HCIP-Datacom</dc:subject>
    <meta property="dcterms:modified">{modified}</meta>
    <meta name="cover" content="cover-image"/>
  </metadata>
  <manifest>
{manifest}
  </manifest>
  <spine toc="ncx">
{spine}
  </spine>
</package>
"""


def make_cover_page() -> str:
    body = (
        '  <div class="cover-wrap">\n'
        '    <img class="cover-image" src="assets/cover.png" '
        'alt="HCIP-Datacom 30 天学习手册封面"/>\n'
        "  </div>"
    )
    return xhtml_page("封面", body, body_class="cover")


def clean_oebps() -> None:
    if OEBPS.exists():
        shutil.rmtree(OEBPS)
    OEBPS.mkdir(parents=True, exist_ok=True)
    (OEBPS / "assets").mkdir(parents=True, exist_ok=True)


def copy_assets() -> list[tuple[str, str, str, str]]:
    items: list[tuple[str, str, str, str]] = []
    assets_dir = SRC / "assets"
    for src_file in sorted(assets_dir.iterdir()):
        if not src_file.is_file():
            continue
        shutil.copy2(src_file, OEBPS / "assets" / src_file.name)
        media = ASSET_MEDIA.get(src_file.suffix.lower(), "application/octet-stream")
        item_id = "asset-" + re.sub(r"[^A-Za-z0-9_-]+", "-", src_file.stem)
        props = "cover-image" if src_file.name == "cover.png" else ""
        items.append((item_id, f"assets/{src_file.name}", media, props))
    return items


def write_zip(epub_path: Path) -> None:
    if epub_path.exists():
        epub_path.unlink()
    fixed_time = (2026, 12, 25, 0, 0, 0)
    with zipfile.ZipFile(epub_path, "w") as zf:
        zi = zipfile.ZipInfo("mimetype", date_time=fixed_time)
        zi.compress_type = zipfile.ZIP_STORED
        zi.external_attr = 0o644 << 16
        zf.writestr(zi, "application/epub+zip")

        container = (
            '<?xml version="1.0" encoding="utf-8"?>\n'
            '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">\n'
            "  <rootfiles>\n"
            '    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>\n'
            "  </rootfiles>\n"
            "</container>\n"
        )
        entries: list[tuple[str, bytes]] = [("META-INF/container.xml", container.encode("utf-8"))]
        for path in sorted(OEBPS.rglob("*")):
            if path.is_file():
                entries.append(
                    ("OEBPS/" + path.relative_to(OEBPS).as_posix(), path.read_bytes())
                )
        for name, data in entries:
            zi = zipfile.ZipInfo(name, date_time=fixed_time)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            zf.writestr(zi, data)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--allow-missing",
        action="store_true",
        help="build with the chapters that already exist (development only)",
    )
    args = parser.parse_args()

    clean_oebps()
    DIST.mkdir(parents=True, exist_ok=True)
    asset_items = copy_assets()

    (OEBPS / "cover.xhtml").write_text(make_cover_page(), encoding="utf-8")
    cover_png = SRC / "assets" / "cover.png"
    if not cover_png.exists():
        raise FileNotFoundError(f"Missing cover image: {cover_png}")

    entries: list[dict] = []
    doc_manifest: list[tuple[str, str, str, str]] = []
    spine_items: list[tuple[str, str]] = [("cover-page", ""), ("nav", "no")]
    rendered_ids: set[str] = set()
    missing: list[str] = []

    def render_doc(doc: Doc) -> dict | None:
        path = SRC / doc.src
        if not path.exists():
            missing.append(doc.src)
            return None
        md_text = path.read_text(encoding="utf-8")
        body, toc_tokens = markdown_to_html(md_text)
        out_name = f"{doc.id}.xhtml"
        (OEBPS / out_name).write_text(xhtml_page(doc.title, body), encoding="utf-8")
        doc_manifest.append((doc.id, out_name, "application/xhtml+xml", ""))
        spine_items.append((doc.id, ""))
        rendered_ids.add(doc.id)
        return {
            "title": doc.title,
            "nav_title": doc.title,
            "href": out_name,
            "toc": h2_tokens(toc_tokens),
        }

    for doc in FRONT_DOCS:
        rendered = render_doc(doc)
        if rendered is not None:
            entries.append({"type": "doc", "doc": rendered})

    for group in GROUPS:
        group_docs: list[dict] = []
        for doc in group.docs:
            rendered = render_doc(doc)
            if rendered is not None:
                group_docs.append(rendered)
        if group_docs:
            entries.append({"type": "group", "title": group.title, "docs": group_docs})

    if missing and not args.allow_missing:
        raise FileNotFoundError(
            "Missing chapter sources (use --allow-missing for partial preview):\n  "
            + "\n  ".join(missing)
        )

    docs_for_nav = [
        entry["doc"] for entry in entries if entry["type"] == "doc"
    ]
    first_body_href = docs_for_nav[0]["href"] if docs_for_nav else "cover.xhtml"

    shutil.copy2(BUILD / "style.css", OEBPS / "style.css")
    (OEBPS / "nav.xhtml").write_text(build_nav(entries, first_body_href), encoding="utf-8")
    (OEBPS / "toc.ncx").write_text(build_ncx(entries), encoding="utf-8")

    manifest_items: list[tuple[str, str, str, str]] = [
        ("nav", "nav.xhtml", "application/xhtml+xml", "nav"),
        ("ncx", "toc.ncx", "application/x-dtbncx+xml", ""),
        ("style", "style.css", "text/css", ""),
        ("cover-page", "cover.xhtml", "application/xhtml+xml", ""),
    ]
    manifest_items.extend(doc_manifest)
    manifest_items.extend(asset_items)
    (OEBPS / "content.opf").write_text(
        build_opf(manifest_items, spine_items), encoding="utf-8"
    )

    write_zip(EPUB)
    rendered = len(rendered_ids)
    print(f"Built {EPUB} ({EPUB.stat().st_size} bytes, {rendered}/{len(ALL_DOCS)} chapters)")


if __name__ == "__main__":
    main()
