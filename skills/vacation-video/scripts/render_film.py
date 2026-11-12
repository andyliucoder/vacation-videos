#!/usr/bin/env python3
"""Render an excerpt or full selected sequence from the same approved SDR timeline."""

import argparse
import array
import hashlib
import json
import math
import subprocess
import tempfile
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from pathlib import Path

from build_timeline import build
from video_common import fingerprint, number, probe, protect, read, resolve, run, write

RECIPE = 1
SAMPLE_RATE = 48000


def frames(seconds, fps):
    return int(
        (Decimal(str(seconds)) * fps).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    )


def samples(frame, fps):
    return int(
        (Decimal(frame) * SAMPLE_RATE / fps).quantize(
            Decimal(1), rounding=ROUND_HALF_UP
        )
    )


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def count_frames(path):
    info = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-count_frames",
                "-show_entries",
                "stream=nb_read_frames",
                "-of",
                "json",
                str(path),
            ]
        )
    )
    return int(info["streams"][0]["nb_read_frames"])


def audio_peak(path):
    """Measure floating-point PCM without holding a film's audio in memory."""
    peak = 0.0
    with subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-i",
            str(path),
            "-map",
            "0:a:0",
            "-f",
            "f32le",
            "-",
        ],
        stdout=subprocess.PIPE,
    ) as proc:
        while chunk := proc.stdout.read(4 * 65536):
            values = array.array("f")
            values.frombytes(chunk)
            if any(not math.isfinite(v) for v in values):
                proc.kill()
                raise ValueError("Audio contains non-finite samples")
            if values:
                peak = max(peak, abs(min(values)), abs(max(values)))
        if proc.wait():
            raise ValueError(f"Could not decode audio: {path}")
    return peak


def cached(path, key):
    sidecar = path.with_suffix(path.suffix + ".json")
    if not path.is_file() or not sidecar.is_file():
        return False
    try:
        info = read(sidecar)
        return info["key"] == key and info["output"] == fingerprint(path, {})
    except (ValueError, KeyError, OSError):
        return False


def record_cache(path, key, **extra):
    write(
        path.with_suffix(path.suffix + ".json"),
        dict(key=key, output=fingerprint(path, {}), **extra),
    )


def load_inputs(manifest_path, media_path, titles_path, audio_path, fps):
    manifest = read(manifest_path)
    timeline = build(manifest, fps)
    media = read(media_path)
    titles = read(titles_path) if titles_path else {}
    audio = read(audio_path) if audio_path else {}
    inputs = [p for p in (manifest_path, media_path, titles_path, audio_path) if p]
    # Keep only the selected sequence's files in the render plan; validate it below.
    return manifest, timeline, media, titles, audio, inputs


