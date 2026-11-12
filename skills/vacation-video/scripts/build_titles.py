#!/usr/bin/env python3
"""Create PNG and optional ProRes alpha location titles from a frame timeline."""

import argparse
import textwrap
from pathlib import Path

from build_timeline import build
from video_common import number, protect, read, run, safe_id, write


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("--output-dir", required=True, type=Path)
    p.add_argument(
        "--output",
        required=True,
        type=Path,
        help="Title media-map JSON keyed by section ID",
    )
    p.add_argument("--font", required=True, type=Path)
    p.add_argument("--small-font", type=Path)
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--height", type=int, default=1080)
    p.add_argument("--seconds", type=float, default=4.6)
    p.add_argument("--fade", type=float, default=0.5)
    p.add_argument(
        "--video", action="store_true", help="Also render alpha MOVs for XML export"
    )
    a = p.parse_args()
    try:
        from PIL import Image, ImageDraw, ImageFont

        number(a.seconds, "seconds", 0.001)
        number(a.fade, "fade")
        if min(a.width, a.height, a.fps) <= 0:
            raise ValueError("Dimensions and fps must be positive")
        manifest = read(a.manifest)
        timeline = build(manifest, a.fps)
        by_id = {s["id"]: s for s in manifest["sections"]}
        sections = [s for seq in timeline["sequences"] for s in seq["sections"]]
        if len({s["id"] for s in sections}) != len(sections):
            raise ValueError("Section IDs must be unique")
        inputs = [a.manifest, a.font, a.small_font or a.font]
        protect(a.output, inputs)
        for s in sections:
            safe_id(s["id"])
            for suffix in (".png", ".mov"):
                protect(a.output_dir / (s["id"] + suffix), inputs + [a.output])
        a.output_dir.mkdir(parents=True, exist_ok=True)
        scale = min(a.width / 1920, a.height / 1080)
        font = ImageFont.truetype(str(a.font), max(1, round(64 * scale)))
        small = ImageFont.truetype(
            str(a.small_font or a.font), max(1, round(23 * scale))
        )
        result = {}
        for section in sections:
            key = section["id"]
            im = Image.new("RGBA", (a.width, a.height))
            d = ImageDraw.Draw(im)
            for y in range(round(a.height * 0.56), a.height):
                d.line(
                    (0, y, a.width, y),
                    fill=(0, 0, 0, round(108 * (y / a.height - 0.56) / 0.44)),
                )
            right, baseline = (
                a.width - round(106 * scale),
                a.height - round(149 * scale),
            )
            lines = textwrap.wrap(
                section["title"], width=29, break_long_words=False
            ) or [""]
            for i, line in enumerate(reversed(lines)):
                d.text(
                    (right, baseline - i * 81 * scale),
                    line,
                    font=font,
                    fill="white",
                    anchor="rs",
                )
            subtitle = by_id[key].get("subtitle", by_id[key].get("date", ""))
            d.text(
                (right, a.height - 106 * scale),
                subtitle,
                font=small,
                fill="white",
                anchor="rs",
            )
            y = baseline - len(lines) * 81 * scale - 3 * scale
            d.rectangle(
                (right - 70 * scale, y, right, y + max(1, 2 * scale)), fill="#e9c29e"
            )
            png = a.output_dir / (key + ".png")
            im.save(png)
            frames = min(section["frames"], max(1, round(a.seconds * a.fps)))
            duration = frames / a.fps
            fade = min(a.fade, duration / 2)
            path = png
            if a.video:
                path = a.output_dir / (key + ".mov")
                vf = "format=rgba"
                if fade:
                    vf += f",fade=t=in:st=0:d={fade}:alpha=1,fade=t=out:st={duration - fade}:d={fade}:alpha=1"
                run(
                    [
                        "ffmpeg",
                        "-v",
                        "error",
                        "-nostdin",
                        "-y",
                        "-loop",
                        "1",
                        "-framerate",
                        a.fps,
                        "-i",
                        png,
                        "-vf",
                        vf,
                        "-frames:v",
                        frames,
                        "-c:v",
                        "prores_ks",
                        "-threads",
                        "2",
                        "-profile:v",
                        "4",
                        "-pix_fmt",
                        "yuva444p10le",
                        "-alpha_bits",
                        "16",
                        path,
                    ]
                )
            result[key] = dict(
                path=str(path.resolve()),
                frames=frames,
                alpha=True,
                still=not a.video,
                fade=fade if a.video else 0,
                width=a.width,
                height=a.height,
            )
        write(a.output, result)
    except (ValueError, ImportError) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
