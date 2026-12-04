"""Compose an editable scientific summary and machine-readable element ledger."""
import argparse
import csv
import hashlib
import json
import math
import re
from pathlib import Path
from xml.etree import ElementTree as ET

INK = "#132A38"
MUTED = "#49606F"
ACCENTS = ["#146B72", "#9A491E", "#55418B", "#355B96"]
PALE = ["#E1F2EF", "#F8ECE1", "#EFEBFA", "#E9EFF9"]
ROLE = {"question": "Research question", "method": "Method", "result": "Core result",
        "conclusion": "Conclusion", "context": "Context"}
EDGE = {"flow": "Directed flow", "activation": "Activation", "inhibition": "Inhibition",
        "association": "Association", "hypothesis": "Proposed relation"}
SVG = "http://www.w3.org/2000/svg"
INKSCAPE = "http://www.inkscape.org/namespaces/inkscape"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def make(parent, tag, **attrs):
    node = ET.Element(tag, {k.replace("_", "-"): str(v) for k, v in attrs.items()})
    parent.append(node)
    return node


def layer(parent, identifier, label, **attrs):
    node = make(parent, "g", id=identifier, **attrs)
    node.set("inkscape:groupmode", "layer")
    node.set("inkscape:label", label)
    return node


def rect(parent, x, y, w, h, **attrs):
    return make(parent, "rect", x=x, y=y, width=w, height=h, **attrs)


def line(parent, x1, y1, x2, y2, **attrs):
    return make(parent, "line", x1=x1, y1=y1, x2=x2, y2=y2, **attrs)


def words(parent, x, y, content, size, *, fit, color=INK, weight=400, anchor="start", **attrs):
    require(isinstance(content, str) and content.strip(), "Expected nonempty figure text")
    require("\n" not in content, "Use a list of lines for multiline labels")
    make(parent, "text", x=x, y=y, font_size=size, font_weight=weight, fill=color,
         text_anchor=anchor, data_fit=" ".join(map(str, fit)), **attrs).text = content


def box_ok(box, bounds):
    require(len(box) == 4 and all(type(v) in (int, float) and math.isfinite(v) for v in box),
            "Box must contain four finite numbers")
    x, y, w, h = box
    bx, by, bw, bh = bounds
    require(w > 0 and h > 0 and x >= bx and y >= by and x + w <= bx + bw and y + h <= by + bh,
            f"Box {box} exceeds {bounds}")


class Evidence:
    def __init__(self, base):
        self.base = base.resolve()
        self.inputs = {}
        self.elements = {}

    def path(self, filename):
        path = (self.base / filename).resolve()
        require(path.is_relative_to(self.base) and path.is_file(), f"Source file unavailable: {filename}")
        if filename not in self.inputs:
            self.inputs[filename] = hashlib.sha256(path.read_bytes()).hexdigest()
        return path

    def add(self, element, kind, source):
        require(element not in self.elements, f"Duplicate evidence ID: {element}")
        require(isinstance(source.get("locator"), str) and source["locator"].strip(),
                f"{element}: provide a precise source locator")
        self.path(source["file"])
        self.elements[element] = {"kind": kind, "source": source}


