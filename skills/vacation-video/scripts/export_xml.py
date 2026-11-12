#!/usr/bin/env python3
"""Export a selected manifest sequence to local FCP7 XML; Resolve import remains untested."""

import argparse
import hashlib
import pathlib
import tempfile
import xml.etree.ElementTree as E
from fractions import Fraction

from build_timeline import build
from validate_resolve_xml import validate
from video_common import probe, protect, read, resolve

FPS, WIDTH, HEIGHT = 30, 1920, 1080


def el(p, t, v=None, **attrs):
    n = E.SubElement(p, t, attrs)
    if v is not None:
        n.text = str(v)
    return n


def rate(p):
    r = el(p, "rate")
    el(r, "timebase", FPS)
    el(r, "ntsc", "FALSE")


def timecode(p):
    t = el(p, "timecode")
    rate(t)
    el(t, "string", "00:00:00:00")
    el(t, "frame", 0)
    el(t, "displayformat", "NDF")


def videochars(p):
    s = el(p, "samplecharacteristics")
    rate(s)
    el(s, "width", WIDTH)
    el(s, "height", HEIGHT)
    el(s, "anamorphic", "FALSE")
    el(s, "pixelaspectratio", "square")
    el(s, "fielddominance", "none")
    el(s, "colordepth", 24)


def audiochars(p):
    s = el(p, "samplecharacteristics")
    el(s, "depth", 24)
    el(s, "samplerate", 48000)


class Export:
    def __init__(self, name, frames):
        self.root = E.Element("xmeml", version="5")
        self.seq = el(self.root, "sequence", id="sequence-" + name.replace(" ", "-"))
        self.name = name
        self.frames = frames
        self.files = set()
        el(self.seq, "name", name)
        el(self.seq, "duration", frames)
        rate(self.seq)
        el(self.seq, "in", 0)
        el(self.seq, "out", frames)
        timecode(self.seq)
        m = el(self.seq, "media")
        v = el(m, "video")
        videochars(el(v, "format"))
        self.v1 = el(v, "track")
        self.v2 = el(v, "track")
        a = el(m, "audio")
        el(a, "numOutputChannels", 2)
        audiochars(el(a, "format"))
        outputs = el(a, "outputs")
        g = el(outputs, "group")
        el(g, "index", 1)
        el(g, "numchannels", 2)
        el(g, "downmix", 0)
        for index in [1, 2]:
            el(el(g, "channel"), "index", index)
        self.audio = [el(a, "track") for _ in range(4)]
        for index, track in enumerate(self.audio):
            el(track, "outputchannelindex", index % 2 + 1)

    def file(self, parent, info, fid, audio=False):
        f = el(parent, "file", id=fid)
        if fid in self.files:
            return
        self.files.add(fid)
        path = pathlib.Path(info["path"]).resolve()
        el(f, "name", path.name)
        el(f, "pathurl", path.as_uri())
        rate(f)
        el(f, "duration", info["frames"])
        timecode(f)
        m = el(f, "media")
        if audio:
            a = el(m, "audio")
            audiochars(a)
            el(a, "channelcount", 2)
        else:
            v = el(m, "video")
            videochars(v)
            if info.get("alpha"):
                el(v, "alphatype", "straight")

    def clip(
        self,
        track,
        cid,
        name,
        info,
        start,
        end,
        sourcein,
        sourceout,
        audio=False,
        channel=1,
    ):
        if (
            end - start != sourceout - sourcein
            or sourceout > info["frames"]
            or min(start, sourcein) < 0
            or end <= start
        ):
            raise ValueError(f"Invalid clip bounds: {cid}")
        c = el(track, "clipitem", id=cid)
        el(c, "name", name)
        el(c, "enabled", "TRUE")
        el(c, "duration", info["frames"])
        rate(c)
        el(c, "start", start)
        el(c, "end", end)
        el(c, "in", sourcein)
        el(c, "out", sourceout)
        self.file(
            c,
            info,
            ("audio-file-" if audio else "video-file-")
            + hashlib.sha256(
                str(pathlib.Path(info["path"]).resolve()).encode()
            ).hexdigest()[:16],
            audio,
        )
        if audio:
            st = el(c, "sourcetrack")
            el(st, "mediatype", "audio")
            el(st, "trackindex", channel)
        else:
            el(c, "anamorphic", "FALSE")
            el(c, "pixelaspectratio", "square")
            el(c, "alphatype", "straight" if info.get("alpha") else "none")
            el(c, "compositemode", "normal")
            if info.get("still"):
                el(c, "stillframe", "TRUE")
        return c

    def link(self, clips, refs):
        for c in clips:
            for ref, typ, track, index in refs:
                l = el(c, "link")
                el(l, "linkclipref", ref)
                el(l, "mediatype", typ)
                el(l, "trackindex", track)
                el(l, "clipindex", index)
                if typ == "audio":
                    el(l, "groupindex", 1)

    def marker(self, name, start, end, comment=""):
        m = el(self.seq, "marker")
        el(m, "name", name)
        el(m, "comment", comment)
        el(m, "in", start)
        el(m, "out", end - 1)

    def write(self, path):
        for tr in [self.v1, self.v2] + self.audio:
            el(tr, "enabled", "TRUE")
            el(tr, "locked", "FALSE")
        E.indent(self.root, space="  ")
        path.write_bytes(
            b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n'
            + E.tostring(self.root, encoding="utf-8")
        )


def media_map(path):
    result = read(path)
    for info in result.values():
        info["path"] = str(resolve(path, info["path"]))
        if not pathlib.Path(info["path"]).is_file() or int(info["frames"]) <= 0:
            raise ValueError(f"Missing/invalid media: {info['path']}")
    return result