def plan_sequence(
    seq, media, media_path, titles, titles_path, audio, audio_path, a, inputs
):
    metadata = {}

    def inspect(path):
        if path not in metadata:
            if not Path(path).is_file():
                raise ValueError(f"Missing media: {path}")
            metadata[path] = probe(path)
            inputs.append(path)
        return metadata[path]

    def video_info(info, base, alpha=False):
        info = dict(info)
        info["path"] = str(resolve(base, info["path"]))
        data = inspect(info["path"])
        v = next((s for s in data["streams"] if s["codec_type"] == "video"), None)
        if v is None or (v["width"], v["height"]) != (a.width, a.height):
            raise ValueError(f"Expected {a.width}×{a.height} media: {info['path']}")
        if (
            any(
                abs(float(s.get("rotation", 0))) > 0.001
                for s in v.get("side_data_list", [])
            )
            or abs(float(v.get("tags", {}).get("rotate", 0))) > 0.001
        ):
            raise ValueError(
                f"Apply display rotation during preparation: {info['path']}"
            )
        if alpha:
            if not v.get("pix_fmt", "").startswith(
                ("yuva", "rgba", "argb", "bgra", "abgr")
            ):
                raise ValueError(f"Title has no alpha channel: {info['path']}")
            if info.get("still"):
                if v.get("codec_name") not in ("png", "webp", "tiff"):
                    raise ValueError(
                        "Static titles must be a single PNG/WebP/TIFF image"
                    )
            elif (
                Fraction(v["r_frame_rate"]) != a.fps
                or int(v["nb_frames"]) != info["frames"]
            ):
                raise ValueError(f"Title fps/frame count mismatch: {info['path']}")
        else:
            if not all(
                v.get(k) == "bt709"
                for k in ("color_transfer", "color_primaries", "color_space")
            ):
                raise ValueError(
                    f"Render needs approved Rec.709 SDR copies; use prepare_media.py first: {info['path']}"
                )
            if (
                Fraction(v["r_frame_rate"]) != a.fps
                or Fraction(v["avg_frame_rate"]) != a.fps
                or int(v["nb_frames"]) != info["frames"]
            ):
                raise ValueError(f"Media fps/frame count mismatch: {info['path']}")
            if abs(float(v.get("start_time", 0))) > 0.5 / a.fps:
                raise ValueError(
                    f"Normalize nonzero video start timestamps: {info['path']}"
                )
        if not isinstance(info["frames"], int) or info["frames"] <= 0:
            raise ValueError("Media frame counts must be positive integers")
        return info, data

    shots, by_id = [], {}
    for section in seq["sections"]:
        title = None
        if section["id"] in titles:
            title, _ = video_info(titles[section["id"]], titles_path, alpha=True)
            title["frames"] = min(title["frames"], section["frames"])
        for original in section["shots"]:
            shot = dict(original)
            info, data = video_info(media[shot["id"]], media_path)
            if shot["out"] > info["frames"]:
                raise ValueError(f"Source interval exceeds editing copy: {shot['id']}")
            shot.update(media=info, title=None)
            if title and shot["start"] < section["start"] + title["frames"]:
                shot["title"] = dict(
                    title,
                    offset=shot["start"] - section["start"],
                    visible_frames=min(
                        shot["frames"],
                        section["start"] + title["frames"] - shot["start"],
                    ),
                )
            shots.append(shot)
            by_id[shot["id"]] = shot
    music = None
    if audio.get("music"):
        music = dict(audio["music"])
        music["path"] = str(resolve(audio_path, music["path"]))
        music["gain"] = number(music.get("gain", 1), "music gain")
        data = inspect(music["path"])
        stream = next((s for s in data["streams"] if s["codec_type"] == "audio"), None)
        if (
            stream is None
            or float(stream.get("duration", data["format"]["duration"]))
            + 0.5 / SAMPLE_RATE
            < seq["seconds"]
        ):
            raise ValueError(
                "Music must cover the full selected sequence; use build_music.py"
            )
    dialogue = []
    for item in audio.get("dialogue", []):
        shot = by_id.get(item["shot"])
        if shot is None:
            raise ValueError(
                f"Dialogue shot is not in selected sequence: {item['shot']}"
            )
        if shot.get("kind") != "Video":
            raise ValueError(
                f"Dialogue requires a regular Video, not a Live Photo/still: {shot['id']}"
            )
        start = frames(number(item["start"], "dialogue start"), a.fps)
        end = frames(number(item["end"], "dialogue end"), a.fps)
        if start < 0 or end <= start or end > shot["frames"]:
            raise ValueError(f"Dialogue exceeds retained shot: {shot['id']}")
        data = inspect(shot["media"]["path"])
        stream = next((s for s in data["streams"] if s["codec_type"] == "audio"), None)
        if (
            stream is None
            or float(stream.get("duration", data["format"]["duration"]))
            + 0.5 / SAMPLE_RATE
            < (shot["in"] + end) / a.fps
        ):
            raise ValueError(
                f"Dialogue source sound is absent or too short: {shot['id']}"
            )
        dialogue.append(
            dict(
                shot=shot["id"],
                path=shot["media"]["path"],
                source_start=shot["in"] + start,
                source_end=shot["in"] + end,
                start=shot["start"] + start,
                end=shot["start"] + end,
                gain=number(item.get("gain", 1), "dialogue gain"),
            )
        )
    dialogue.sort(key=lambda x: x["start"])
    if any(b["start"] < a["end"] for a, b in zip(dialogue, dialogue[1:])):
        raise ValueError(
            "Dialogue intervals overlap; merge/revise them before rendering"
        )
    sound = dict(
        music=music,
        dialogue=dialogue,
        duck_gain=number(audio.get("duck_gain", 0.25), "duck_gain"),
        duck_fade=number(audio.get("duck_fade", 0.25), "duck_fade"),
        master_gain=number(audio.get("master_gain", 1), "master_gain"),
    )
    if sound["duck_gain"] > 1:
        raise ValueError("duck_gain must be between 0 and 1")
    return shots, sound


