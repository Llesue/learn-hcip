#!/usr/bin/env python3
"""Validate EPUB structure, XML well-formedness, links, privacy keywords, and chapter completeness."""

from __future__ import annotations

import argparse
import posixpath
import re
import zipfile
from pathlib import Path
from urllib.parse import unquote
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
EPUB = ROOT / "dist" / "hcip-datacom-study-guide.epub"

XHTML_NS = "{http://www.w3.org/1999/xhtml}"
OPF_NS = "{http://www.idpf.org/2007/opf}"
DC_NS = "{http://purl.org/dc/elements/1.1/}"
CONTAINER_NS = "{urn:oasis:names:tc:opendocument:xmlns:container}"
SVG_NS = "{http://www.w3.org/2000/svg}"

EXPECTED_DOCS = 39  # 2 front + 30 days + 2 bonus + 5 appendices
EXPECTED_TITLE = "HCIP-Datacom 30 天学习手册"

# Generic leak checks: local paths, learning-record wording and calendar dates.
FORBIDDEN_TEXT = [
    (re.compile(r"/root/"), "local absolute path under /root/"),
    (re.compile(r"/home/[^/\s]+/"), "local absolute path under /home/"),
    (re.compile(r"/Users/[^/\s]+/"), "local absolute path under /Users/"),
    (re.compile(r"/tmp/[A-Za-z0-9_.-]+"), "local temp path"),
    (re.compile(r"file://"), "local file URL"),
    (re.compile(r"\b[A-Za-z]:\\"), "Windows local path"),
    (re.compile(r"微信|学员|答题记录|得分\s*\d"), "private learning-record wording"),
    (re.compile(r"\b20\d\d-\d\d-\d\d\b"), "specific calendar date"),
]


