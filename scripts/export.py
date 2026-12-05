"""Export an editable SVG and its supplied local raster assets to PDF and PNG."""
import argparse
import base64
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
from urllib.parse import unquote, urlsplit
from xml.dom import minidom
from xml.parsers.expat import ExpatError
import zlib

from svg_source import static_xml

SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"
XML_NS = "http://www.w3.org/XML/1998/namespace"


def run(*command):
    call = subprocess.run(command, capture_output=True, text=True, timeout=60)
    if call.returncode:
        raise ValueError(f"{command[0]} exited {call.returncode}: {call.stderr.strip()[:1500]}")
    return call.stdout.strip()


def dimensions(svg):
    root = svg.documentElement
    if root.localName != "svg" or root.namespaceURI != "http://www.w3.org/2000/svg" or svg.doctype:
        raise ValueError("provide a standalone SVG without a DOCTYPE")
    units = {"": 1, "px": 1, "in": 96, "cm": 96/2.54, "mm": 96/25.4, "pt": 96/72, "pc": 16}
    size = []
    for name in ("width", "height"):
        match = re.fullmatch(r"\s*(\d+(?:\.\d+)?|\.\d+)\s*([a-z]*)\s*", root.getAttribute(name))
        size.append(float(match[1]) * units[match[2]] if match and match[2] in units else None)
    if None in size:
        viewbox = list(map(float, re.split(r"[ ,\s]+", root.getAttribute("viewBox").strip())))
        if len(viewbox) != 4 or any(not math.isfinite(n) for n in viewbox) or min(viewbox[2:]) <= 0:
            raise ValueError("explicit dimensions or a valid viewBox are required")
        ratio = viewbox[2] / viewbox[3]
        if size == [None, None]:
            size = viewbox[2:]
        elif size[0] is None:
            size[0] = size[1] * ratio
        else:
            size[1] = size[0] / ratio
    if not all(math.isfinite(value) and value > 0 for value in size):
        raise ValueError("nonfinite or zero canvas")
    return size


def png_resolution(path, dpi, target):
    raw = path.read_bytes()
    if raw[:8] != b"\x89PNG\r\n\x1a\n" or raw[12:16] != b"IHDR":
        raise ValueError("export is not PNG")
    width, height = struct.unpack(">II", raw[16:24])
    if any(abs(got - want) > 1 for got, want in zip((width, height), target)):
        raise ValueError(f"PNG dimensions {width} × {height} differ from target {target}")
    ppm = round(dpi / 0.0254)
    body = b"pHYs" + struct.pack(">IIB", ppm, ppm, 1)
    phys = struct.pack(">I", 9) + body + struct.pack(">I", zlib.crc32(body))
    chunks = [raw[:8]]
    offset = 8
    while offset < len(raw):
        length, kind = struct.unpack(">I4s", raw[offset:offset+8])
        end = offset + length + 12
        if end > len(raw):
            raise ValueError("truncated PNG")
        if kind != b"pHYs":
            chunks.append(raw[offset:end])
        if kind == b"IHDR":
            chunks.append(phys)
        offset = end
    path.write_bytes(b"".join(chunks))
    return [width, height]


def raster_type(data):
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "image/webp"
    raise ValueError("use a supplied PNG, JPEG, GIF, or WebP raster file")


def embed_preview_images(document, directory):
    """Resolve supplied local images into a preview copy without editing the source."""
    assets = {}
    for node in document.getElementsByTagNameNS(SVG_NS, "image"):
        href = node.getAttributeNode("href")
        xlink = node.getAttributeNodeNS(XLINK_NS, "href")
        attribute = href if href is not None else xlink
        if attribute is None:
            continue
        ref = attribute.value.strip()
        if not ref or ref.startswith("#") or ref.lower().startswith("data:"):
            continue
        url = urlsplit(ref)
        if url.scheme or url.netloc or url.query or url.fragment or not url.path:
            raise ValueError(f"Image must be a supplied local raster file: {ref}")
        ancestor = node
        while ancestor.nodeType == ancestor.ELEMENT_NODE:
            if ancestor.getAttributeNS(XML_NS, "base"):
                raise ValueError(f"Resolve xml:base locally before exporting the image: {ref}")
            ancestor = ancestor.parentNode
        relative = Path(unquote(url.path, errors="strict"))
        path = (directory / relative).resolve()
        if relative.is_absolute() or not path.is_relative_to(directory):
            raise ValueError(f"Image must be inside the source SVG directory: {ref}")
        if not path.is_file():
            raise ValueError(f"Missing linked image: {ref}")
        if path not in assets:
            data = path.read_bytes()
            try:
                mime = raster_type(data)
            except ValueError as exc:
                raise ValueError(f"Unsupported linked image {ref}: {exc}") from exc
            entry = {"path": path.relative_to(directory).as_posix(), "sha256": hashlib.sha256(data).hexdigest(),
                     "media_type": mime}
            uri = "data:" + mime + ";base64," + base64.b64encode(data).decode("ascii")
            assets[path] = (uri, entry)
        uri = assets[path][0]
        attribute.value = uri
        if href is not None and xlink is not None:
            xlink.value = uri
    return [entry for _, entry in assets.values()]