def picture(shot, a, stats):
    title = shot["title"]
    recipe = dict(
        version=RECIPE,
        source=fingerprint(shot["media"]["path"], {}),
        source_in=shot["in"],
        source_out=shot["out"],
        fps=a.fps,
        width=a.width,
        height=a.height,
        title=dict(
            source=fingerprint(title["path"], {}),
            offset=title["offset"],
            visible_frames=title["visible_frames"],
            still=title.get("still", False),
        )
        if title
        else None,
    )
    key = digest(recipe)
    dest = a.cache_dir / f"picture-{key}.mkv"
    for output in (dest, dest.with_suffix(dest.suffix + ".json")):
        protect(output, a.protected)
    if cached(dest, key):
        stats["picture_hits"] += 1
        return dest
    with tempfile.TemporaryDirectory(dir=a.cache_dir) as temp:
        path = Path(temp) / "picture.mkv"
        args = [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-y",
            "-noautorotate",
            "-i",
            shot["media"]["path"],
        ]
        filters = [
            f"[0:v]trim=start_frame={shot['in']}:end_frame={shot['out']},setpts=PTS-STARTPTS,setsar=1[base]"
        ]
        if title:
            if title.get("still"):
                args += ["-loop", "1", "-framerate", str(a.fps)]
            args += ["-noautorotate", "-i", title["path"]]
            offset = 0 if title.get("still") else title["offset"]
            filters += [
                f"[1:v]trim=start_frame={offset}:end_frame={offset + title['visible_frames']},setpts=PTS-STARTPTS[title]",
                "[base][title]overlay=eof_action=pass:repeatlast=0:format=auto,format=yuv420p[out]",
            ]
        else:
            filters += ["[base]format=yuv420p[out]"]
        run(
            args
            + [
                "-filter_complex",
                ";".join(filters),
                "-map",
                "[out]",
                "-an",
                "-frames:v",
                shot["frames"],
                "-c:v",
                "ffv1",
                "-level",
                "3",
                "-threads",
                "2",
                path,
            ]
        )
        if count_frames(path) != shot["frames"]:
            raise ValueError(f"Picture cache frame count mismatch: {shot['id']}")
        path.replace(dest)
    record_cache(dest, key)
    stats["picture_misses"] += 1
    return dest


def minimum(expressions):
    if not expressions:
        return "1"
    if len(expressions) == 1:
        return expressions[0]
    mid = len(expressions) // 2
    return f"min({minimum(expressions[:mid])},{minimum(expressions[mid:])})"


def duck_expression(sound, fps):
    dips = []
    gain, fade = sound["duck_gain"], sound["duck_fade"]
    for d in sound["dialogue"]:
        start, end = d["start"] / fps, d["end"] / fps
        if fade:
            dips.append(
                f"if(lt(t,{start - fade}),1,if(lt(t,{start}),1-(1-{gain})*(t-({start - fade}))/{fade},"
                f"if(lt(t,{end}),{gain},if(lt(t,{end + fade}),{gain}+(1-{gain})*(t-{end})/{fade},1))))"
            )
        else:
            dips.append(f"if(between(t,{start},{end}),{gain},1)")
    return minimum(dips)


