"""Frame/audio integration checks for full-film and excerpt equivalence."""

import array
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from video_common import read, write


@unittest.skipUnless(
    shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires FFmpeg"
)
class RendererIntegration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="film-render-test-")
        self.root = Path(self.tmp.name)
        self.source = self.root / "original.mp4"
        self.ffmpeg(
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=160x90:rate=30:duration=3",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=900:sample_rate=48000:duration=3",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-ac",
            "2",
            "-shortest",
            self.source,
        )
        self.plan = self.root / "plan.json"
        assets = [
            dict(
                id=key,
                time=f"2026-04-02T{9 + i:02}:00:00Z",
                kind=kind,
                selected=True,
                trim=[start / 30, length / 30],
                plannedDuration=length / 30,
                sourceDuration=3,
            )
            for i, (key, kind, start, length) in enumerate(
                [
                    ("A", "Video", 3, 17),
                    ("B", "Live Photo", 9, 29),
                    ("C", "Video", 30, 23),
                ]
            )
        ]
        write(
            self.plan,
            dict(
                sections=[
                    dict(id="coast", title="The coast", ids=["A", "B"]),
                    dict(id="hill", title="The hill", ids=["C"]),
                ],
                assets=assets,
            ),
        )
        source_map = self.root / "sources.json"
        write(
            source_map,
            {a["id"]: dict(path=self.source.name, kind=a["kind"]) for a in assets},
        )
        self.media = self.root / "media.json"
        self.cli(
            "prepare_media.py",
            source_map,
            "--output-dir",
            self.root / "normalized",
            "--output",
            self.media,
            "--width",
            160,
            "--height",
            90,
        )
        self.music = self.root / "music.wav"
        self.ffmpeg(
            "-f",
            "lavfi",
            "-i",
            "aevalsrc=0.12*sin(2*PI*(220*t+50*t*t)):s=48000:d=2.3",
            "-ac",
            "2",
            "-c:a",
            "pcm_f32le",
            self.music,
        )
        self.audio = self.root / "audio.json"
        write(
            self.audio,
            dict(
                music=dict(path="music.wav", gain=1),
                dialogue=[dict(shot="C", start=0.1, end=0.5, gain=0.4)],
                duck_gain=0.2,
                duck_fade=0.1,
            ),
        )
        png = self.root / "overlay.png"
        self.ffmpeg(
            "-f",
            "lavfi",
            "-i",
            "color=c=black@0:s=160x90:r=30,format=rgba",
            "-vf",
            "drawbox=x=100:y=60:w=45:h=20:color=white@0.7:t=fill:replace=1",
            "-frames:v",
            1,
            png,
        )
        mov = self.root / "overlay.mov"
        self.ffmpeg(
            "-loop",
            1,
            "-framerate",
            30,
            "-i",
            png,
            "-vf",
            "format=rgba,fade=t=in:d=0.3:alpha=1,fade=t=out:st=1.2:d=0.3:alpha=1",
            "-frames:v",
            45,
            "-c:v",
            "prores_ks",
            "-threads",
            2,
            "-profile:v",
            4,
            "-pix_fmt",
            "yuva444p10le",
            mov,
        )
        self.titles = self.root / "titles.json"
        write(
            self.titles,
            dict(coast=dict(path="overlay.mov", frames=45, alpha=True, still=False)),
        )

    def tearDown(self):
        self.tmp.cleanup()

    def ffmpeg(self, *args):
        subprocess.run(
            ["ffmpeg", "-v", "error", "-nostdin", "-y", *map(str, args)],
            check=True,
            capture_output=True,
        )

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

    def render(self, name, *mode, extra=(), success=True):
        output = self.root / (name + ".mp4")
        result = self.cli(
            "render_film.py",
            self.plan,
            self.media,
            *mode,
            "--output",
            output,
            "--cache-dir",
            self.root / "cache",
            "--width",
            160,
            "--height",
            90,
            "--crf",
            0,
            *extra,
            success=success,
        )
        return output, read(output.with_suffix(".render.json")) if success else result

    def video(self, path):
        return subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(path),
                "-map",
                "0:v",
                "-pix_fmt",
                "yuv420p",
                "-f",
                "rawvideo",
                "-",
            ]
        )

    def pcm(self, path):
        values = array.array("f")
        values.frombytes(
            subprocess.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-i",
                    str(path),
                    "-map",
                    "0:a",
                    "-ac",
                    "1",
                    "-ar",
                    "48000",
                    "-f",
                    "f32le",
                    "-",
                ]
            )
        )
        return values

    def test_excerpt_is_full_film_slice_with_titles_fades_and_audio(self):
        extras = [
            "--audio",
            self.audio,
            "--titles",
            self.titles,
            "--fade-in",
            0.3,
            "--fade-out",
            0.4,
        ]
        full, report = self.render("full", "--full", extra=extras)
        self.assertEqual(report["verification"]["frames"], 69)
        self.assertEqual(report["cache"]["picture_misses"], 3)
        preview, excerpt = self.render(
            "excerpt", "--start-frame", 4, "--frames", 61, extra=extras
        )
        size = 160 * 90 * 3 // 2
        self.assertEqual(self.video(preview), self.video(full)[4 * size : 65 * size])
        self.assertEqual(excerpt["cache"]["picture_hits"], 3)
        self.assertTrue(excerpt["cache"]["audio_hit"])
        whole = self.pcm(full)
        part = self.pcm(preview)
        wanted = whole[4 * 1600 : 65 * 1600]
        # AAC is encoded independently, so compare its decoded signal rather than compressed bytes.
        error = sum((x - y) ** 2 for x, y in zip(part, wanted)) / len(wanted)
        self.assertLess(error, 0.00005)
        self.assertEqual(excerpt["manifest_sha256"], report["manifest_sha256"])
        self.assertEqual(excerpt["start_frame"], 4)
        self.assertEqual(excerpt["end_frame"], 65)
        short, short_report = self.render(
            "seconds", "--start", 0.6, "--duration", 0.2, extra=extras
        )
        self.assertEqual(self.video(short), self.video(full)[18 * size : 24 * size])
        self.assertEqual(short_report["cache"]["picture_hits"], 1)

    def test_silence_immutability_and_invalid_intervals(self):
        before = {p: p.read_bytes() for p in [self.plan, self.media, self.source]}
        movie, report = self.render(
            "silent", "--full", extra=["--review-dir", self.root / "review"]
        )
        self.assertEqual(report["verification"]["audio_sample_peak"], 0)
        self.assertEqual(len(report["review_frames"]), 3)
        self.assertTrue(all(Path(p).is_file() for p in report["review_frames"]))
        self.assertEqual(report["verification"]["frames"], 69)
        for path, data in before.items():
            self.assertEqual(path.read_bytes(), data)
        self.render("outside", "--start-frame", 68, "--frames", 2, success=False)
        self.render("negative", "--start-frame", -1, "--frames", 2, success=False)
        self.assertFalse((self.root / "outside.mp4").exists())
        editing_copy = Path(read(self.media)["A"]["path"])
        copy_before = editing_copy.read_bytes()
        self.cli(
            "render_film.py",
            self.plan,
            self.media,
            "--full",
            "--output",
            editing_copy,
            "--cache-dir",
            self.root / "cache",
            "--width",
            160,
            "--height",
            90,
            success=False,
        )
        self.assertEqual(editing_copy.read_bytes(), copy_before)
        self.assertEqual(self.source.read_bytes(), before[self.source])

    def test_dialogue_only_and_music_ducking(self):
        # A silent video source makes the music envelope observable without voice contamination.
        audio = read(self.audio)
        audio["dialogue"][0]["gain"] = 0
        write(self.audio, audio)
        output, report = self.render("ducked", "--full", extra=["--audio", self.audio])
        full = self.pcm(output)
        source = self.pcm(self.music)

        def rms(items):
            return (sum(v * v for v in items) / len(items)) ** 0.5

        before = rms(full[48000:57600]) / rms(source[48000:57600])
        during = rms(full[81600:91200]) / rms(source[81600:91200])
        self.assertAlmostEqual(before, 1, delta=0.05)
        self.assertAlmostEqual(during, 0.2, delta=0.03)
        audio.pop("music")
        audio["dialogue"][0]["gain"] = 1
        write(self.audio, audio)
        voice, report = self.render("voice", "--full", extra=["--audio", self.audio])
        values = self.pcm(voice)
        self.assertLess(max(abs(v) for v in values[:48000]), 0.0001)
        self.assertGreater(max(abs(v) for v in values[82000:90000]), 0.01)
        audio["dialogue"][0]["shot"] = "B"
        write(self.audio, audio)
        _, result = self.render(
            "live-sound", "--full", extra=["--audio", self.audio], success=False
        )
        self.assertIn("regular Video", result.stderr)

    def test_invalid_media_and_sound_are_rejected_before_output(self):
        source_map = read(self.media)
        source_map["A"]["path"] = str(self.source)
        raw_map = self.root / "raw-map.json"
        write(raw_map, source_map)
        result = self.cli(
            "render_film.py",
            self.plan,
            raw_map,
            "--full",
            "--output",
            self.root / "raw.mp4",
            "--cache-dir",
            self.root / "cache",
            "--width",
            160,
            "--height",
            90,
            success=False,
        )
        self.assertIn("Rec.709", result.stderr)
        audio = read(self.audio)
        audio["dialogue"][0]["end"] = 2
        write(self.audio, audio)
        _, result = self.render(
            "bad-dialogue", "--full", extra=["--audio", self.audio], success=False
        )
        self.assertIn("exceeds retained shot", result.stderr)
        audio["dialogue"][0]["end"] = 0.5
        audio["dialogue"].append(dict(audio["dialogue"][0]))
        write(self.audio, audio)
        _, result = self.render(
            "overlap", "--full", extra=["--audio", self.audio], success=False
        )
        self.assertIn("overlap", result.stderr)
        plan = read(self.plan)
        plan["assets"][0]["trim"] = [2.8, 1]
        write(self.plan, plan)
        _, result = self.render("bad-source", "--full", success=False)
        self.assertIn("exceeds source", result.stderr)
        self.assertFalse((self.root / "raw.mp4").exists())
        self.assertFalse((self.root / "cache").exists())

    def test_clipping_rejected_without_replacing_previous_movie(self):
        audio = read(self.audio)
        audio["master_gain"] = 50
        write(self.audio, audio)
        prior = self.root / "loud.mp4"
        prior.write_bytes(b"previous deliverable")
        _, result = self.render(
            "loud", "--full", extra=["--audio", self.audio], success=False
        )
        self.assertIn("audio peak", result.stderr)
        self.assertEqual(prior.read_bytes(), b"previous deliverable")
        self.assertFalse(prior.with_suffix(".render.json").exists())

    def test_changed_title_invalidates_only_affected_shots(self):
        _, first = self.render(
            "original-title", "--full", extra=["--titles", self.titles]
        )
        png = self.root / "other-overlay.png"
        self.ffmpeg(
            "-f",
            "lavfi",
            "-i",
            "color=c=red@0.5:s=160x90,format=rgba",
            "-frames:v",
            1,
            png,
        )
        write(
            self.titles,
            dict(coast=dict(path=png.name, frames=45, alpha=True, still=True)),
        )
        _, second = self.render(
            "changed-title", "--full", extra=["--titles", self.titles]
        )
        self.assertEqual(second["cache"]["picture_hits"], 1)
        self.assertEqual(second["cache"]["picture_misses"], 2)
        self.assertTrue(second["cache"]["audio_hit"])
        original = self.video(self.root / "original-title.mp4")
        changed = self.video(self.root / "changed-title.mp4")
        size = 160 * 90 * 3 // 2
        self.assertNotEqual(
            original[20 * size : 21 * size], changed[20 * size : 21 * size]
        )
        self.assertEqual(
            original[50 * size : 51 * size], changed[50 * size : 51 * size]
        )


if __name__ == "__main__":
    unittest.main()
