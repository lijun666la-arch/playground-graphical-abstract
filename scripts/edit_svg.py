"""Apply guarded edits to existing SVG elements, preserving every other byte."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from xml.parsers import expat
from xml.sax.saxutils import escape

from svg_source import static_xml

ATTRIBUTE = re.compile(rb"""([^\s=<>/]+)\s*=\s*(["'])(.*?)\2""", re.DOTALL)
OPEN_TAG = re.compile(rb"""<(?:[^>"']|"[^"]*"|'[^']*')*>""")
EDITABLE_ATTRIBUTES = {
    "fill", "stroke", "stroke-width", "stroke-dasharray", "font-size",
    "font-family", "font-weight", "font-style", "opacity", "x", "y", "dx", "dy",
    "x1", "y1", "x2", "y2", "width", "height", "cx", "cy", "r", "rx", "ry",
    "transform", "d", "points", "viewBox", "marker-start", "marker-end", "class",
}
INLINE_PROPERTIES = {"fill", "stroke", "stroke-width", "stroke-dasharray", "font-size",
                     "font-weight", "font-style", "opacity", "fill-opacity", "stroke-opacity"}
CSS_VALUE = re.compile(rb"(?:#[0-9a-fA-F]+|[A-Za-z0-9.%+(), /-]+)")


def locate_inline_style(raw, entry, field):
    prop = field.removeprefix("style.")
    if prop not in INLINE_PROPERTIES:
        raise ValueError(f"Unsupported inline style property: {prop}")
    style = next((m for m in ATTRIBUTE.finditer(raw, entry["offset"], entry["open_end"])
                  if m.group(1) == b"style"), None)
    if style is None:
        raise ValueError("Select an existing inline style")
    content = style.group(3)
    if any(fragment in content for fragment in (b"/*", b"&", b"\\", b'"', b"'", b"url(")):
        raise ValueError("Use a native editor for complex inline styles")
    declarations = re.finditer(rb"(?:^|;)[ \t\r\n]*([\w-]+)\s*:\s*([^;]*)", content)
    matches = [m for m in declarations if m.group(1).decode("ascii").lower() == prop]
    if len(matches) != 1:
        raise ValueError(f"Expected one existing inline declaration: {prop}")
    match = matches[0]
    value = re.sub(rb"\s*!important\s*$", b"", match.group(2), flags=re.IGNORECASE).rstrip()
    if not CSS_VALUE.fullmatch(value):
        raise ValueError(f"Unsupported existing inline CSS value: {prop}")
    start = style.start(3) + match.start(2)
    return start, start+len(value), value.decode("ascii"), {}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def index_svg(raw):
    parse_bytes = static_xml(raw)
    parser = expat.ParserCreate("UTF-8")
    stack = []
    found = {}
    entries = []

    def start(tag, attributes):
        offset = parser.CurrentByteIndex
        opening = OPEN_TAG.match(raw, offset)
        if not opening:
            raise ValueError("Cannot locate the original start tag")
        if not entries and tag.split(":")[-1] != "svg":
            raise ValueError("Expected an SVG root")
        if stack:
            stack[-1]["children"] = True
        entry = {"tag": tag.split(":")[-1], "offset": offset, "open_end": opening.end(),
                 "self_closing": opening.group().endswith(b"/>"), "attributes": attributes,
                 "children": False, "characters": [], "ordinal": len(entries)}
        stack.append(entry)
        entries.append(entry)
        identifier = attributes.get("id")
        if identifier:
            if identifier in found:
                raise ValueError(f"Duplicate SVG ID: {identifier}")
            found[identifier] = entry

    def characters(data):
        if stack:
            stack[-1]["characters"].append(data)

    def end(_):
        entry = stack.pop()
        entry["close_start"] = parser.CurrentByteIndex

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = characters
    parser.Parse(parse_bytes, True)
    return found, entries


def locate(raw, entry, field):
    if field == "text":
        start, end = entry["open_end"], entry["close_start"]
        if entry["tag"] not in {"text", "tspan", "title", "desc"} or entry["self_closing"] \
                or entry["children"] or b"<" in raw[start:end]:
            raise ValueError("Select an existing plain-text text, tspan, title or desc")
        return start, end, "".join(entry["characters"]), {}
    if field.startswith("style."):
        return locate_inline_style(raw, entry, field)
    if field not in EDITABLE_ATTRIBUTES or field not in entry["attributes"]:
        raise ValueError(f"Select an existing supported presentation attribute, got {field}")
    for match in ATTRIBUTE.finditer(raw, entry["offset"], entry["open_end"]):
        if match.group(1).decode("utf-8") == field:
            start, end = match.span(3)
            return start, end, entry["attributes"][field], {'"': "&quot;", "'": "&apos;",
                                                               "\n": "&#10;", "\r": "&#13;", "\t": "&#9;"}
    raise ValueError(f"Could not locate attribute {field}")


def resolve(raw, by_id, elements, request):
    field, before = request["field"], request["before"]
    identifier = request.get("id")
    scope = request.get("scope_id")
    if bool(identifier) == bool(scope):
        raise ValueError("Provide exactly one of id or scope_id")
    if identifier:
        element = by_id[identifier]
        located = locate(raw, element, field)
        if located[2] != before:
            raise ValueError(f"{identifier}.{field} baseline mismatch: found {located[2]!r}")
        return element, located

    tag = request["tag"]
    container = by_id[scope]
    matches = []
    for element in elements[container["ordinal"] + 1:]:
        if element["offset"] >= container["close_start"]:
            break
        if element["tag"] != tag:
            continue
        try:
            located = locate(raw, element, field)
        except ValueError:
            continue
        if located[2] == before:
            matches.append((element, located))
    if len(matches) != 1:
        raise ValueError(f"{scope}/{tag}.{field}: expected one exact match, found {len(matches)}")
    return matches[0]


def edit(raw, requests):
    if not isinstance(requests, list) or not requests:
        raise ValueError("Need a nonempty list of edit requests")
    original, elements = index_svg(raw)
    patches = []
    seen = set()
    for request in requests:
        field = request["field"]
        before, after = request["before"], request["after"]
        origin = request["source"]
        if not isinstance(before, str) or not isinstance(after, str) or before == after:
            raise ValueError("Need distinct before/after strings")
        if field.startswith("style.") and (
            not CSS_VALUE.fullmatch(after.encode("utf-8")) or after.strip() != after
            or "url(" in after.lower() or after.lower().startswith("var(")
        ):
            raise ValueError("Use a simple literal inline CSS value")
        if not all(isinstance(origin.get(key), str) and origin[key].strip() for key in ("file", "locator")):
            raise ValueError("Need edit source.file and source.locator")
        element, (start, end, _, entities) = resolve(raw, original, elements, request)
        ordinal = element["ordinal"]
        if (ordinal, field) in seen:
            raise ValueError(f"Duplicate edit for element {ordinal}.{field}")
        seen.add((ordinal, field))
        patches.append((start, end, escape(after, entities).encode("utf-8"), ordinal, request))
    pieces, original_protected, position = [], [], 0
    for start, end, replacement, _, _ in sorted(patches, key=lambda patch: patch[:2]):
        if start < position:
            raise ValueError("Edit ranges overlap")
        unchanged = raw[position:start]
        pieces.extend((unchanged, replacement))
        original_protected.append(unchanged)
        position = end
    pieces.append(raw[position:])
    original_protected.append(raw[position:])
    updated = b"".join(pieces)
    final, final_elements = index_svg(updated)
    if final.keys() != original.keys() or len(final_elements) != len(elements):
        raise ValueError("SVG element or ID inventory changed")
    updated_ranges = []
    evidence = []
    for _, _, _, ordinal, request in patches:
        element = final_elements[ordinal]
        field = request["field"]
        start, end, actual, _ = locate(updated, element, field)
        if element["tag"] != elements[ordinal]["tag"] or actual != request["after"]:
            raise ValueError(f"Reparsed result disagrees for element {ordinal}.{field}")
        updated_ranges.append((start, end))
        evidence.append({**request, "element_index": ordinal, "element_type": element["tag"],
                         "resolved_id": element["attributes"].get("id")})
    position = 0
    protected_after = []
    for start, end in sorted(updated_ranges):
        protected_after.append(updated[position:start])
        position = end
    protected_after.append(updated[position:])
    if original_protected != protected_after:
        raise ValueError("Bytes outside the intended edits changed")
    return updated, {
        "schema": "svg-local-edit/v2", "original_sha256": sha(raw), "edited_sha256": sha(updated),
        "protected_bytes_sha256": sha(b"".join(original_protected)),
        "protected_bytes_unchanged": True, "id_count": len(final), "edits": evidence,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("baseline", "requests", "edited", "record"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    try:
        if len({p.resolve() for p in (args.baseline, args.requests, args.edited, args.record)}) != 4:
            raise ValueError("Use separate paths for source, request, edited SVG and record")
        updated, record = edit(args.baseline.read_bytes(), json.loads(args.requests.read_text(encoding="utf-8")))
        args.edited.write_bytes(updated)
        record.update(baseline=args.baseline.name, edited=args.edited.name)
        args.record.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    except (KeyError, TypeError, AttributeError, ValueError, expat.ExpatError, OSError) as exc:
        parser.exit(2, f"SVG edit failed: {exc}\n")


if __name__ == "__main__":
    main()
