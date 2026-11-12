#!/usr/bin/env python3
"""Calculate frame-accurate timelines from a vacation storyboard manifest."""

import argparse
import json
import math
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path


def build(manifest, fps=30):
    if not isinstance(fps, int) or fps <= 0:
        raise ValueError("fps must be positive")
    assets = {a["id"]: a for a in manifest["assets"]}
    if len(assets) != len(manifest["assets"]):
        raise ValueError("Asset IDs must be unique")
    section_ids = [s["id"] for s in manifest["sections"]]
    if len(section_ids) != len(set(section_ids)):
        raise ValueError("Section IDs must be unique")
    quantize = lambda n: int(
        (Decimal(str(n)) * fps).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    )
    main, coda, seen = [], [], set()
    for section in manifest["sections"]:
        selected = []
        for key in section["ids"]:
            a = assets[key]
            if not a.get("selected") or a.get("excluded"):
                continue
            if key in seen:
                raise ValueError(f"Selected shot appears in multiple sections: {key}")
            seen.add(key)
            trim = a.get("trim")
            if trim is not None and (not isinstance(trim, list) or len(trim) != 2):
                raise ValueError(f"Trim must be [source start, kept seconds]: {key}")
            values = trim if trim else [a["plannedDuration"]]
            if a.get("sourceDuration") is not None:
                values = values + [a["sourceDuration"]]
            if any(not math.isfinite(float(v)) or float(v) < 0 for v in values):
                raise ValueError(f"Invalid source/trim duration: {key}")
            start = quantize(trim[0]) if trim else 0
            duration = quantize(trim[1] if trim else a["plannedDuration"])
            if start < 0 or duration <= 0:
                raise ValueError(f"Invalid trim: {key}")
            source_duration = a.get("sourceDuration")
            if source_duration is not None and start + duration > quantize(
                source_duration
            ):
                raise ValueError(f"Trim exceeds source duration: {key}")
            selected.append(
                {
                    "id": key,
                    "asset_id": a.get("assetId"),
                    "in": start,
                    "out": start + duration,
                    "frames": duration,
                    "capture_time": a["time"],
                    "kind": a.get("kind"),
                }
            )
        if section.get("optional") and not section.get("coda"):
            if selected:
                raise ValueError(
                    f"Assign selected optional section to a sequence before exporting: {section['title']}"
                )
            continue
        if selected:
            target = coda if section.get("coda") else main
            target.append(
                {"id": section["id"], "title": section["title"], "shots": selected}
            )
    expected = {
        a["id"] for a in assets.values() if a.get("selected") and not a.get("excluded")
    }
    if seen != expected:
        raise ValueError(
            f"Selected shots are not assigned to a section: {sorted(expected - seen)}"
        )
    result = {"fps": fps, "sequences": []}
    for name, sections in [("main", main), ("return-coda", coda)]:
        if not sections:
            continue
        cursor, previous = 0, None
        for s in sections:
            s["start"] = cursor
            for shot in s["shots"]:
                dt = datetime.fromisoformat(shot["capture_time"].replace("Z", "+00:00"))
                if dt.tzinfo is None:
                    raise ValueError(f"Capture time needs a timezone: {shot['id']}")
                dt = dt.astimezone(timezone.utc)
                if previous is not None and dt < previous:
                    raise ValueError(
                        f"Capture chronology goes backwards at {shot['id']}"
                    )
                previous = dt
                shot["start"], shot["end"] = cursor, cursor + shot["frames"]
                cursor = shot["end"]
            s["end"], s["frames"] = cursor, cursor - s["start"]
        result["sequences"].append(
            {
                "name": name,
                "frames": cursor,
                "seconds": cursor / fps,
                "sections": sections,
            }
        )
    return result


def main():
    p = argparse.ArgumentParser(
        description=__doc__,
        epilog="Input: sections[{id,title,ids,optional?,coda?}] and assets[{id,assetId?,time,kind?,selected,excluded?,trim:[source_start,kept_seconds]?,plannedDuration,sourceDuration?}]. Times must include UTC offsets.",
    )
    p.add_argument("manifest", type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--fps", type=int, default=30)
    args = p.parse_args()
    try:
        result = build(json.loads(args.manifest.read_text()), args.fps)
    except (ValueError, KeyError) as error:
        p.error(str(error))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    for sequence in result["sequences"]:
        print(
            f"{sequence['name']}: {sequence['frames']} frames, {sequence['seconds']:.3f}s"
        )


if __name__ == "__main__":
    main()