def soundtrack(sound, seq, a, stats):
    dependencies = [t["path"] for t in sound["dialogue"]]
    if sound["music"]:
        dependencies.append(sound["music"]["path"])
    key = digest(
        dict(
            version=RECIPE,
            sound=sound,
            frames=seq["frames"],
            fps=a.fps,
            inputs={p: fingerprint(p, {}) for p in dependencies},
        )
    )
    dest = a.cache_dir / f"audio-{key}.wav"
    for output in (dest, dest.with_suffix(dest.suffix + ".json")):
        protect(output, a.protected)
    if cached(dest, key):
        stats["audio_hit"] = True
        sidecar = read(dest.with_suffix(dest.suffix + ".json"))
        peak = number(
            sidecar["peak"] if "peak" in sidecar else audio_peak(dest),
            "cached audio peak",
        )
        return dest, peak
    args = ["ffmpeg", "-v", "error", "-nostdin", "-y"]
    filters, labels = [], []
    index = 0
    if sound["music"]:
        args += ["-i", sound["music"]["path"]]
        envelope = duck_expression(sound, a.fps)
        # A small audio block gives smooth ramps while keeping expression evaluation inexpensive.
        filters.append(
            f"[0:a]aresample={SAMPLE_RATE},aformat=sample_fmts=fltp:channel_layouts=stereo,"
            f"asetpts=PTS-STARTPTS,asetnsamples=n=128:p=0,"
            f"volume='{sound['music']['gain']}*({envelope})':eval=frame[music]"
        )
        labels.append("[music]")
        index = 1
    for i, d in enumerate(sound["dialogue"]):
        args += ["-i", d["path"]]
        length = (d["source_end"] - d["source_start"]) / a.fps
        fade = min(0.01, length / 2)
        filters.append(
            f"[{index}:a]aresample={SAMPLE_RATE},aformat=sample_fmts=fltp:channel_layouts=stereo,"
            f"atrim=start_sample={samples(d['source_start'], a.fps)}:end_sample={samples(d['source_end'], a.fps)},"
            f"asetpts=PTS-STARTPTS,volume={d['gain']},afade=t=in:d={fade},afade=t=out:st={length - fade}:d={fade},"
            f"adelay={samples(d['start'], a.fps)}S:all=1[d{i}]"
        )
        labels.append(f"[d{i}]")
        index += 1
    if not labels:
        args += ["-f", "lavfi", "-i", f"anullsrc=r={SAMPLE_RATE}:cl=stereo"]
        filters.append("[0:a]anull[silence]")
        labels = ["[silence]"]
    filters.append(
        "".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=longest,"
        f"volume={sound['master_gain']},apad,atrim=end_sample={samples(seq['frames'], a.fps)}[out]"
    )
    with tempfile.TemporaryDirectory(dir=a.cache_dir) as temp:
        path = Path(temp) / "audio.wav"
        run(
            args
            + [
                "-filter_complex",
                ";".join(filters),
                "-map",
                "[out]",
                "-ar",
                SAMPLE_RATE,
                "-ac",
                "2",
                "-c:a",
                "pcm_f32le",
                path,
            ]
        )
        path.replace(dest)
    peak = audio_peak(dest)
    record_cache(dest, key, peak=peak)
    stats["audio_hit"] = False
    return dest, peak


def verify(path, expected_frames, a):
    metadata = probe(path)
    video = next(s for s in metadata["streams"] if s["codec_type"] == "video")
    audio = next(s for s in metadata["streams"] if s["codec_type"] == "audio")
    actual = count_frames(path)
    if (
        actual != expected_frames
        or (video["width"], video["height"]) != (a.width, a.height)
        or Fraction(video["avg_frame_rate"]) != a.fps
    ):
        raise ValueError("Rendered picture length/dimensions/fps mismatch")
    if not all(
        video.get(k) == "bt709"
        for k in ("color_transfer", "color_primaries", "color_space")
    ):
        raise ValueError("Rendered film lacks Rec.709 tags")
    duration = expected_frames / a.fps
    if (
        abs(float(video["duration"]) - duration) > 0.5 / a.fps
        or abs(float(audio["duration"]) - duration) > 2 / SAMPLE_RATE
    ):
        raise ValueError("Rendered audio/video duration mismatch")
    run(["ffmpeg", "-v", "error", "-xerror", "-nostdin", "-i", path, "-f", "null", "-"])
    peak = audio_peak(path)
    if peak > a.max_peak:
        raise ValueError(
            f"Encoded audio peak {peak:.4f} exceeds --max-peak {a.max_peak}; reduce master_gain and retry"
        )
    return dict(
        frames=actual,
        seconds=duration,
        decoded=True,
        rec709=True,
        audio_sample_peak=peak,
        audio_peak_dbfs=20 * math.log10(peak) if peak else None,
        audio_channels=audio["channels"],
        sample_rate=int(audio["sample_rate"]),
    )