def parse_xml(data: bytes, name: str) -> ET.Element:
    try:
        return ET.fromstring(data)
    except ET.ParseError as exc:
        raise SystemExit(f"XML parse error in {name}: {exc}") from exc


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--allow-missing",
        action="store_true",
        help="allow partial builds while chapters are still being written",
    )
    args = parser.parse_args()

    if not EPUB.exists():
        raise SystemExit(f"Missing EPUB: {EPUB}")
    with zipfile.ZipFile(EPUB) as zf:
        infos = zf.infolist()
        names = [i.filename for i in infos]
        if not infos or infos[0].filename != "mimetype":
            raise SystemExit("mimetype is not the first entry")
        if infos[0].compress_type != zipfile.ZIP_STORED:
            raise SystemExit("mimetype must be stored uncompressed")
        if zf.read("mimetype") != b"application/epub+zip":
            raise SystemExit("mimetype content is wrong")

        files = {n: zf.read(n) for n in names if not n.endswith("/")}
        container = parse_xml(files["META-INF/container.xml"], "META-INF/container.xml")
        rootfile = container.find(f".//{CONTAINER_NS}rootfile")
        if rootfile is None:
            raise SystemExit("No rootfile in container.xml")
        opf_path = rootfile.attrib["full-path"]
        opf = parse_xml(files[opf_path], opf_path)
        opf_dir = posixpath.dirname(opf_path)

        title_el = opf.find(f".//{DC_NS}title")
        title = (title_el.text or "").strip() if title_el is not None else ""
        if title != EXPECTED_TITLE:
            raise SystemExit(f"Unexpected title: {title!r}")

        manifest = {}
        for item in opf.findall(f".//{OPF_NS}manifest/{OPF_NS}item"):
            item_id = item.attrib["id"]
            href = posixpath.normpath(posixpath.join(opf_dir, unquote(item.attrib["href"])))
            manifest[item_id] = {
                "href": href,
                "media_type": item.attrib.get("media-type", ""),
                "properties": item.attrib.get("properties", "").split(),
            }
            if href not in files:
                raise SystemExit(f"Manifest item missing in archive: {href}")

        if not any("nav" in m["properties"] for m in manifest.values()):
            raise SystemExit("No manifest item with properties='nav'")
        if not any("cover-image" in m["properties"] for m in manifest.values()):
            raise SystemExit("No manifest item with properties='cover-image'")

        spine = opf.findall(f".//{OPF_NS}spine/{OPF_NS}itemref")
        for ref in spine:
            if ref.attrib["idref"] not in manifest:
                raise SystemExit(f"Spine idref not in manifest: {ref.attrib['idref']}")

        cover_href = posixpath.join(opf_dir, "cover.xhtml")
        linear_docs = [
            manifest[ref.attrib["idref"]]["href"]
            for ref in spine
            if ref.attrib.get("linear") != "no" and ref.attrib["idref"] in manifest
        ]
        chapter_docs = [href for href in linear_docs if href != cover_href]
        if len(chapter_docs) != EXPECTED_DOCS:
            msg = f"Chapter count {len(chapter_docs)} != expected {EXPECTED_DOCS}"
            if args.allow_missing:
                print(f"NOTE (partial build): {msg}")
            else:
                raise SystemExit(msg)

        # Parse every XML-family file.
        xml_docs: dict[str, ET.Element] = {}
        ids_by_doc: dict[str, set[str]] = {}
        for name, data in files.items():
            if name.endswith((".xhtml", ".opf", ".ncx", ".xml", ".svg")):
                root = parse_xml(data, name)
                xml_docs[name] = root
                ids = set()
                for el in root.iter():
                    if "id" in el.attrib:
                        if el.attrib["id"] in ids:
                            raise SystemExit(f"Duplicate id in {name}: {el.attrib['id']}")
                        ids.add(el.attrib["id"])
                ids_by_doc[name] = ids

        # Check links and asset references.
        checked = 0
        for name in files:
            if not name.endswith((".xhtml", ".svg", ".ncx")):
                continue
            root = xml_docs[name]
            for el in root.iter():
                attrs = []
                if el.tag.endswith("}a") or el.tag.endswith("}area"):
                    attrs.append("href")
                if el.tag.endswith("}img") or el.tag.endswith("}image"):
                    attrs.append("src")
                    attrs.append("{http://www.w3.org/1999/xlink}href")
                if el.tag.endswith("}link"):
                    attrs.append("href")
                if el.tag.endswith("}content"):
                    attrs.append("src")
                for attr in attrs:
                    raw = el.attrib.get(attr)
                    if not raw:
                        continue
                    if raw.startswith(("http://", "https://", "mailto:", "data:")):
                        continue
                    checked += 1
                    target, _, frag = raw.partition("#")
                    if target:
                        resolved = posixpath.normpath(posixpath.join(posixpath.dirname(name), unquote(target)))
                    else:
                        resolved = name
                    if resolved not in files:
                        raise SystemExit(f"Broken reference in {name}: {raw}")
                    if frag and resolved in ids_by_doc and unquote(frag) not in ids_by_doc[resolved]:
                        raise SystemExit(f"Broken fragment in {name}: {raw}")

        # Privacy keyword scan in text files.
        for name, data in files.items():
            if not name.endswith((".xhtml", ".opf", ".ncx", ".xml", ".css", ".svg")):
                continue
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                continue
            for pattern, label in FORBIDDEN_TEXT:
                match = pattern.search(text)
                if match:
                    raise SystemExit(f"Privacy check failed ({label}) in {name}: {match.group(0)!r}")

        # Word / character counts for linear spine documents.
        total_han = 0
        print("Chapter character counts (linear spine):")
        for href in linear_docs:
            if href not in xml_docs:
                continue
            root = xml_docs[href]
            body = root.find(f"{XHTML_NS}body")
            if body is None:
                continue
            text = "".join(body.itertext())
            han = len(re.findall(r"[\u4e00-\u9fff]", text))
            nonspace = len(re.sub(r"\s+", "", text))
            total_han += han
            print(f"  {href}: 汉字 {han:,} / 非空白字符 {nonspace:,}")
        print(f"  TOTAL 汉字: {total_han:,}")
        print(f"  Linear documents: {len(chapter_docs)} / {EXPECTED_DOCS} chapters (+ cover)")
        print(f"References checked: {checked}")
        print("EPUB validation OK")


if __name__ == "__main__":
    main()
