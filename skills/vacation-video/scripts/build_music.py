#!/usr/bin/env python3
"""Assemble section-aligned music with explicit fades, gaps and source bounds."""

import argparse
import tempfile
from pathlib import Path

from build_timeline import build
from video_common import number, probe, protect, read, resolve, run, write


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument(
        "music",
        type=Path,
        help="JSON {sequence, tracks:[{path,first_section,last_section,...}]}",
    )
    p.add_argument(
        "--output", required=True, type=Path, help="48 kHz stereo PCM WAV guide"
    )
    p.add_argument("--report", required=True, type=Path)
    p.add_argument("--fps", type=int, default=30)
    a = p.parse_args()
    try:
        if a.output.suffix.lower() != ".wav":
            raise ValueError("Music output must be a .wav file")
        config = read(a.music)
        timeline = build(read(a.manifest), a.fps)
        seq = next(
            (
                s
                for s in timeline["sequences"]
                if s["name"] == config.get("sequence", "main")
            ),
            None,
        )
        if seq is None:
            raise ValueError("Music sequence not found")
        sections = {s["id"]: s for s in seq["sections"]}
        tracks, previous = [], 0
        inputs = [a.manifest, a.music]
        for i, track in enumerate(config["tracks"]):
            start = sections[track["first_section"]]["start"] / a.fps
            end = sections[track["last_section"]]["end"] / a.fps
            if start < previous or end <= start:
                raise ValueError("Music chapters must be ordered and must not overlap")
            path = resolve(a.music, track["path"])
            inputs.append(path)
            gap = number(track.get("quiet_gap", 0), "quiet_gap")
            source_in = number(track.get("source_in", 0), "source_in")
            gain = number(track.get("gain", 0.45), "gain")
            fade_in = number(track.get("fade_in", 2.5), "fade_in")
            fade_out = number(track.get("fade_out", 7), "fade_out")
            duration = end - start - gap
            if duration <= 0 or fade_in + fade_out > duration:
                raise ValueError("Gap/fades do not fit music chapter")
            source_duration = float(probe(path)["format"]["duration"])
            if source_in + duration > source_duration + 0.001:
                raise ValueError(f"Music source too short: {path}")
            tracks.append(
                dict(
                    path=str(path),
                    start=start + gap,
                    end=end,
                    duration=duration,
                    source_in=source_in,
                    gain=gain,
                    fade_in=fade_in,
                    fade_out=fade_out,
                    quiet_gap=gap,
                )
            )
            previous = end
        if not tracks:
            raise ValueError("At least one music track is required")
        for output in (a.output, a.report):
            protect(output, inputs)
        protect(a.output, [a.report])
        a.output.parent.mkdir(parents=True, exist_ok=True)
        # Render from originals each time; no repeated in-place attenuation.
        args = ["ffmpeg", "-v", "error", "-nostdin", "-y"]
        filters = []
        for i, t in enumerate(tracks):
            args += ["-i", t["path"]]
            delay = round(t["start"] * 48000)
            filters.append(
                f"[{i}:a]atrim=start={t['source_in']}:duration={t['duration']},asetpts=PTS-STARTPTS,"
                f"aresample=48000,aformat=channel_layouts=stereo,volume={t['gain']},"
                f"afade=t=in:d={t['fade_in']},afade=t=out:st={t['duration'] - t['fade_out']}:d={t['fade_out']},"
                f"adelay={delay}S:all=1[m{i}]"
            )
        filters.append(
            "".join(f"[m{i}]" for i in range(len(tracks)))
            + f"amix=inputs={len(tracks)}:normalize=0:duration=longest,apad,atrim=end_sample={round(seq['frames'] / a.fps * 48000)}[out]"
        )
        with tempfile.TemporaryDirectory(dir=a.output.parent) as tmp:
            dest = Path(tmp) / "music.wav"
            run(
                args
                + [
                    "-filter_complex",
                    ";".join(filters),
                    "-map",
                    "[out]",
                    "-ar",
                    "48000",
                    "-ac",
                    "2",
                    "-c:a",
                    "pcm_s24le",
                    dest,
                ]
            )
            dest.replace(a.output)
        write(
            a.report,
            dict(
                sequence=seq["name"],
                frames=seq["frames"],
                fps=a.fps,
                path=str(a.output.resolve()),
                tracks=tracks,
                review="music only; no dialogue dips; listen to handoffs before approval",
            ),
        )
    except (ValueError, KeyError) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
