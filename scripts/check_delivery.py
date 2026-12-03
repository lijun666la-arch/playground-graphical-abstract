"""Verify case identity, declared result fields and actual delivery artifacts."""
import argparse
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from compose import SVG, require
from svg_source import static_xml

TYPES = {
    "object": (dict,), "array": (list,), "string": (str,), "integer": (int,),
    "number": (int, float), "boolean": (bool,), "null": (type(None),),
}


def no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def invalid_number(value):
    raise ValueError(f"Invalid JSON number: {value}")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=no_duplicates,
                      parse_constant=invalid_number)


def pointer(obj, path):
    require(path.startswith("/"), f"Use a JSON pointer beginning with /: {path!r}")
    for component in path[1:].split("/"):
        key = component.replace("~1", "/").replace("~0", "~")
        if isinstance(obj, list):
            require(key.isascii() and key.isdigit() and str(int(key)) == key and int(key) < len(obj),
                    f"Array position unavailable: {path}")
            obj = obj[int(key)]
        else:
            require(isinstance(obj, dict) and key in obj, f"Required result field missing: {path}")
            obj = obj[key]
    return obj


def artifact(root, value, kind):
    require(isinstance(value, str) and value.strip(), f"{kind}: artifact path must be a nonempty string")
    path = (root / value).resolve()
    require(path.is_relative_to(root) and path.is_file(), f"Artifact missing or outside output root: {value}")
    data = path.read_bytes()
    require(bool(data), f"Empty artifact: {value}")
    properties = {}
    if kind in {"svg", "svg-text"}:
        svg = ET.fromstring(static_xml(data))
        require(svg.tag == f"{{{SVG}}}svg", f"Not an SVG root: {value}")
        count = sum(bool("".join(node.itertext()).strip()) for node in svg.iter(f"{{{SVG}}}text"))
        require(kind != "svg-text" or count > 0, f"SVG has no live editable text: {value}")
        properties["live_svg_text_elements"] = count
    elif kind == "png":
        require(len(data) >= 45 and data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR"
                and data[-8:-4] == b"IEND", f"Invalid PNG structure: {value}")
        pixels = [int.from_bytes(data[offset:offset+4], "big") for offset in (16, 20)]
        require(min(pixels) > 0, f"Invalid PNG dimensions: {value}")
        properties["pixels"] = pixels
    elif kind == "pdf":
        require(data.startswith(b"%PDF-") and data.rstrip().endswith(b"%%EOF"), f"Invalid PDF boundaries: {value}")
    elif kind == "json":
        read_json(path)
    else:
        require(kind == "file", f"Unknown artifact check: {kind}")
    return {"path": path.relative_to(root).as_posix(), "kind": kind, "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(), **properties}


def verify(case, result, root, fields, artifacts):
    require(isinstance(case, dict) and isinstance(result, dict), "Case and result must be JSON objects")
    require(isinstance(case.get("case_id"), str) and case["case_id"].strip()
            and result.get("case_id") == case["case_id"], "result.case_id must match case.case_id")
    contract = case.get("output_contract")
    required = contract.get("required") if isinstance(contract, dict) else None
    if isinstance(required, list) and all(isinstance(key, str) for key in required):
        absent = [key for key in required if key not in result]
        require(not absent, f"Required top-level result fields missing: {absent}")
    checked = []
    for field in fields:
        path, equals, type_name = field.rpartition("=")
        require(equals and type_name in TYPES, f"Use --field /pointer=type: {field}")
        require(type(pointer(result, path)) in TYPES[type_name], f"Wrong field type: {path} must be {type_name}")
        checked.append(path)
    output = []
    for item in artifacts:
        path, equals, kind = item.rpartition("=")
        require(equals, f"Use --artifact /pointer=kind: {item}")
        output.append(artifact(root, pointer(result, path), kind))
    return {"case_id": case["case_id"], "checked_fields": checked, "artifacts": output}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("result", type=Path)
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--field", action="append", default=[], metavar="/POINTER=TYPE")
    parser.add_argument("--artifact", action="append", default=[], metavar="/POINTER=KIND")
    args = parser.parse_args()
    try:
        root = (args.output_root or args.result.parent).resolve()
        result = verify(read_json(args.case), read_json(args.result), root, args.field, args.artifact)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except (ValueError, OSError, ET.ParseError) as exc:
        parser.exit(2, f"delivery: {exc}\n")


if __name__ == "__main__":
    main()
