# Reusable local script tools

These are extracted replacements for the historical trip scripts, not wrappers around `work/`. They take explicit paths and have no Immich connection, dates, songs, shot IDs or local project folders built in. Run from any working directory; keep generated artifacts outside the skill. CLI paths resolve from the current directory. File paths inside JSON resolve relative to that JSON file; generated maps use absolute paths, while storyboard media links are relative to its output directory.

## Dependencies

Use Python 3.10+ and FFmpeg/ffprobe on PATH. Timeline, storyboard and XML validation use the Python standard library. Motion analysis additionally needs `opencv-python-headless` and `numpy`; titles need `Pillow`; transcription needs `faster-whisper`. Install only the dependencies needed, in a virtual environment. HDR conversion with Hable/Mobius requires FFmpeg's `zscale` and `tonemap` filters; missing filters cause a failure, never a silent fallback. HEIC stills need a decoder supported by the local FFmpeg build; otherwise prepare a local PNG copy first.

Transcription runs locally. A model name may cause faster-whisper to download model weights; pass an existing model directory to work offline. No helper downloads songs, uploads media, accesses Immich, or edits source assets. Media normalization, titles and music write derived files at the specified destinations. Use separate output folders for different trips/revisions. Do not run competing jobs against the same destinations.

## Shared edit manifest

The existing `build_timeline.py` shape is shared by storyboard, titles, music and XML:

```json
{
  "sections": [
    {"id": "coast", "title": "Along the coast", "subtitle": "APRIL 2", "ids": ["A001"]}
  ],
  "assets": [
    {
      "id": "A001", "assetId": "optional-original-id", "time": "2026-04-02T09:00:00-07:00",
      "kind": "Video", "selected": true, "excluded": false,
      "trim": [1.2, 3.0], "plannedDuration": 3.0, "sourceDuration": 12.5,
      "image": "media/A001.jpg", "proxy": "media/A001-excerpt.mp4", "reason": "Shared reaction"
    }
  ]
}
```

`trim` means **source start, retained duration**, in seconds; its second value is not an out point. Frame intervals use the existing half-up quantization. Capture times need explicit timezone offsets. Section and asset IDs must be unique; assign every asset exactly once, including unselected alternatives. IDs used for filenames contain only letters, digits, underscores and hyphens. Supported kind labels are `Video`, `Live Photo`, and `Still photo`.

Optional sections with selected shots must be assigned before export. A section with `coda: true` creates a separate `return-coda` sequence; leave it false/absent to place that section chronologically in the main film. No runtime cap or trip-specific asset count is assumed.

An input source map uses the same stable IDs:

```json
{
  "A001": {"path": "originals/clip.mov", "kind": "Video", "framing": "fill", "crop_y": 0.7},
  "A002": {"path": "originals/live-photo.mov", "kind": "Live Photo"}
}
```

Use original/full-length media here. A storyboard proxy is already an excerpt and must not be mistaken for a full-length export source.

## Commands

Below, `SCRIPTS` denotes the skill's absolute `scripts/` directory; replace the example input/output paths for the current project.

| Helper | Example arguments | Result |
|---|---|---|
| `trim_live_motion.py` | `sources.json --output trim-suggestions.json` | Draft trim map, including motion scores; does not update a plan |
| `transcribe.py` | `sources.json --output transcripts.json --model small --model-cache model-cache` | Word-timed machine transcripts; verify by listening |
| `prepare_media.py` | `sources.json --output-dir media-sdr --output media.json --tonemap hable` | Full-length 1080p30 SDR copies and frame-count media map |
| `build_titles.py` | `plan.json --output-dir titles --output titles.json --font /path/to/serif.ttf --small-font /path/to/sans.ttf --video` | Transparent PNGs and animated ProRes alpha MOVs, keyed by section |
| `build_storyboard.py` | `plan.json --output-dir review --title "Trip review"` | Local HTML, derived manifest, inventory CSV and frame timeline |
| `build_music.py` | `plan.json music.json --output music-guide.wav --report music-report.json` | Full-sequence music-only WAV, with intentional silence between chapters |
| `render_film.py` | `plan.json media.json --start 60 --duration 40 --cache-dir cache --output preview.mp4` | Excerpt or `--full` MP4 using the same timeline; see [rendering](rendering.md) |
| `export_xml.py` | `plan.json media.json --titles titles.json --music music-guide.wav --output film.xml` | FCP7 XML with picture, titles, markers and optional music |

Invoke each as `python3 "$SCRIPTS/helper.py" ...`; use `--help` for settings. Width, height and integer FPS are configurable for preparation, titles and XML; use the same values throughout. Defaults are 1920×1080 at 30 fps. Fractional rates are not supported. `build_titles.py` uses each section's subtitle, falling back to its date verbatim; supply the desired wording rather than assuming a month or region.

