#!/usr/bin/env python3
"""Normalize full-length local sources to SDR editing copies with recipe-aware caching."""

import argparse
import os
from fractions import Fraction
from pathlib import Path

from video_common import fingerprint, probe, protect, read, run, sources, write


def prepare(key, item, a):
    src = Path(item["path"])
    dest = a.output_dir / (key + ".mp4")
    protect(dest, [src, a.sources])
    settings = dict(
        width=a.width,
        height=a.height,
        fps=a.fps,
        crf=a.crf,
        preset=a.preset,
        tonemap=a.tonemap,
        background=a.background,
        kind=item.get("kind"),
        still_seconds=a.still_seconds,
        framing=item.get("framing", "blur"),
        crop_x=item.get("crop_x", 0.5),
        crop_y=item.get("crop_y", 0.5),
        recipe_version=3 if item.get("kind") == "Still photo" else 2,
    )
    cache_key = fingerprint(src, settings)
    sidecar = dest.with_suffix(".recipe.json")
    if (
        dest.exists()
        and sidecar.exists()
        and read(sidecar).get("fingerprint") == cache_key
    ):
        result = read(sidecar)
        if result.get("output_fingerprint") == fingerprint(dest, {}):
            print("Cached", key)
            return result
    metadata = probe(src)
    v = next(s for s in metadata["streams"] if s["codec_type"] == "video")
    hdr = v.get("color_transfer") in ("arib-std-b67", "smpte2084")
    if hdr and a.tonemap == "reject":
        raise ValueError(
            f"{key}: HDR source needs an explicitly chosen --tonemap recipe"
        )
    color = (
        f"zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap={a.tonemap}:desat=0,"
        "zscale=t=bt709:m=bt709:r=tv,format=yuv420p,"
        if hdr
        else ""
    )
    if not hdr and all(
        v.get(k) not in (None, "unknown", "unspecified")
        for k in ("color_space", "color_transfer", "color_primaries")
    ):
        if v["color_space"] == "gbr":
            # PNG ICC tags may reach the stream header without reaching decoded frames.
            # Convert RGB to a known YUV matrix before applying the tagged transfer/primaries.
            color = (
                "scale=out_color_matrix=bt709:out_range=tv,format=yuv444p,"
                f"colorspace=ispace=bt709:iprimaries={v['color_primaries']}:"
                f"itrc={v['color_transfer']}:all=bt709,"
            )
        else:
            color = "colorspace=all=bt709,"
    framing = item.get("framing", "blur")
    if framing not in ("blur", "fill", "fit"):
        raise ValueError(f"{key}: framing must be blur, fill or fit")
    from video_common import number

    x = number(item.get("crop_x", 0.5), "crop_x")
    y = number(item.get("crop_y", 0.5), "crop_y")
    if max(x, y) > 1:
        raise ValueError("crop_x and crop_y must be in [0, 1]")
    sar = Fraction((v.get("sample_aspect_ratio") or "1:1").replace(":", "/"))
    if sar <= 0:
        sar = Fraction(1)
    ratio = v["width"] * float(sar) / v["height"]
    rotation = next(
        (d["rotation"] for d in v.get("side_data_list", []) if "rotation" in d), 0
    )
    if round(abs(float(rotation))) % 180 == 90:
        ratio = 1 / ratio
    # A matching source already covers the frame; avoid computing an invisible backdrop.
    effective = (
        "fill"
        if framing == "blur" and abs(ratio / (a.width / a.height) - 1) < 0.005
        else framing
    )
    prefix = color + "null"
    if effective == "blur":
        graph = (
            f"[0:v]{prefix},split=2[bg][fg];"
            f"[bg]scale={a.width}:{a.height}:force_original_aspect_ratio=increase:force_divisible_by=2,"
            f"crop={a.width}:{a.height},gblur=sigma={max(1, a.width / 80)},eq=brightness=-0.07:saturation=0.65[back];"
            f"[fg]scale={a.width}:{a.height}:force_original_aspect_ratio=decrease:force_divisible_by=2[front];"
            "[back][front]overlay=(W-w)/2:(H-h)/2:shortest=1"
        )
    elif effective == "fill":
        graph = (
            f"[0:v]{prefix},scale={a.width}:{a.height}:force_original_aspect_ratio=increase:force_divisible_by=2,"
            f"crop={a.width}:{a.height}:(iw-ow)*{x}:(ih-oh)*{y}"
        )
    else:
        graph = (
            f"[0:v]{prefix},scale={a.width}:{a.height}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
            f"pad={a.width}:{a.height}:(ow-iw)/2:(oh-ih)/2:color={a.background}"
        )
    graph += f",setsar=1,fps={a.fps},format=yuv420p[out]"
    temp = dest.with_name(dest.stem + ".partial.mp4")
    args = ["ffmpeg", "-v", "error", "-nostdin", "-y"]
    if item.get("kind") == "Still photo":
        args += ["-loop", "1", "-framerate", str(a.fps)]
    args += [
        "-i",
        src,
        "-map",
        "[out]",
        "-filter_complex",
        graph,
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-x264-params",
        "colorprim=bt709:transfer=bt709:colormatrix=bt709",
        "-preset",
        a.preset,
        "-crf",
        str(a.crf),
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-colorspace",
        "bt709",
    ]
    if item.get("kind") in ("Live Photo", "Still photo"):
        args += ["-an"]
    else:
        args += [
            "-map",
            "0:a:0?",
            "-c:a",
            "aac",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-b:a",
            "192k",
        ]
    if item.get("kind") == "Still photo":
        args += ["-t", str(a.still_seconds)]
    try:
        run(args + ["-movflags", "+faststart", temp])
        output = probe(temp)
        stream = next(s for s in output["streams"] if s["codec_type"] == "video")
        if not all(
            stream.get(k) == "bt709"
            for k in ("color_space", "color_transfer", "color_primaries")
        ):
            raise ValueError(f"{key}: output lacks Rec.709 tags")
        os.replace(temp, dest)
    finally:
        temp.unlink(missing_ok=True)
    result = dict(
        path=str(dest.resolve()),
        frames=int(stream["nb_frames"]),
        fps=a.fps,
        hdr_to_sdr=hdr,
        framing=effective,
        fingerprint=cache_key,
        settings=settings,
        output_fingerprint=fingerprint(dest, {}),
        color_note="untagged SDR assumed Rec.709"
        if not hdr and not color
        else "converted from source tags",
    )
    write(sidecar, result)
    print("Prepared", key)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sources", type=Path)
    p.add_argument("--output-dir", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path, help="Output media-map JSON")
    p.add_argument("--tonemap", choices=["reject", "hable", "mobius"], default="reject")
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--height", type=int, default=1080)
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--crf", type=int, default=18)
    p.add_argument("--preset", default="fast")
    p.add_argument("--background", default="0x10212e")
    p.add_argument("--still-seconds", type=float, default=120)
    a = p.parse_args()
    try:
        from video_common import number

        number(a.still_seconds, "still-seconds", 0.001)
        if (
            min(a.width, a.height, a.fps) <= 0
            or a.width % 2
            or a.height % 2
            or not 0 <= a.crf <= 51
        ):
            raise ValueError("Use positive even dimensions, positive fps and CRF 0–51")
        items = sources(a.sources)
        protect(a.output, [a.sources, *[v["path"] for v in items.values()]])
        for key in items:
            for output in (
                a.output_dir / (key + ".mp4"),
                a.output_dir / (key + ".recipe.json"),
                a.output_dir / (key + ".partial.mp4"),
            ):
                protect(
                    output, [a.sources, a.output, *[v["path"] for v in items.values()]]
                )
        a.output_dir.mkdir(parents=True, exist_ok=True)
        write(a.output, {k: prepare(k, v, a) for k, v in items.items()})
    except ValueError as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