def export(source, prefix, dpi, backend):
    content = source.read_bytes()
    document = minidom.parseString(static_xml(content))
    width, height = dimensions(document)
    assets = embed_preview_images(document, source.parent)
    target = [round(width * dpi / 96), round(height * dpi / 96)]
    if min(target) < 1 or max(target) > 16000 or math.prod(target) > 40000000:
        raise ValueError(f"unsupported raster size: {target}")
    available = {"inkscape": shutil.which("inkscape"), "rsvg": shutil.which("rsvg-convert"),
                 "browser": shutil.which("node")}
    backends = list(available) if backend == "auto" else [backend]
    prefix.parent.mkdir(parents=True, exist_ok=True)
    failures = []
    with tempfile.TemporaryDirectory(prefix=".export-", dir=prefix.parent) as tmp:
        png, pdf = (Path(tmp) / f"figure.{suffix}" for suffix in ("png", "pdf"))
        render_source = source
        if assets:
            render_source = Path(tmp) / "preview-source.svg"
            render_source.write_bytes(document.toxml(encoding="utf-8"))
        for candidate in backends:
            tool = available[candidate]
            if not tool:
                failures.append(f"{candidate}: executable unavailable")
                continue
            png.unlink(missing_ok=True)
            pdf.unlink(missing_ok=True)
            try:
                if candidate == "inkscape":
                    version = run(tool, "--version")
                    run(tool, str(source), "--export-area-page", f"--export-dpi={dpi}",
                        f"--export-filename={png}")
                    run(tool, str(source), "--export-area-page", f"--export-filename={pdf}")
                elif candidate == "rsvg":
                    version = run(tool, "--version")
                    run(tool, "-w", str(target[0]), "-h", str(target[1]), "-o", str(png), str(source))
                    run(tool, "-f", "pdf", "-o", str(pdf), str(source))
                else:
                    script = Path(__file__).with_name("render_browser.cjs")
                    version = run(tool, str(script), str(render_source), str(png), str(pdf),
                                  str(width), str(height), str(dpi / 96))
                pixels = png_resolution(png, dpi, target)
                if not pdf.read_bytes().startswith(b"%PDF-"):
                    raise ValueError("export is not PDF")
            except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
                failures.append(f"{candidate}: {exc}")
                continue
            for artifact in (png, pdf):
                artifact.replace(prefix.with_name(prefix.name + artifact.suffix))
            report = {"status": "exported", "source": source.name,
                      "source_sha256": hashlib.sha256(content).hexdigest(),
                      "backend": candidate, "version": version, "png_pixels": pixels,
                      "png_dpi": dpi, "source_canvas_css_px": [width, height],
                      "linked_raster_assets": assets,
                      "embedded_preview_assets": assets if candidate == "browser" else [],
                      "checks": ["PNG signature, raster dimensions and dpi metadata", "PDF signature"]
                      + (["Chromium bounds for text carrying data-fit"] if candidate == "browser" else []),
                      "pending": ["visual inspection", "PDF page size and fonts"], "fallbacks": failures}
            prefix.with_name(prefix.name + ".export.json").write_text(
                json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            return
    raise ValueError(" | ".join(failures))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("svg", type=Path)
    parser.add_argument("prefix", type=Path, help="output path without extension")
    parser.add_argument("--dpi", type=int, default=192)
    parser.add_argument("--backend", choices=("auto", "inkscape", "rsvg", "browser"), default="auto")
    args = parser.parse_args()
    try:
        if not 36 <= args.dpi <= 1200:
            raise ValueError("dpi must be between 36 and 1200")
        export(args.svg.resolve(), args.prefix.resolve(), args.dpi, args.backend)
    except (ExpatError, OSError, ValueError) as exc:
        parser.exit(1, f"export: {exc}\n")


if __name__ == "__main__":
    main()
