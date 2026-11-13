"""Synthetic integration checks; never opens a trip inventory or private media."""

import array
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from build_timeline import build
from validate_resolve_xml import validate
from video_common import read, write


@unittest.skipUnless(
    shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires FFmpeg"
)
class ToolIntegration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="vacation-tools-")
        self.root = Path(self.tmp.name)
        self.media = self.root / "source.mp4"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=160x90:rate=30:duration=3",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=440:duration=3",
                "-ac",
                "2",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-shortest",
                str(self.media),
            ],
            check=True,
        )
        self.manifest = self.root / "manifest.json"
        write(
            self.manifest,
            dict(
                sections=[
                    dict(
                        id="shore",
                        title="Morning <shore>",
                        subtitle="APRIL 2",
                        ids=["A"],
                    ),
                    dict(id="hill", title="Evening", ids=["B"]),
                ],
                assets=[
                    dict(
                        id="A",
                        selected=True,
                        time="2026-04-02T09:00:00-07:00",
                        kind="Video",
                        trim=[0.2, 1],
                        sourceDuration=3,
                        plannedDuration=1,
                    ),
                    dict(
                        id="B",
                        selected=True,
                        time="2026-04-02T18:00:00-07:00",
                        kind="Live Photo",
                        trim=[0.3, 1],
                        sourceDuration=3,
                        plannedDuration=1,
                    ),
                ],
            ),
        )
        self.sources = self.root / "sources.json"
        write(
            self.sources,
            dict(
                A=dict(path="source.mp4", kind="Video"),
                B=dict(path="source.mp4", kind="Live Photo"),
            ),
        )

    def tearDown(self):
        self.tmp.cleanup()

    def cli(self, name, *args, success=True):
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / name), *map(str, args)],
            capture_output=True,
            text=True,
        )
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
        return result

    def test_prepare_cache_music_xml_and_selection_roundtrip(self):
        media_map = self.root / "media.json"
        args = [
            self.sources,
            "--output-dir",
            self.root / "normalized",
            "--output",
            media_map,
            "--width",
            160,
            "--height",
            90,
        ]
        self.cli("prepare_media.py", *args)
        mapping = read(media_map)
        self.assertEqual(mapping["A"]["frames"], 90)
        self.assertEqual(mapping["B"]["frames"], 90)
        stamp = Path(mapping["A"]["path"]).stat().st_mtime_ns
        self.assertIn("Cached A", self.cli("prepare_media.py", *args).stdout)
        self.assertEqual(Path(mapping["A"]["path"]).stat().st_mtime_ns, stamp)
        self.cli("prepare_media.py", *args, "--crf", 25)
        self.assertNotEqual(Path(mapping["A"]["path"]).stat().st_mtime_ns, stamp)
        music_config = self.root / "music.json"
        write(
            music_config,
            dict(
                tracks=[
                    dict(
                        path="source.mp4",
                        first_section="shore",
                        last_section="shore",
                        fade_in=0.1,
                        fade_out=0.1,
                    ),
                    dict(
                        path="source.mp4",
                        first_section="hill",
                        last_section="hill",
                        quiet_gap=0.2,
                        fade_in=0.1,
                        fade_out=0.1,
                    ),
                ]
            ),
        )
        music = self.root / "music.wav"
        self.cli(
            "build_music.py",
            self.manifest,
            music_config,
            "--output",
            music,
            "--report",
            self.root / "music-report.json",
        )
        raw = subprocess.check_output(
            ["ffmpeg", "-v", "error", "-i", str(music), "-f", "f32le", "-"]
        )
        samples = array.array("f")
        samples.frombytes(raw)
        self.assertEqual(len(samples), 2 * 48000 * 2)
        self.assertGreater(max(abs(x) for x in samples), 0.01)
        self.assertEqual(
            max(abs(x) for x in samples[48000 * 2 : int(1.19 * 48000) * 2]), 0
        )
        self.cli(
            "build_storyboard.py", self.manifest, "--output-dir", self.root / "review"
        )
        page = (self.root / "review/storyboard.html").read_text()
        self.assertIn("Morning \\u003cshore>", page)
        selections = self.root / "selections.json"
        write(selections, dict(asset_ids=["A", "B"], selected=["B"]))
        self.cli(
            "build_storyboard.py",
            self.manifest,
            "--output-dir",
            self.root / "review",
            "--selections",
            selections,
        )
        derived = read(self.root / "review/storyboard-plan.json")
        self.assertEqual([a["id"] for a in derived["assets"] if a["selected"]], ["B"])
        self.assertEqual(
            read(self.root / "review/timeline.json")["sequences"][0]["frames"], 30
        )
        self.assertTrue(read(self.manifest)["assets"][0]["selected"])
        output = self.root / "film.xml"
        self.cli(
            "export_xml.py",
            self.manifest,
            media_map,
            "--output",
            output,
            "--music",
            music,
            "--source-audio",
            "--width",
            160,
            "--height",
            90,
        )
        self.assertEqual(validate(output)[0], 1)
        self.cli(
            "export_xml.py",
            self.manifest,
            media_map,
            "--output",
            output,
            "--fps",
            24,
            "--width",
            160,
            "--height",
            90,
            success=False,
        )

    def test_still_media_and_rebased_storyboard(self):
        poster = self.root / "poster #1.png"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(self.media),
                "-frames:v",
                "1",
                str(poster),
            ],
            check=True,
        )
        write(self.sources, {"P": {"path": poster.name, "kind": "Still photo"}})
        mapping = self.root / "stills.json"
        self.cli(
            "prepare_media.py",
            self.sources,
            "--output-dir",
            self.root / "still-out",
            "--output",
            mapping,
            "--still-seconds",
            1,
            "--width",
            160,
            "--height",
            90,
        )
        self.assertEqual(read(mapping)["P"]["frames"], 30)
        manifest = read(self.manifest)
        manifest["assets"][0]["image"] = poster.name
        write(self.manifest, manifest)
        self.cli(
            "build_storyboard.py", self.manifest, "--output-dir", self.root / "review"
        )
        self.cli(
            "build_storyboard.py",
            self.root / "review/storyboard-plan.json",
            "--output-dir",
            self.root / "review2",
        )
        self.assertEqual(
            read(self.root / "review2/storyboard-plan.json")["assets"][0]["image"],
            "../poster #1.png",
        )

    def test_hdr_requires_explicit_recipe(self):
        hdr = self.root / "hdr.mp4"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(self.media),
                "-an",
                "-c:v",
                "libx264",
                "-x264-params",
                "colorprim=bt2020:transfer=arib-std-b67:colormatrix=bt2020nc",
                str(hdr),
            ],
            check=True,
        )
        write(self.sources, {"H": {"path": "hdr.mp4", "kind": "Video"}})
        output = self.root / "hdr-map.json"
        result = self.cli(
            "prepare_media.py",
            self.sources,
            "--output-dir",
            self.root / "hdr-out",
            "--output",
            output,
            success=False,
        )
        self.assertIn("HDR source needs", result.stderr)
        self.assertFalse(output.exists())

    @unittest.skipUnless(
        os.environ.get("VACATION_TEST_MODEL") and shutil.which("say"),
        "optional local model and macOS speech fixture",
    )
    def test_local_transcription(self):
        speech = self.root / "speech.aiff"
        subprocess.run(
            [
                "say",
                "-o",
                str(speech),
                "We walked along the coast and enjoyed the beautiful sunset.",
            ],
            check=True,
        )
        write(self.sources, {"voice": {"path": "speech.aiff", "kind": "Video"}})
        output = self.root / "transcripts.json"
        self.cli(
            "transcribe.py",
            self.sources,
            "--output",
            output,
            "--model",
            os.environ["VACATION_TEST_MODEL"],
            "--language",
            "en",
        )
        result = read(output)["voice"]
        self.assertEqual(result["language"], "en")
        words = [w for s in result["segments"] for w in s["words"]]
        self.assertTrue(words)
        self.assertTrue(all(w["start"] <= w["end"] for w in words))

    def test_portrait_blur_preserves_foreground_and_crop_is_explicit(self):
        portrait = self.root / "portrait.mp4"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=90x160:rate=30:duration=1",
                "-c:v",
                "libx264",
                str(portrait),
            ],
            check=True,
        )

        def prepare(mode):
            write(
                self.sources,
                {"P": {"path": portrait.name, "kind": "Live Photo", "framing": mode}},
            )
            mapping = self.root / (mode + ".json")
            self.cli(
                "prepare_media.py",
                self.sources,
                "--output-dir",
                self.root / mode,
                "--output",
                mapping,
                "--width",
                160,
                "--height",
                90,
            )
            item = read(mapping)["P"]
            self.assertEqual(item["frames"], 30)
            raw = subprocess.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-i",
                    item["path"],
                    "-frames:v",
                    "1",
                    "-pix_fmt",
                    "rgb24",
                    "-f",
                    "rawvideo",
                    "-",
                ]
            )
            return raw, item

        blurred, info = prepare("blur")
        fitted, _ = prepare("fit")
        filled, _ = prepare("fill")
        self.assertEqual(info["framing"], "blur")
        # The central foreground matches the uncropped fit; side space contains a moving-image backdrop.
        center = [
            abs(blurred[(y * 160 + 80) * 3 + c] - fitted[(y * 160 + 80) * 3 + c])
            for y in range(90)
            for c in range(3)
        ]
        self.assertLess(sum(center) / len(center), 8)
        flat = [fitted[(y * 160 + 10) * 3] for y in range(90)]
        difference = [
            abs(blurred[(y * 160 + 10) * 3 + c] - fitted[(y * 160 + 10) * 3 + c])
            for y in range(90)
            for c in range(3)
        ]
        self.assertGreater(sum(difference) / len(difference), 15)
        self.assertLess(max(flat) - min(flat), 5)
        self.assertNotEqual(blurred, filled)
        write(
            self.sources, {"P": {"path": portrait.name, "framing": "fill", "crop_y": 2}}
        )
        self.cli(
            "prepare_media.py",
            self.sources,
            "--output-dir",
            self.root / "invalid",
            "--output",
            self.root / "bad.json",
            success=False,
        )

    @unittest.skipUnless(importlib.util.find_spec("PIL"), "requires Pillow")
    def test_icc_tagged_rgb_still_converts_to_rec709(self):
        from PIL import Image, ImageCms

        profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
        path = self.root / "profiled.png"
        Image.new("RGB", (120, 90), (80, 145, 210)).save(path, icc_profile=profile)
        write(self.sources, {"P": {"path": path.name, "kind": "Still photo"}})
        output = self.root / "profiled-map.json"
        self.cli(
            "prepare_media.py",
            self.sources,
            "--output-dir",
            self.root / "profiled",
            "--output",
            output,
            "--width",
            160,
            "--height",
            90,
            "--still-seconds",
            0.5,
        )
        media = read(output)["P"]
        self.assertEqual(media["frames"], 15)
        result = json.loads(
            subprocess.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-show_streams",
                    "-of",
                    "json",
                    media["path"],
                ]
            )
        )["streams"][0]
        self.assertTrue(
            all(
                result.get(k) == "bt709"
                for k in ["color_space", "color_transfer", "color_primaries"]
            )
        )

    def test_failures_leave_source_unchanged(self):
        original = self.media.read_bytes()
        self.cli(
            "prepare_media.py",
            self.sources,
            "--output-dir",
            self.root,
            "--output",
            self.media,
            success=False,
        )
        self.assertEqual(self.media.read_bytes(), original)
        manifest = read(self.manifest)
        manifest["assets"][0]["trim"] = [2.5, 1]
        write(self.manifest, manifest)
        self.cli(
            "build_storyboard.py",
            self.manifest,
            "--output-dir",
            self.root / "review",
            success=False,
        )
        self.assertFalse((self.root / "review/storyboard.html").exists())

    @unittest.skipUnless(importlib.util.find_spec("cv2"), "requires OpenCV")
    def test_motion_suggestion_bounds(self):
        out = self.root / "trims.json"
        self.cli("trim_live_motion.py", self.sources, "--output", out)
        for info in read(out).values():
            self.assertGreater(info["trim"][1], 0)
            self.assertGreaterEqual(info["trim"][0], 0)
            self.assertLessEqual(sum(info["trim"]), info["sourceDuration"] + 0.001)

    @unittest.skipUnless(importlib.util.find_spec("PIL"), "requires Pillow")
    def test_alpha_titles_and_xml(self):
        candidates = [
            Path("/System/Library/Fonts/Supplemental/Georgia.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"),
        ]
        font = next((p for p in candidates if p.exists()), None)
        if not font:
            self.skipTest("No test font found")
        titles = self.root / "titles.json"
        self.cli(
            "build_titles.py",
            self.manifest,
            "--output-dir",
            self.root / "titles",
            "--output",
            titles,
            "--font",
            font,
            "--video",
            "--width",
            320,
            "--height",
            180,
        )
        from PIL import Image

        im = Image.open(self.root / "titles/shore.png")
        self.assertEqual(im.mode, "RGBA")
        self.assertEqual(im.getpixel((0, 0))[3], 0)
        self.assertEqual(read(titles)["shore"]["frames"], 30)
        self.cli(
            "prepare_media.py",
            self.sources,
            "--output-dir",
            self.root / "normalized",
            "--output",
            self.root / "media.json",
            "--width",
            320,
            "--height",
            180,
        )
        xml = self.root / "with-titles.xml"
        self.cli(
            "export_xml.py",
            self.manifest,
            self.root / "media.json",
            "--output",
            xml,
            "--titles",
            titles,
            "--width",
            320,
            "--height",
            180,
        )
        self.assertEqual(validate(xml)[0], 1)


class TimelineChecks(unittest.TestCase):
    def test_out_of_order_capture_rejected(self):
        manifest = dict(
            sections=[dict(id="s", title="Day", ids=["late", "early"])],
            assets=[
                dict(id=key, selected=True, time=date, plannedDuration=1)
                for key, date in [
                    ("late", "2026-04-03T12:00:00Z"),
                    ("early", "2026-04-02T12:00:00Z"),
                ]
            ],
        )
        with self.assertRaisesRegex(ValueError, "chronology"):
            build(manifest)


if __name__ == "__main__":
    unittest.main()
