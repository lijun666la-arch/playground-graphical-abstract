"""Reconcile paper summary values with a supplied grouped x/y data table."""
import argparse
import csv
from decimal import Decimal
import json
import math
from pathlib import Path
import statistics

METRICS = ("mean_x", "mean_y", "sd_x", "sd_y", "pearson_r")


def correlation(x, y, mean_x, mean_y):
    centered_x = [value - mean_x for value in x]
    centered_y = [value - mean_y for value in y]
    norm_x, norm_y = math.hypot(*centered_x), math.hypot(*centered_y)
    if not norm_x or not norm_y:
        raise ValueError("Pearson correlation is undefined for a constant series")
    return math.fsum((a / norm_x) * (b / norm_y) for a, b in zip(centered_x, centered_y))


def summarize(table, spec):
    columns = spec["columns"]
    group_names = spec["groups"]
    if len(group_names) < 2 or len(set(group_names)) != len(group_names):
        raise ValueError("Provide at least two unique group names")
    digits = spec["decimal_places"]
    if type(digits) is not int or not 0 <= digits <= 10:
        raise ValueError("decimal_places must be between 0 and 10")
    paper = spec["paper"]
    if not paper["locator"].strip() or not all(key in paper["reported"] for key in METRICS):
        raise ValueError("Provide the original paper locator and reported five statistics")
    points = {name: [] for name in group_names}
    with table.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter=spec.get("delimiter", ","))
        headers = reader.fieldnames or []
        if not set(columns.values()) <= set(headers) or len(headers) != len(set(headers)):
            raise ValueError("Missing or duplicate source columns")
        for index, row in enumerate(reader, 1):
            name = row[columns["group"]]
            if name in points:
                if None in row:
                    raise ValueError(f"Unexpected extra cells in data record {index}")
                pair = tuple(float(row[columns[axis]]) for axis in ("x", "y"))
                if not all(map(math.isfinite, pair)):
                    raise ValueError(f"Nonfinite observation in data record {index}")
                points[name].append((index, *pair))
    step = Decimal(1).scaleb(-digits)

    def shown(value):
        rounded = Decimal(str(value))
        if not rounded.is_finite():
            raise ValueError("Nonfinite reported or calculated statistic")
        return str(rounded.quantize(step))

    reported = {key: shown(paper["reported"][key]) for key in METRICS}
    groups = {}
    for name, rows in points.items():
        if len(rows) < 2:
            raise ValueError(f"{name}: fewer than two observations")
        source_rows, x, y = zip(*rows)
        mean_x, mean_y = statistics.mean(x), statistics.mean(y)
        stats = dict(zip(METRICS,(mean_x, mean_y, statistics.stdev(x),
                                  statistics.stdev(y), correlation(x, y, mean_x, mean_y))))
        groups[name] = {"n": len(rows), "computed": stats,
                        "display_values": {key: shown(value) for key,value in stats.items()},
                        "source_data_rows": list(source_rows)}
    disagreements = [key for key in METRICS
                     if len({Decimal(group["display_values"][key]) for group in groups.values()}) > 1]
    paper_differences = {name:[key for key in METRICS
                               if Decimal(group["display_values"][key]) != Decimal(reported[key])]
                         for name,group in groups.items()}
    return {"decimal_places": digits, "paper_locator": paper["locator"], "paper_reported": reported,
            "columns": columns, "groups": groups, "between_group_disagreements": disagreements,
            "differences_from_paper": paper_differences,
            "can_claim_equal_at_stated_precision": not disagreements}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("table",type=Path)
    parser.add_argument("spec",type=Path)
    args = parser.parse_args()
    try:
        report = summarize(args.table,json.loads(args.spec.read_text(encoding="utf-8")))
        print(json.dumps({"table":args.table.name,**report},indent=2,ensure_ascii=False))
    except (ValueError,TypeError,KeyError,AttributeError,OSError,ArithmeticError) as exc:
        parser.exit(2,f"reconciliation: {exc}\n")


if __name__=="__main__":
    main()