`prepare_media.py` rejects HDR unless `--tonemap hable` or `--tonemap mobius` is explicitly selected. Preserve the trip's accepted conversion. It uses FFmpeg’s automatic display rotation, mutes Live Photo sound and retains regular-video sound in stereo. Default `framing: "blur"` preserves the complete sharp foreground over a synchronized enlarged/blurred, darker, less saturated copy; matching-aspect sources simply fill the frame. Use `framing: "fill"` for a landscape crop only after reviewing the retained interval for people/details near its boundaries. Optional `crop_x`/`crop_y` in [0,1] position that fixed crop (0 = left/top, 0.5 = center, 1 = right/bottom). Use `framing: "fit"` explicitly for the historical flat matte. Portraits default to full-image blur treatment. Framing and crop anchors are part of the cache recipe; change them to regenerate affected copies. Keep a per-shot review record rather than claiming automatic face/body protection. Untagged SDR is assumed Rec.709 and labeled as such in the report; inspect it. Stills become finite clips (`--still-seconds`, default 120); source bounds are checked again at XML export. Cache keys include source path/size/mtime, encoding settings and recipe version; output size/mtime is also checked. If source content changes without size/mtime changes, delete the derived copy/sidecar to force regeneration. Derived title/music outputs regenerate from inputs, never repeatedly attenuate finished stems.

XML source audio is opt-in with `--source-audio`; it adds unprocessed sound for assets whose kind is `Video`. This is not a dialogue selection or mix. A music guide is not ducked. For final finishing, use reviewed speech intervals and verify combined audio headroom. XML structure, local file paths, media fps/frame counts and bounds are checked; actual Resolve import is not established. This helper creates XML, not a native `.drp`.

## Music configuration

```json
{
  "sequence": "main",
  "tracks": [
    {"path": "songs/first.mp3", "first_section": "coast", "last_section": "coast",
     "source_in": 0, "gain": 0.45, "fade_in": 2, "fade_out": 7, "quiet_gap": 0},
    {"path": "songs/second.mp3", "first_section": "mountains", "last_section": "dinner",
     "source_in": 0, "gain": 0.45, "fade_in": 3, "fade_out": 7, "quiet_gap": 1}
  ]
}
```

`quiet_gap` is silence at the beginning of that chapter; it uses picture time and adds no runtime. Chapters cannot overlap. Any uncovered picture interval is silent. Tracks are trimmed from `source_in`; too-short sources or fades that do not fit cause an error. Specify fades deliberately and listen to handoffs and the ending. Omitted fades use 2.5s in / 7s out as an audition starting point, not an approved finishing preset; short chapters need explicit shorter fades. Gains above unity are allowed, so check headroom before treating this guide as finished audio.

## Browser selections and regeneration

The generic page has playable existing proxies, source trims, section navigation, live section/runtime calculations, selected-only filtering, browser persistence, and selection JSON import/export. The storage key is stable for the canonical input path, or can be set with `--storage-key`. IDs already stored in the browser retain their choices; new IDs inherit the manifest defaults. Optional sections and separate codas remain identified. Preview clips must already depict the indicated source interval; the page does not render or trim them. The page is a review tool, not a title-motion preview or final film renderer.

Before replacing an older trip's page, export its current browser selections. Existing historical pages have different schemas and storage keys: adapt their saved choices into the canonical manifest first; do not assume automatic migration.

1. Export the current page's selections to JSON. The generic snapshot includes `asset_ids` and `selected` arrays.
2. Rebuild with `build_storyboard.py plan.json --selections selections.json --output-dir review`.
3. Inspect `review/storyboard-plan.json`, then use that derived manifest for downstream tools or deliberately promote it to the canonical plan. The input plan remains unchanged. Paths in the derived manifest are rebased to its own location.
4. Retain the same storage key on rebuilds. Reconcile any intended default changes explicitly with saved choices.

Browser storage cannot silently rewrite a local JSON file. The CSV and frame timeline reflect the last rebuild, not unsaved browser changes. Selection snapshots from another inventory are rejected. All storyboard images/videos are local relative links; serve a directory that contains both the page and referenced media, bound to localhost. No assets are copied or published. The page uses text nodes for captions and embeds JSON safely.

## Verification and limits

Run `python3 -m unittest discover -s "$SCRIPTS/../tests" -v` for synthetic FFmpeg integration checks. Optional Pillow/OpenCV cases skip when dependencies are absent. Checks cover cache invalidation, immutable inputs, source bounds, selection synchronization, exact music length/silence, alpha titles and XML structure. For an optional transcription smoke test on macOS, set `VACATION_TEST_MODEL` to an existing local faster-whisper model directory; it uses a synthetic spoken fixture generated by `say`. Recognition accuracy on trip audio still needs a listening check.

The shared excerpt/full-film MP4 renderer is now bundled as `render_film.py`; read [rendering](rendering.md) before using it. These tools do not pick good shots, approve color, verify dialogue or prove that music feels natural. Keep accepted trip selections and media separate from this skill.