def render(a):
    manifest = read(a.manifest)
    a.fps = a.fps if a.fps is not None else manifest.get("fps", 30)
    if (
        not isinstance(a.fps, int)
        or min(a.fps, a.width, a.height) <= 0
        or a.width % 2
        or a.height % 2
    ):
        raise ValueError("Use positive integer fps and positive even dimensions")
    if not 0 <= a.crf <= 51:
        raise ValueError("CRF must be between 0 and 51")
    for value, name in [(a.fade_in, "fade-in"), (a.fade_out, "fade-out")]:
        number(value, name)
    number(a.max_peak, "max-peak", 0.0001)
    if a.max_peak > 1:
        raise ValueError("max-peak must be <= 1")
    if a.output.suffix.lower() != ".mp4":
        raise ValueError("Output must be an .mp4 file")
    manifest, timeline, media, titles, audio, inputs = load_inputs(
        a.manifest, a.media, a.titles, a.audio, a.fps
    )
    seq = next((s for s in timeline["sequences"] if s["name"] == a.sequence), None)
    if seq is None:
        raise ValueError("Selected sequence does not exist or is empty")
    if a.full:
        if a.duration is not None or a.frames is not None:
            raise ValueError("--full cannot be combined with --duration/--frames")
        start, end = 0, seq["frames"]
    else:
        if a.duration is None and a.frames is None:
            raise ValueError("An excerpt needs --duration or --frames")
        start = (
            a.start_frame
            if a.start_frame is not None
            else frames(number(a.start, "start"), a.fps)
        )
        length = (
            a.frames
            if a.frames is not None
            else frames(number(a.duration, "duration"), a.fps)
        )
        end = start + length
        if start < 0 or length <= 0 or end > seq["frames"]:
            raise ValueError("Excerpt must be nonempty and wholly inside the sequence")
    if a.fade_in + a.fade_out > seq["seconds"]:
        raise ValueError("Picture fades exceed full sequence duration")
    shots, sound = plan_sequence(
        seq, media, a.media, titles, a.titles, audio, a.audio, a, inputs
    )
    a.report = a.report or a.output.with_suffix(".render.json")
    outputs = [a.output, a.report]
    if a.review_dir:
        outputs += [
            a.review_dir / f"{name}.png" for name in ("first", "middle", "last")
        ]
    if len({Path(p).resolve() for p in outputs}) != len(outputs):
        raise ValueError("Output/report/review paths must be distinct")
    for output in outputs:
        protect(output, inputs)
    a.protected = inputs + outputs
    input_fingerprints = {str(Path(p).resolve()): fingerprint(p, {}) for p in inputs}
    a.cache_dir.mkdir(parents=True, exist_ok=True)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    stats = dict(picture_hits=0, picture_misses=0)
    selected = [s for s in shots if s["start"] < end and s["end"] > start]
    music, mix_peak = soundtrack(sound, seq, a, stats)
    # Check float audio before AAC can clip samples at full scale.
    if mix_peak > a.max_peak:
        raise ValueError(
            f"Mixed audio peak {mix_peak:.4f} exceeds --max-peak {a.max_peak}; reduce master_gain"
        )
    clips = [picture(s, a, stats) for s in selected]
    with tempfile.TemporaryDirectory(dir=a.output.parent) as temp:
        temp = Path(temp)
        concat = temp / "picture.ffconcat"
        lines = ["ffconcat version 1.0"]
        for path, shot in zip(clips, selected):
            text = str(path.resolve())
            if "\n" in text or "\r" in text:
                raise ValueError("FFconcat paths cannot contain line breaks")
            lines += [
                "file '" + text.replace("'", "'\\''") + "'",
                f"duration {shot['frames'] / a.fps:.12f}",
            ]
        concat.write_text("\n".join(lines) + "\n")
        offset = start - selected[0]["start"]
        count = end - start
        vf = f"trim=start_frame={offset}:end_frame={offset + count},settb=expr=1/{a.fps},setpts=N+{start}"
        if a.fade_in:
            vf += f",fade=t=in:st=0:d={a.fade_in}"
        if a.fade_out:
            vf += f",fade=t=out:st={seq['seconds'] - a.fade_out}:d={a.fade_out}"
        vf += ",setpts=PTS-STARTPTS,format=yuv420p"
        filters = f"[0:v]{vf}[v];[1:a]atrim=start_sample={samples(start, a.fps)}:end_sample={samples(end, a.fps)},asetpts=PTS-STARTPTS[a]"
        movie = temp / "film.mp4"
        run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                concat,
                "-i",
                music,
                "-filter_complex",
                filters,
                "-map",
                "[v]",
                "-map",
                "[a]",
                "-c:v",
                "libx264",
                "-threads",
                "2",
                "-crf",
                a.crf,
                "-preset",
                a.preset,
                "-x264-params",
                "colorprim=bt709:transfer=bt709:colormatrix=bt709",
                "-color_primaries",
                "bt709",
                "-color_trc",
                "bt709",
                "-colorspace",
                "bt709",
                "-r",
                a.fps,
                "-fps_mode",
                "cfr",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-ar",
                SAMPLE_RATE,
                "-ac",
                "2",
                "-movflags",
                "+faststart",
                movie,
            ]
        )
        verification = verify(movie, count, a)
        review = []
        if a.review_dir:
            a.review_dir.mkdir(parents=True, exist_ok=True)
            for name, frame in [
                ("first", 0),
                ("middle", count // 2),
                ("last", count - 1),
            ]:
                path = a.review_dir / f"{name}.png"
                run(
                    [
                        "ffmpeg",
                        "-v",
                        "error",
                        "-nostdin",
                        "-y",
                        "-i",
                        movie,
                        "-vf",
                        f"select=eq(n\\,{frame})",
                        "-frames:v",
                        "1",
                        path,
                    ]
                )
                review.append(str(path.resolve()))
        report = dict(
            version=RECIPE,
            output=str(a.output.resolve()),
            manifest=str(a.manifest.resolve()),
            manifest_sha256=digest(manifest),
            input_fingerprints=input_fingerprints,
            manifest_snapshot=manifest,
            sequence=a.sequence,
            full=a.full,
            start_frame=start,
            end_frame=end,
            fps=a.fps,
            dimensions=[a.width, a.height],
            encoding=dict(crf=a.crf, preset=a.preset),
            picture_fades=dict(fade_in=a.fade_in, fade_out=a.fade_out),
            shots=[
                dict(
                    id=s["id"],
                    start=s["start"],
                    end=s["end"],
                    source_in=s["in"],
                    source_out=s["out"],
                    path=s["media"]["path"],
                    fingerprint=fingerprint(s["media"]["path"], {}),
                )
                for s in shots
            ],
            titles=titles,
            audio_config_snapshot=audio,
            audio_plan=sound,
            mixed_sample_peak=mix_peak,
            cache=stats,
            verification=verification,
            review_frames=review,
            limits=[
                "No shot selection or subjective color/dialogue/music approval is automated.",
                "Only explicitly supplied dialogue intervals are audible; all other source sound is muted.",
                "Audio check is decoded sample peak, not an intersample true-peak/loudness measurement.",
            ],
        )
        if any(
            fingerprint(path, {}) != value for path, value in input_fingerprints.items()
        ):
            raise ValueError(
                "An input changed during rendering; retry with a stable manifest/media version"
            )
        movie.replace(a.output)
        write(a.report, report)
    print(
        f"Rendered {count} frames ({count / a.fps:.3f}s), full-film frames {start}–{end}; "
        + f"audio peak {verification['audio_sample_peak']:.4f}; picture cache {stats['picture_hits']} hit(s), {stats['picture_misses']} new"
    )
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument(
        "media", type=Path, help="Approved full-length SDR map from prepare_media.py"
    )
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--full", action="store_true")
    mode.add_argument(
        "--start", type=float, help="Excerpt start in full-sequence seconds"
    )
    mode.add_argument("--start-frame", type=int, help="Exact excerpt start frame")
    length = p.add_mutually_exclusive_group()
    length.add_argument("--duration", type=float)
    length.add_argument("--frames", type=int, help="Exact excerpt length")
    p.add_argument("--sequence", default="main")
    p.add_argument("--titles", type=Path)
    p.add_argument(
        "--audio",
        type=Path,
        help="JSON with full-sequence music and reviewed dialogue intervals",
    )
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--report", type=Path, help="Default: OUTPUT.render.json")
    p.add_argument("--cache-dir", required=True, type=Path)
    p.add_argument(
        "--review-dir", type=Path, help="Optional first/middle/last PNG frames"
    )
    p.add_argument("--fps", type=int, help="Default: manifest fps or 30")
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--height", type=int, default=1080)
    p.add_argument("--crf", type=int, default=18)
    p.add_argument("--preset", default="fast")
    p.add_argument(
        "--fade-in",
        type=float,
        default=0,
        help="Optional picture fade at full-film opening, in seconds",
    )
    p.add_argument(
        "--fade-out",
        type=float,
        default=0,
        help="Optional picture fade at full-film ending, in seconds",
    )
    p.add_argument(
        "--max-peak",
        type=float,
        default=0.98,
        help="Reject mixed/encoded sample peaks above this linear amplitude",
    )
    a = p.parse_args()
    try:
        render(a)
    except (
        ValueError,
        KeyError,
        OSError,
        StopIteration,
        subprocess.CalledProcessError,
    ) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
