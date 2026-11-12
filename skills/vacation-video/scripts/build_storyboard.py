#!/usr/bin/env python3
"""Build a local HTML review page and consistent JSON/CSV/frame-timeline exports."""

import argparse
import csv
import hashlib
import html
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

from build_timeline import build
from video_common import protect, read, write


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("--output-dir", required=True, type=Path)
    p.add_argument(
        "--selections",
        type=Path,
        help="Browser-exported {selected:[IDs]} JSON; applied only to derived outputs",
    )
    p.add_argument("--title", default="Vacation storyboard")
    p.add_argument(
        "--storage-key",
        help="Stable browser key; default derived from canonical input path",
    )
    p.add_argument("--fps", type=int, default=30)
    a = p.parse_args()
    try:
        manifest = read(a.manifest)
        ids = {v["id"] for v in manifest["assets"]}
        if a.selections:
            snapshot = read(a.selections)
            if set(snapshot.get("asset_ids", [])) != ids:
                raise ValueError(
                    "Selection snapshot belongs to a different asset inventory"
                )
            selected = set(snapshot["selected"])
            if not selected <= ids:
                raise ValueError("Selection contains unknown IDs")
            for asset in manifest["assets"]:
                asset["selected"] = asset["id"] in selected
        # Validate all section assignments, including unselected assets.
        assigned = [k for s in manifest["sections"] for k in s["ids"]]
        if len(assigned) != len(set(assigned)) or set(assigned) != ids:
            raise ValueError("Every asset must appear in exactly one section")
        section_ids = [s["id"] for s in manifest["sections"]]
        if len(section_ids) != len(set(section_ids)):
            raise ValueError("Section IDs must be unique")
        timeline = build(manifest, a.fps)
        inputs = [a.manifest] + ([a.selections] if a.selections else [])
        for name in (
            "storyboard.html",
            "storyboard-plan.json",
            "timeline.json",
            "inventory.csv",
        ):
            protect(a.output_dir / name, inputs)
        a.output_dir.mkdir(parents=True, exist_ok=True)
        for asset in manifest["assets"]:
            for key in ("image", "proxy", "preview"):
                value = asset.get(key)
                if not value:
                    continue
                url = urlsplit(value)
                if url.scheme or url.netloc:
                    raise ValueError(
                        f"{key} must reference a local file: {asset['id']}"
                    )
                local = Path(value)
                if not local.is_absolute():
                    local = a.manifest.resolve().parent / local
                if not local.is_file():
                    raise ValueError(f"Missing {key}: {local}")
                asset[key] = os.path.relpath(local.resolve(), a.output_dir.resolve())
        manifest["fps"] = a.fps
        for asset in manifest["assets"]:
            asset["edit_start"] = asset["edit_end"] = asset["sequence"] = None
        by_id = {v["id"]: v for v in manifest["assets"]}
        section_map = {s["id"]: s for s in manifest["sections"]}
        for section in manifest["sections"]:
            section.update(start=None, end=None, duration=0)
        for seq in timeline["sequences"]:
            for section in seq["sections"]:
                section_map[section["id"]].update(
                    start=section["start"] / a.fps,
                    end=section["end"] / a.fps,
                    duration=section["frames"] / a.fps,
                )
                for shot in section["shots"]:
                    by_id[shot["id"]].update(
                        edit_start=shot["start"] / a.fps,
                        edit_end=shot["end"] / a.fps,
                        sequence=seq["name"],
                    )
        storage = (
            a.storage_key
            or "vacation-"
            + hashlib.sha256(str(a.manifest.resolve()).encode()).hexdigest()[:20]
        )
        template = (
            Path(__file__).resolve().parent.parent / "assets/storyboard.html"
        ).read_text()
        # Substitute data last so literal marker strings in user captions are preserved.
        page = (
            template.replace("__TITLE__", html.escape(a.title))
            .replace("__STORAGE__", json.dumps(storage))
            .replace(
                "__DATA__",
                json.dumps(manifest, ensure_ascii=False).replace("<", "\\u003c"),
            )
        )
        write(a.output_dir / "storyboard-plan.json", manifest)
        write(a.output_dir / "timeline.json", timeline)
        fields = [
            "id",
            "time",
            "kind",
            "selected",
            "excluded",
            "sequence",
            "edit_start",
            "edit_end",
            "plannedDuration",
            "trim",
            "filename",
            "reason",
        ]
        with (a.output_dir / "inventory.csv").open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(manifest["assets"])
        (a.output_dir / "storyboard.html").write_text(page)
        print("Wrote storyboard, manifest, inventory and timeline:", a.output_dir)
    except (ValueError, KeyError) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