def token(identifier):
    require(isinstance(identifier, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", identifier),
            f"Invalid element ID: {identifier!r}")
    return identifier


def markers(root):
    defs = make(root, "defs")
    for kind in ("flow", "activation", "inhibition", "hypothesis"):
        mark = make(defs, "marker", id="end-" + kind, viewBox="0 0 10 10", refX=9, refY=5,
                    markerWidth=7, markerHeight=7, orient="auto")
        if kind == "inhibition":
            make(mark, "path", d="M8 0V10", stroke=INK, stroke_width=2)
        elif kind in ("activation", "hypothesis"):
            make(mark, "path", d="M1 1L9 5L1 9", fill="none", stroke=INK, stroke_width=1.5)
        else:
            make(mark, "path", d="M0 0L10 5L0 10Z", fill=INK)


def edge_style(kind):
    attrs = {"fill": "none", "stroke": INK, "stroke_width": 1.7}
    if kind in ("association", "hypothesis"):
        attrs["stroke_dasharray"] = "5 4"
    if kind != "association":
        attrs["marker_end"] = f"url(#end-{kind})"
    return attrs


def on_boundary(point, box):
    x, y = point
    a, b, w, h = box
    return (a <= x <= a+w and b <= y <= b+h
            and (x in (a, a+w) or y in (b, b+h)))


def crosses_box(start, end, box):
    """Intersect the segment with the box interior, ignoring boundary contact."""
    x, y, w, h = box
    low, high = 0, 1
    for origin, destination, left, right in ((start[0], end[0], x, x+w),
                                             (start[1], end[1], y, y+h)):
        delta = destination - origin
        if not delta:
            if not left < origin < right:
                return False
            continue
        near, far = sorted(((left-origin)/delta, (right-origin)/delta))
        low, high = max(low, near), min(high, far)
    return low < high


def diagram(group, panel, bounds, evidence, prefix):
    regions = {}
    containers = layer(group, prefix + "-regions", "Compartments")
    for row in panel.get("regions", []):
        key = token(row["id"])
        box = row["box"]
        box_ok(box, bounds)
        identifier = prefix + "-region-" + key
        parent = row.get("parent")
        if parent is not None:
            require(parent in regions, f"{key}: declare parent region before child")
            px, py, pw, ph = regions[parent]
            box_ok(box, (px+3, py+27, pw-6, ph-30))
        evidence.add(identifier, "region", row["source"])
        if parent is not None:
            evidence.elements[identifier]["parent_region"] = prefix + "-region-" + parent
        regions[key] = box
        node = make(containers, "g", id=identifier)
        rect(node, *box, rx=12, fill="#EFF5F7", stroke="#79929E", stroke_dasharray="6 4")
        words(node, box[0]+12, box[1]+21, row["label"], 13, fit=box, color=MUTED, weight=700)

    entities = {}
    nodes = layer(group, prefix + "-entities", "Entities")
    for row in panel["nodes"]:
        key = token(row["id"])
        box = row["box"]
        box_ok(box, bounds)
        if "region" in row:
            box_ok(box, regions[row["region"]])
        require(not any(min(box[0]+box[2], b[0]+b[2]) > max(box[0], b[0])
                        and min(box[1]+box[3], b[1]+b[3]) > max(box[1], b[1])
                        for b in entities.values()), f"{key}: overlapping entities")
        identifier = prefix + "-node-" + key
        evidence.add(identifier, "entity", row["source"])
        entities[key] = box
        node = make(nodes, "g", id=identifier)
        tone = row.get("tone", 0)
        require(type(tone) is int and 0 <= tone < len(ACCENTS), f"{key}: invalid tone")
        x, y, w, h = box
        if row.get("shape", "box") == "ellipse":
            make(node, "ellipse", cx=x+w/2, cy=y+h/2, rx=w/2, ry=h/2,
                 fill=PALE[tone], stroke=ACCENTS[tone], stroke_width=1.3)
            fit = (x+w*.15, y+h*.15, w*.7, h*.7)
        else:
            require(row.get("shape", "box") == "box", f"{key}: unsupported shape")
            rect(node, *box, rx=9, fill=PALE[tone], stroke=ACCENTS[tone], stroke_width=1.3)
            fit = (x+7, y+3, w-14, h-6)
        labels = row["label"] if isinstance(row["label"], list) else [row["label"]]
        require(19 * len(labels) <= fit[3], f"{key}: label exceeds box height")
        for i, label in enumerate(labels):
            words(node, x+w/2, y+h/2 + 5 + 19*(i-(len(labels)-1)/2),
                  label, 15, fit=fit, anchor="middle", weight=650)

    edges = layer(group, prefix + "-edges", "Relationships")
    group.remove(nodes)
    group.append(nodes)
    used = []
    for row in panel.get("edges", []):
        key = token(row["id"])
        identifier = prefix + "-edge-" + key
        evidence.add(identifier, "relation", row["source"])
        kind, points = row["kind"], row["points"]
        require(kind in EDGE and len(points) >= 2, f"{key}: invalid relation or route")
        for x, y in points:
            require(0 <= x <= bounds[2] and 0 <= y <= bounds[3], f"{key}: off-canvas edge")
        source_node, target_node = row["from"], row["to"]
        require(on_boundary(points[0], entities[source_node]) and on_boundary(points[-1], entities[target_node]),
                f"{key}: route endpoints must touch declared entity boxes")
        require(all(a != b and not any(crosses_box(a, b, box) for box in entities.values())
                    for a, b in zip(points, points[1:])), f"{key}: route crosses an entity or repeats a point")
        make(edges, "polyline", id=identifier, points=" ".join(f"{x},{y}" for x, y in points),
             **edge_style(kind))
        evidence.elements[identifier]["representation"] = {
            "from": prefix + "-node-" + source_node,
            "to": prefix + "-node-" + target_node,
            "edge_kind": kind,
            "legend": panel.get("edge_labels", {}).get(kind, EDGE[kind]),
        }
        if kind not in used:
            used.append(kind)
    if used:
        legend = layer(group, prefix + "-legend", "Relationship legend")
        width = bounds[2] / min(3, len(used))
        for i, kind in enumerate(used):
            x, y = (i % 3)*width+5, bounds[3]+19+(i//3)*19
            line(legend, x, y-4, x+22, y-4, **edge_style(kind))
            words(legend, x+30, y, panel.get("edge_labels", {}).get(kind, EDGE[kind]), 12,
                  fit=(x+28, y-15, width-30, 18), color=MUTED)
    if scale := panel.get("scale_bar"):
        x, y = scale["origin"]
        length, units_per_px = scale["length"], scale["units_per_px"]
        require(type(length) in (int, float) and type(units_per_px) in (int, float)
                and length > 0 and units_per_px > 0, "Scale length and calibration must be positive numbers")
        unit = scale["unit"]
        require(isinstance(unit, str) and unit.strip(), "Scale bar requires a source unit")
        px = length / units_per_px
        box_ok((x, y-26, px, 32), bounds)
        identifier = prefix + "-scale"
        evidence.add(identifier, "scale_bar", scale["source"])
        evidence.elements[identifier].update(length=length, units_per_px=units_per_px, unit=unit, length_px=px)
        group_scale = layer(group, identifier, "Calibrated scale")
        line(group_scale, x, y, x+px, y, stroke=INK, stroke_width=2)
        for endpoint in (x, x+px):
            line(group_scale, endpoint, y-4, endpoint, y+4, stroke=INK, stroke_width=2)
        words(group_scale, x+px/2, y-8, f"{length:g} {unit}", 12,
              fit=(x, y-26, px, 22), anchor="middle", color=INK)


def number(raw):
    value = float(raw)
    require(math.isfinite(value), f"Non-finite numeric value: {raw!r}")
    return value


def format_tick(value):
    return f"{value:.4g}" if value else "0"


def axis_ticks(low, high):
    span = (high-low)/4
    require(span > 0, "Y tick spacing is too small")
    order = 10.0 ** math.floor(math.log10(span))
    require(order > 0, "Y tick spacing is too small")
    step = next(n*order for n in (1, 2, 2.5, 5, 10) if n*order >= span)
    lo, hi = math.floor(low/step), math.ceil(high/step)
    ticks = [index*step for index in range(lo, hi+1)]
    require(math.isfinite(ticks[-1]-ticks[0]), "Y tick spacing is too large")
    return ticks


def plot_marker(parent, index, x, y, color, **attrs):
    style = {"fill": color, "stroke": "#FFFFFF", "stroke_width": .8, **attrs}
    size = 4.2
    if index == 0:
        make(parent, "circle", cx=x, cy=y, r=size, **style)
    elif index == 1:
        rect(parent, x-size, y-size, size*2, size*2, **style)
    elif index == 2:
        make(parent, "polygon", points=f"{x},{y-size} {x+size},{y} {x},{y+size} {x-size},{y}", **style)
    else:
        make(parent, "polygon", points=f"{x},{y-size} {x+size},{y+size} {x-size},{y+size}", **style)


def uncertainty_columns(series):
    columns = [key for key in ("error", "lower", "upper") if key in series]
    require(columns in ([], ["error"], ["lower", "upper"]),
            "Use either one error magnitude or both lower and upper bounds")
    require(not columns or isinstance(series.get("error_definition"), str) and series["error_definition"].strip(),
            "Describe what uncertainty represents in error_definition")
    return columns


def plot(group, panel, bounds, evidence, prefix):
    kind = panel["kind"]
    csv_name = panel["csv"]
    series = panel["series"]
    require(1 <= len(series) <= 4, "Use one to four series per panel")
    table = evidence.path(csv_name)
    defs = make(group, "defs")
    x_col = panel["x_column"]
    interval_keys = [uncertainty_columns(s) for s in series]
    required = {x_col, *(s["column"] for s in series)}
    required.update(s[key] for s, keys in zip(series, interval_keys) for key in keys)
    with table.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=panel.get("delimiter", ","))
        headers = reader.fieldnames or []
        require(required <= set(headers) and len(headers) == len(set(headers)), "Missing or duplicate source columns")
        data = []
        for index, row in enumerate(reader, 1):
            require(None not in row and all(row[col] is not None for col in required),
                    f"Malformed source record {index}")
            data.append((index, row))
    require(1 <= len(data) <= (10 if kind == "bar" else 150), "Split dense charts or use a suitable source-native renderer")
    labels = [row[x_col] for _, row in data]
    require(all(label.strip() for label in labels), "Empty x value")
    xs = list(range(len(data))) if kind == "bar" else [number(label) for label in labels]
    if kind == "bar":
        require(len(set(labels)) == len(data), "Duplicate bar categories")
    if kind == "line":
        require(all(a < b for a, b in zip(xs, xs[1:])), "Line x values must be strictly increasing in the source table")

    entries = []
    domain = [0] if kind == "bar" else []
    for s, keys in zip(series, interval_keys):
        positions = []
        for index, row in data:
            raw = row[s["column"]]
            if raw in s.get("missing", ["", "NA", "N/A"]):
                positions.append((None, None))
                continue
            value = number(raw)
            interval = None
            if keys == ["error"]:
                error = number(row[s["error"]])
                require(error >= 0, f"Negative error magnitude in record {index}")
                interval = (value-error, value+error)
            elif keys:
                interval = (number(row[s["lower"]]), number(row[s["upper"]]))
                require(interval[0] <= value <= interval[1],
                        f"Interval does not contain reported value in record {index}")
            domain.extend(interval if interval is not None else (value,))
            positions.append((value, interval))
        require(any(v is not None for v, _ in positions), f"No values in {s['column']}")
        entries.append(positions)
    lo, hi = min(domain), max(domain)
    require(math.isfinite(hi-lo), "Y range exceeds supported numeric precision")
    if lo == hi:
        lo, hi = (0, 1) if lo == 0 else (lo-abs(lo)*.1, hi+abs(hi)*.1)
    pad = (hi-lo)*.11
    low = lo-pad if kind != "bar" or lo < 0 else 0
    high = hi+pad if kind != "bar" or hi > 0 else 0
    require(math.isfinite(high-low) and high > low, "Y scale cannot be represented")
    ticks = axis_ticks(low, high)
    low, high = ticks[0], ticks[-1]

    width, height = bounds[2:]
    left, top, right, bottom = 50, 38, width-15, height-66
    require(right-left >= 130 and bottom-top >= 95, "Plot panel is too small")
    if kind == "bar":
        xlo, xhi = -.5, len(xs)-.5
    else:
        xlo, xhi = min(xs), max(xs)
    require(math.isfinite(xhi-xlo), "X range exceeds supported numeric precision")
    if kind == "scatter" and xlo < xhi:
        xpad = (xhi-xlo)*.06
        xticks = axis_ticks(xlo-xpad, xhi+xpad)
        xlo, xhi = xticks[0], xticks[-1]
    else:
        xticks = [xlo] if xlo == xhi else [xlo+(xhi-xlo)*i/4 for i in range(5)]
    dx = lambda x: (left+right)/2 if xlo == xhi else left+(right-left)*(x-xlo)/(xhi-xlo)
    dy = lambda y: bottom-(bottom-top)*(y-low)/(high-low)
    axes = layer(group, prefix + "-axes", "Axes and units")
    x_caption, y_caption = panel["x_label"], panel["y_label"]
    words(axes, left, 22, y_caption, 14, fit=(left, 4, right-left, 25), weight=650)
    words(axes, (left+right)/2, height-17, x_caption, 13,
          fit=(left, height-36, right-left, 25), anchor="middle", color=MUTED)
    for value in ticks:
        y = dy(value)
        line(axes, left, y, right, y, stroke="#D9E5E9")
        words(axes, left-8, y+4, format_tick(value), 11,
              fit=(0, y-11, left-6, 22), anchor="end", color=MUTED)
    line(axes, left, top, left, bottom, stroke=MUTED)
    line(axes, left, bottom, right, bottom, stroke=MUTED)
    if kind == "bar" and low < 0 < high:
        line(axes, left, dy(0), right, dy(0), stroke=MUTED)
    if kind != "bar":
        for x in xticks:
            words(axes, dx(x), bottom+20, format_tick(x), 11, fit=(dx(x)-28, bottom, 56, 27),
                  anchor="middle", color=MUTED)
    else:
        step = (right-left)/len(xs)
        for j, label in enumerate(labels):
            words(axes, dx(j), bottom+20, label, 12, fit=(left+j*step, bottom, step, 27),
                  anchor="middle", color=MUTED)

    legend = layer(group, prefix + "-legend", "Data legend")
    for i, (s, positions, keys) in enumerate(zip(series, entries, interval_keys)):
        sid = prefix + "-series-" + str(i+1)
        marks = layer(group, sid, s["label"])
        hue = ACCENTS[i]
        dash = ("none", "7 3", "2 3", "9 3 2 3")[i]
        row_width = width/min(2, len(series))
        lx, ly = (i % 2)*row_width+10, height+(i//2)*20+12
        if kind == "bar":
            fill = hue
            if i:
                pid = sid + "-pattern"
                pattern = make(defs, "pattern", id=pid, width=6, height=6, patternUnits="userSpaceOnUse")
                rect(pattern, 0, 0, 6, 6, fill=hue)
                if i == 3:
                    make(pattern, "circle", cx=3, cy=3, r=1, fill="#FFFFFF")
                else:
                    make(pattern, "path", d=("M0 5H6" if i == 1 else "M0 0L6 6"),
                         stroke="#FFFFFF", stroke_width=1)
                fill = f"url(#{pid})"
            rect(legend, lx, ly-10, 13, 11, fill=fill, stroke=INK)
        else:
            if kind == "line":
                line(legend, lx, ly-4, lx+17, ly-4, stroke=hue, stroke_width=2, stroke_dasharray=dash)
            plot_marker(legend, i, lx+8, ly-4, hue)
        words(legend, lx+24, ly, s["label"], 12, fit=(lx+22, ly-15, row_width-27, 19), color=MUTED)
        previous = None
        for j, ((value, interval), (row_no, row)) in enumerate(zip(positions, data)):
            source = {"file": csv_name, "locator": f"CSV data record {row_no}; columns {x_col}, {s['column']}",
                      "x": row[x_col], "y": row[s["column"]], "y_unit": panel.get("y_unit")}
            if "error" in s:
                source["error_column"] = s["error"]
                source["error_raw"] = row[s["error"]]
            if keys:
                source["uncertainty_columns"] = {key: s[key] for key in keys}
                source["uncertainty_raw"] = {key: row[s[key]] for key in keys}
                source["error_definition"] = s["error_definition"]
            mid = f"{sid}-r{row_no}"
            evidence.add(mid, "missing_mark" if value is None else "data_mark", source)
            if value is None:
                previous = None
                continue
            x, y = dx(xs[j]), dy(value)
            if kind != "bar":
                if kind == "line" and previous is not None:
                    line(marks, *previous, x, y, stroke=hue, stroke_width=2, stroke_dasharray=dash)
                plot_marker(marks, i, x, y, hue, id=mid)
                previous = (x, y)
            else:
                bar = (right-left)/len(xs)*.72/len(series)
                x += (i-(len(series)-1)/2)*bar
                if value == 0:
                    line(marks, x-bar/2+1, y, x+bar/2-1, y, id=mid, stroke=hue, stroke_width=2)
                else:
                    rect(marks, x-bar/2+1, min(y, dy(0)), max(1, bar-2), abs(y-dy(0)),
                         id=mid, fill=fill, stroke=INK)
            if interval is not None:
                interval_group = make(marks, "g", id=mid+"-interval")
                top_err, bottom_err = dy(interval[1]), dy(interval[0])
                line(interval_group, x, top_err, x, bottom_err, stroke=INK)
                for cap in (top_err, bottom_err):
                    line(interval_group, x-4, cap, x+4, cap, stroke=INK)
                evidence.elements[mid]["interval_svg_id"] = mid+"-interval"
                evidence.elements[mid]["plotted_interval"] = list(interval)


def layout(spec):
    width, height = spec.get("canvas", [1200, 760])
    require(type(width) is int and type(height) is int and 640 <= width <= 3200 and 420 <= height <= 2600,
            "Canvas must be 640–3200 × 420–2600 CSS pixels")
    panels = spec["panels"]
    require(1 <= len(panels) <= 6, "Use one to six panels")
    placed = []
    identifiers = set()
    for panel in panels:
        identifier = "panel-" + token(panel["id"])
        require(identifier not in identifiers, f"Duplicate panel ID: {identifier}")
        identifiers.add(identifier)
        role = panel["role"]
        require(role in ROLE, f"Unknown panel role: {role}")
        box = panel["box"]
        box_ok(box, (32, 109, width-64, height-219))
        x, y, w, h = box
        require(w >= 235 and h >= 135, f"{identifier}: panel too small")
        require(all(min(x+w, a+c) <= max(x, a) or min(y+h, b+d) <= max(y, b)
                    for a, b, c, d in placed), f"{identifier}: panels overlap")
        placed.append(box)
    return width, height


def render_panel_body(body, panel, evidence, identifier):
    kind = panel["kind"]
    _, _, w, h = panel["box"]
    if kind == "diagram":
        slots = len({edge["kind"] for edge in panel.get("edges", [])})
        reserve = 10 + 19*math.ceil(slots/3)
        diagram(body, panel, (0, 0, w-40, h-69-reserve), evidence, identifier)
    elif kind in {"bar", "line", "scatter"}:
        reserve = 6 + 20*math.ceil(len(panel["series"])/2)
        plot(body, panel, (0, 0, w-40, h-69-reserve), evidence, identifier)
    else:
        require(kind == "text", f"Unsupported panel type: {kind}")
        for j, entry in enumerate(panel["lines"]):
            mid = f"{identifier}-statement-{j+1}"
            evidence.add(mid, "statement", entry["source"])
            words(body, 0, 20+j*23, entry["text"], 16, fit=(0, 0, w-40, h-80), id=mid)


def compose(spec, base):
    evidence = Evidence(base)
    width, height = layout(spec)
    root = ET.Element("svg", {"xmlns": SVG, "xmlns:inkscape": INKSCAPE,
                              "width": str(width), "height": str(height),
                              "viewBox": f"0 0 {width} {height}", "role": "img",
                              "font-family": spec.get("font", "DejaVu Sans, Arial, sans-serif")})
    make(root, "title", id="accessible-title").text = spec["title"]
    make(root, "desc", id="accessible-summary").text = spec["takeaway"]["text"]
    markers(root)
    art = layer(root, "background", "Page background")
    rect(art, 0, 0, width, height, fill="#EDF4F5")
    rect(art, 0, 0, width, 9, fill=ACCENTS[0])
    header = layer(root, "header", "Study title")
    words(header, 36, 61, spec["title"], 33, fit=(32, 15, width-64, 56), weight=740)
    evidence.add("header", "study_title", spec["title_source"])
    if spec.get("subtitle"):
        words(header, 37, 91, spec["subtitle"]["text"], 16,
              fit=(32, 68, width-64, 34), id="subtitle", color=MUTED)
        evidence.add("subtitle", "study_context", spec["subtitle"]["source"])
    for panel in spec["panels"]:
        identifier = "panel-" + token(panel["id"])
        x, y, w, h = panel["box"]
        role, kind = panel["role"], panel["kind"]
        evidence.add(identifier, "panel", panel["source"])
        evidence.elements[identifier]["role"] = role
        if kind in {"bar", "line", "scatter"}:
            evidence.elements[identifier]["mapping"] = {
                "chart": kind, "x_column": panel["x_column"], "x_label": panel["x_label"],
                "y_label": panel["y_label"], "series": panel["series"],
            }
        group = layer(root, identifier, panel["title"], transform=f"translate({x} {y})")
        rect(group, 0, 0, w, h, rx=14, fill="#FFFFFF", stroke="#C9DADB")
        words(group, 20, 27, panel.get("role_label", ROLE[role]), 13,
              fit=(18, 10, w-36, 26), color=ACCENTS[0], weight=700)
        words(group, 20, 54, panel["title"], 20, fit=(18, 32, w-36, 32), weight=700)
        body = make(group, "g", transform="translate(20 69)")
        render_panel_body(body, panel, evidence, identifier)

    footer = layer(root, "takeaway", "Interpretation")
    rect(footer, 32, height-89, width-64, 63, rx=13, fill=INK)
    words(footer, 50, height-64, spec["takeaway"].get("label", "Takeaway"),
          12, fit=(50, height-86, width-100, 31), color="#BCE2DA", weight=700)
    words(footer, 50, height-43, spec["takeaway"]["text"],
          16, fit=(50, height-61, width-100, 30), color="#FFFFFF", weight=600)
    evidence.add("takeaway", "interpretation", spec["takeaway"]["source"])
    ids = [node.get("id") for node in root.iter() if node.get("id")]
    require(len(ids) == len(set(ids)), "Duplicate SVG IDs")
    unresolved = [key for key, row in evidence.elements.items()
                  if row["kind"] != "missing_mark" and key not in ids]
    require(not unresolved, f"Ledger/SVG ID mismatch: {unresolved}")
    missing = [key for key, row in evidence.elements.items() if row["kind"] == "missing_mark"]
    ledger = {"schema": "source-bound-graphic/v1", "case_id": spec["case_id"],
              "canvas_css_px": [width, height], "source_sha256": evidence.inputs,
              "elements": evidence.elements, "missing_data_marks": missing,
              "uncertainty": spec.get("uncertainty", [])}
    return ET.tostring(root, encoding="utf-8", xml_declaration=True), ledger


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--source-root", type=Path)
    args = parser.parse_args()
    try:
        require(len({p.resolve() for p in (args.spec, args.output, args.ledger)}) == 3,
                "Use three separate paths")
        raw = args.spec.read_bytes()
        svg, ledger = compose(json.loads(raw), args.source_root or args.spec.parent)
        ledger["spec_sha256"] = hashlib.sha256(raw).hexdigest()
        ledger["svg_sha256"] = hashlib.sha256(svg).hexdigest()
        args.output.write_bytes(svg)
        args.ledger.write_text(json.dumps(ledger, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    except (ValueError, OSError, KeyError, TypeError, AttributeError, OverflowError) as exc:
        parser.exit(2, f"compose: {exc}\n")


if __name__ == "__main__":
    main()