def main():
    global FPS, WIDTH, HEIGHT
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=pathlib.Path)
    p.add_argument("media", type=pathlib.Path)
    p.add_argument("--output", required=True, type=pathlib.Path)
    p.add_argument("--sequence", default="main")
    p.add_argument("--name", default="Vacation film")
    p.add_argument(
        "--titles",
        type=pathlib.Path,
        help="Optional section-ID media map, with alpha MOVs",
    )
    p.add_argument(
        "--music", type=pathlib.Path, help="Optional full-sequence stereo WAV"
    )
    p.add_argument(
        "--source-audio",
        action="store_true",
        help="Include unprocessed stereo source sound for regular videos",
    )
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--height", type=int, default=1080)
    a = p.parse_args()
    FPS, WIDTH, HEIGHT = a.fps, a.width, a.height
    try:
        if min(FPS, WIDTH, HEIGHT) <= 0:
            raise ValueError("fps and dimensions must be positive")
        timeline = build(read(a.manifest), FPS)
        seq = next((s for s in timeline["sequences"] if s["name"] == a.sequence), None)
        if seq is None:
            raise ValueError("Sequence not found")
        media = media_map(a.media)
        titles = media_map(a.titles) if a.titles else {}
        inputs = (
            [a.manifest, a.media]
            + [v["path"] for v in media.values()]
            + [v["path"] for v in titles.values()]
        )
        inputs += [v for v in (a.titles, a.music) if v]
        protect(a.output, inputs)
        export = Export(a.name, seq["frames"])
        audio_index = 0
        for section in seq["sections"]:
            for shot in section["shots"]:
                info = media[shot["id"]]
                metadata = probe(info["path"])
                video = next(
                    s for s in metadata["streams"] if s["codec_type"] == "video"
                )
                if (video["width"], video["height"]) != (WIDTH, HEIGHT):
                    raise ValueError(f"Media dimensions do not match XML: {shot['id']}")
                if not info.get("still") and (
                    Fraction(video["r_frame_rate"]) != FPS
                    or int(video["nb_frames"]) != info["frames"]
                ):
                    raise ValueError(f"Media fps/frame count mismatch: {shot['id']}")
                clip = export.clip(
                    export.v1,
                    "video-" + shot["id"],
                    shot["id"],
                    info,
                    shot["start"],
                    shot["end"],
                    shot["in"],
                    shot["out"],
                )
                if a.source_audio and shot.get("kind") == "Video":
                    audio = next(
                        (s for s in metadata["streams"] if s["codec_type"] == "audio"),
                        None,
                    )
                    if audio is not None:
                        if audio.get("channels") != 2:
                            raise ValueError(
                                "Source-audio export expects normalized stereo editing copies"
                            )
                        audio_index += 1
                        refs = [
                            (
                                "video-" + shot["id"],
                                "video",
                                1,
                                len(export.v1.findall("clipitem")),
                            )
                        ]
                        clips = [clip]
                        for channel in (1, 2):
                            cid = f"audio-{shot['id']}-{channel}"
                            # Separate file ID gives the audio definition its own media characteristics.
                            audio_info = dict(info)
                            c = export.clip(
                                export.audio[channel - 1],
                                cid,
                                shot["id"] + " source sound",
                                audio_info,
                                shot["start"],
                                shot["end"],
                                shot["in"],
                                shot["out"],
                                True,
                                channel,
                            )
                            clips.append(c)
                            refs.append((cid, "audio", channel, audio_index))
                        export.link(clips, refs)
            if section["id"] in titles:
                info = titles[section["id"]]
                if info.get("still"):
                    raise ValueError(
                        "Use build_titles.py --video for animated XML titles"
                    )
                title_video = next(
                    v
                    for v in probe(info["path"])["streams"]
                    if v["codec_type"] == "video"
                )
                if (
                    Fraction(title_video["r_frame_rate"]) != FPS
                    or int(title_video["nb_frames"]) != info["frames"]
                    or (title_video["width"], title_video["height"]) != (WIDTH, HEIGHT)
                    or not title_video.get("pix_fmt", "").startswith(
                        ("yuva", "rgba", "argb", "bgra", "abgr")
                    )
                ):
                    raise ValueError(
                        f"Title dimensions/fps/frames/alpha mismatch: {section['id']}"
                    )
                frames = min(info["frames"], section["frames"])
                export.clip(
                    export.v2,
                    "title-" + section["id"],
                    section["title"],
                    info,
                    section["start"],
                    section["start"] + frames,
                    0,
                    frames,
                )
            export.marker(section["title"], section["start"], section["end"])
        if a.music:
            metadata = probe(a.music)
            audio = next(s for s in metadata["streams"] if s["codec_type"] == "audio")
            if (
                audio.get("channels") != 2
                or float(metadata["format"]["duration"]) + 1 / FPS < seq["seconds"]
            ):
                raise ValueError("Music must be stereo and cover the sequence")
            info = dict(path=str(a.music.resolve()), frames=seq["frames"])
            clips, refs = [], []
            for channel in (1, 2):
                cid = f"music-{channel}"
                clips.append(
                    export.clip(
                        export.audio[channel + 1],
                        cid,
                        "Music",
                        info,
                        0,
                        seq["frames"],
                        0,
                        seq["frames"],
                        True,
                        channel,
                    )
                )
                refs.append((cid, "audio", channel + 2, 1))
            export.link(clips, refs)
        a.output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=a.output.parent) as tmp:
            temp = pathlib.Path(tmp) / "sequence.xml"
            export.write(temp)
            validate(temp)
            temp.replace(a.output)
        print("Wrote", a.output, "; structure checked; Resolve import not tested")
    except (ValueError, KeyError) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
