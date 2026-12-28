"""Summarize one joint per recorded snapshot, without accessing a device."""
import argparse
import csv
import math
from pathlib import Path
from statistics import median


def summarize(stream, joint):
    rows = csv.DictReader(stream)
    required = {"source_utc", "sample", "id", "angle_deg"}
    if not required.issubset(rows.fieldnames or []):
        raise ValueError("Expected source_utc, sample, id and angle_deg columns")
    groups = {}
    for row in rows:
        try:
            if int(row["id"]) != joint:
                continue
            source = row["source_utc"]
            sample = int(row["sample"])
            angle = float(row["angle_deg"])
        except (ValueError, TypeError) as exc:
            raise ValueError(f"Invalid record at line {rows.line_num}") from exc
        if not source or not math.isfinite(angle):
            raise ValueError(f"Missing source or nonfinite angle at line {rows.line_num}")
        values = groups.setdefault(source, {})
        if sample in values:
            raise ValueError(f"Duplicate sample {sample} in {source}")
        values[sample] = angle
    if not groups:
        raise ValueError(f"No readings for joint {joint}")
    result = []
    for source, samples in sorted(groups.items()):
        angles = samples.values()
        result.append((source, len(angles), min(angles), median(angles), max(angles)))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file", type=Path)
    parser.add_argument("--id", required=True, type=int, dest="joint")
    args = parser.parse_args()
    try:
        with args.csv_file.open(encoding="utf-8-sig", newline="") as stream:
            summary = summarize(stream, args.joint)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print("source_utc  n  min_deg  median_deg  max_deg")
    for source, count, low, center, high in summary:
        print(f"{source}  {count}  {low:.2f}  {center:.2f}  {high:.2f}")


if __name__ == "__main__":
    main()
