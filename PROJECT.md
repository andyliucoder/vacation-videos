# Vacation videos

Canonical project folder: `/Users/aliu/PERSONAL/vacation-videos`.

This folder contains the current July 2024 Seattle/Vancouver/Whistler project and the reusable `vacation-video` skill. The original Codex folder is a compatibility symlink to this location, so existing chat links and the open localhost storyboard still resolve. Use this canonical directory for future commands. Keep future trips in separate subfolders once started; the current `work/` and `outputs/` belong to July 2024.

## Current work

The whole July 22–29 trip now has a chronological HTML plan: 832 inventoried assets, 252 proposed shots, 24 sections, and 17,588 frames / 586.267 seconds (9:46.3) at 30 fps. The maximum is 10 minutes. Seattle has review renders and a Resolve import package; the expanded Canadian chapters currently have a storyboard, 47 playable regular-video excerpts, and a music-only guide. Canadian Live Photo edge trims remain provisional, and final dialogue listening/mixing remains pending.

- Immich UI: `http://192.168.8.175:2283/photos`.
- Read-only inventory used authorized SSH to `192.168.8.175`, with existing SSH authentication. No API credentials were retrieved or created.
- Original files and server metadata remain unchanged.
- Local originals/previews/transcripts are under `work/`; user-facing artifacts are under `outputs/`.

## Latest revision — November 8, 2026

Preserved the browser’s removal of V049, V050 and V160. Added seven Seawall shots (20 selected, 47.6 seconds), plus nine food shots: V056, V143, V194, V206, V228, W126, W127, W369 and W370. Food, cooking, tasting and shared meals are an editorial priority. Current plan is 9:46.3, leaving 13.7 seconds below the cap. Music guide and both HTML routes were regenerated. Browser revision migration adds the requested inclusions once and keeps other saved choices.

## Accepted editorial decisions

- Chronological order across cameras. Correct the observed three-hour Eastern/Pacific display mismatch by converting stored UTC capture times to Pacific. Keep uncertainty about unverified device clocks explicit.
- Landscape 16:9, 1080p30; fit portrait images in full.
- Use Live Photo motion rather than stills where available. Remove shaky phone movements at their edges; do not loop or freeze-pad the retained central interval.
- Regular-video excerpts favor dialogue, faces, reactions, and personal interactions. Keep complete useful phrases.
- Music remains steady on Live Photos and non-dialogue video. Dip music only for useful regular-video dialogue. Live Photo source audio stays muted.
- Soundtrack: Seattle uses Keane’s “Somewhere Only We Know”; Vancouver uses Tom Petty’s “Free Fallin’” (`https://www.youtube.com/watch?v=1lWJXDG2i0A`); Sea to Sky/Whistler and the return use Lord Huron’s “Ends of the Earth” (`https://www.youtube.com/watch?v=o1XCcET_MFI`). All requested tracks were downloaded with yt-dlp and extracted as MP3. Each outgoing song fades to silence over 3 seconds; the next starts after a 0.35-second quiet gap with a 1.2-second fade-in. These handoffs occur over picture and add no runtime.
- Floating lower-right section introductions: white serif name, small date/subtitle, warm fine rule, subtle readability gradient, roughly 0.5s fade-in / 3s hold / 0.5s fade-out. Review IDs and capture-time captions are not part of the full Seattle reference.
- Combine all dawn/market/MarketFront/Post Alley/waterfront stops into one section, preserving their internal capture order.
- Family gathering title is **Dinner at Dylan's**.
- Exclude the after-dark passage and preserve the user's unchecked **S021**.
- July 29 return dinner is a separate coda after the Canadian chapters.

Optional finishing touches were suggested but have **not** been added: extra section dissolves, music-phrase-aligned recuts, sound-before-picture transitions, opening/ending picture fades, and additional selective color matching. Do not report them as implemented.

## Expanded full-trip plan

Open `outputs/vacation-storyboard.html` (also served at the original `seattle-storyboard.html` URL). Its canonical manifest is `outputs/vacation-storyboard-plan.json`; inventory and frame timeline are `outputs/vacation-full-inventory.csv` and `outputs/vacation-timeline.json`. The prior Seattle page is preserved as `outputs/seattle-storyboard-seattle-only.html`. Seattle-only JSON and Resolve exports remain unchanged and do not describe the whole-trip film.

| Musical chapter | Picture timeline | Duration |
|---|---|---|
| Seattle | 0:00.0–1:47.7 | 1:47.7 |
| Vancouver / Richmond | 1:47.7–5:19.2 | 3:31.5 |
| Sea to Sky / Whistler / return dinner | 5:19.2–9:46.3 | 4:27.0 |

All Canadian thumbnails were reviewed. Regular-video frame samples and local speech timings informed selections; transcripts are fallible. Do not describe Canadian Live Photo edges or every dialogue boundary as fully reviewed. The tidal flats are near Iona, the forest suspension bridge is Lynn Canyon, and the Whistler lake/trail names remain broad where unverified. Current music guide is music only; no dialogue dips are mixed into it. All 832 candidates are accounted for exactly once; selected capture times were checked for monotonic order. Browser filtering, excerpt playback, JavaScript syntax, media existence, source bounds, 17,588-frame timeline and 586.267-second music guide were checked.

Rebuild inputs: `work/full-trip-plan-refined.json`, `work/full-trip-music.json`, `work/full-trip-template.html`, `work/build_full_trip_page.py`. Preserve browser selections before rebuilding. New Canadian source copies, contact sheets and speech outputs live under `work/`; published images, video excerpts and songs are in `outputs/vacation-plan-media/`.

## Current Seattle edit

| Section | In the video | Duration |
|---|---|---|
| Arrival & the rooftop | 0:00.0–0:07.6 | 7.6s |
| Seattle Center | 0:07.6–0:16.5 | 8.9s |
| Pike Place Market and Waterfront | 0:16.5–1:25.8 | 69.3s |
| Dinner at Dylan's | 1:25.8–1:47.7 | 21.9s |

The main export is 3,232 frames at 30 fps: 51 shots / 107.733 seconds. The return coda is two shots / 83 frames. The storyboard has 53 selected shots including that coda. Its full source inventory contains 150 assets; 146 remain candidates after excluding four after-dark assets. Browser changes after this note may supersede these numbers: read/export current selections before rebuilding.

## Files to start with

| File or folder | Role |
|---|---|
| `outputs/seattle-storyboard.html` | Interactive visual plan and title preview |
| `outputs/seattle-storyboard-plan.json` | Canonical storyboard assets, selections, source intervals, sections |
| `outputs/seattle-full-inventory.csv` | Seattle candidates and edit metadata |
| `outputs/seattle-live-photo-trims.csv` | Reviewed Live Photo source intervals |
| `outputs/trip-inventory.csv` | Broader trip candidate inventory |
| `outputs/Seattle-Resolve/` | XML timelines, full-duration normalized media, titles, stems, source map, reference |
| `outputs/Seattle-Resolve/Seattle-reference.mp4` | Latest full Seattle reference, including location titles and music |
| `outputs/Seattle-Resolve/README.md` | Resolve import instructions and limitations |
| `outputs/Seattle-Resolve/edit-decisions.json` | Frame-based export decisions |
| `outputs/Seattle-Resolve-import.zip` | Portable editor import package |
| `outputs/title-style-samples.jpg` | Four location-title examples |
| `outputs/title-style-motion-sample.mp4` | Short motion-title sampler |
| `skills/vacation-video/` | Editable source for the reusable skill |

Resolve is not installed on this Mac. The deliverable is XML plus media, **not a native `.drp`**. XML, files, bounds, timing, alpha, audio headroom, and reference decoding were checked, but actual Resolve import is untested. Titles are alpha overlays with SVG/PNG sources rather than native Text+. Music dips are baked into a separate WAV; the original MP3 is included. Normalized media are 1080p30 SDR transcodes, not untouched full-resolution/HDR originals. S053/S071 were tone-mapped from HDR.

## Continuing and rebuilding

Run commands from this folder. Historical scripts are in `work/` and are generally Seattle-specific; inspect their inputs/output paths before using them. Avoid rerunning the entire pipeline without a reason.

- **Inventory:** `work/query.py`, `inventory.py`, `seattle_full_inventory.py`; metadata snapshots are `work/july_inventory.json`, `full-seattle.json`, and `trip.json`.
- **Latest storyboard:** `work/build_plan_v2.py`, `work/seattle-plan-template-v2.html`, `work/revised-plan-base.json`, `work/live-trims-reviewed.json`. Preserve current browser selection changes before regenerating.
- **Motion review:** `work/trim_live_motion.py`, `live_trim_sheets.py`, `render_live_previews_v2.py`, `work/live-trim-analysis.json`. The current reviewed intervals include manual adjustments, so rerunning motion analysis would overwrite those recommendations.
- **Resolve:** `work/resolve_fetch.py`, `resolve_prepare_media.py`, `resolve_audio_layout.py`, `resolve_titles.py`, `resolve_xml.py`, `resolve_reference.py`, `resolve_verify.py`, and `resolve_finish.py`.
- **Important retry caveats:** `resolve_finish.py` attenuates existing WAVs in place; do not rerun it repeatedly on finished stems. Regenerate fresh audio first or refactor it to deterministic outputs. Media preparation caches by filename; changed grading/encoding settings require explicit regeneration of affected files. The checked reference and current package already exist.
- **Local preview:** the existing server uses port 8765 and `outputs/`; after it stops, start `python3 -m http.server 8765 --bind 127.0.0.1 --directory outputs`. The page is `http://127.0.0.1:8765/seattle-storyboard.html`. Bind to localhost, not the LAN, unless explicitly requested.

Useful read-only checks:

```bash
python3 skills/vacation-video/scripts/build_timeline.py outputs/seattle-storyboard-plan.json --output work/timeline-check.json
python3 skills/vacation-video/scripts/validate_resolve_xml.py outputs/Seattle-Resolve/Seattle.xml outputs/Seattle-Resolve/Return-dinner.xml
```

The reusable skill records the general workflow and known tradeoffs. Its references separate personal setup, media/storyboard editing, and Resolve export mechanics.

## Separate trip — SoCal, spring 2026

The new SoCal project is isolated in `outputs/socal-2026-04/` and `work/socal-2026-04/`. Read `outputs/socal-2026-04/PROJECT.md` before resuming. Its current deliverables are a 450-candidate visual inventory, a video-focused 115-shot provisional storyboard (7:15.2; 46 regular videos), 40 playable scenic/activity video excerpts, and the original silent 19.6-second Live Photo framing sample. The user prefers regular videos, especially hikes and scenic places. Trip scope is March 30–April 6, 2026, pending boundary confirmation. No runtime cap is assumed. The user-selected songs are Walking on Sunshine followed by Sparks; the storyboard includes a music-only guide and section-aligned handoff preview. The saved music guide begins Sparks at 3:47.3, after six scenic excerpts were shortened by two seconds each with user approval. The user later removed the evening-in shots and C240; current section/timeline decisions are synchronized, while audio previews remain the labeled prior 119-shot snapshot. A table of contents with live section times is available at the top. Dialogue mixing remains pending. July 2024 artifacts are unchanged. The local storyboard route is `http://127.0.0.1:8765/socal-2026-04/storyboard.html`.

SoCal plan approved on November 9, 2026. The frozen baseline is `outputs/socal-2026-04/approved-plan-2026-11-09.json` (115 shots, 7:15.2). See the trip notes for remaining finishing work.

SoCal native Resolve export is now in `outputs/socal-2026-04/SoCal-Resolve/`. See its README and trip notes. Corrected HDR-to-SDR tone mapping after the user flagged oversaturation; no full movie render.

**Current SoCal export:** `outputs/socal-2026-04/SoCal-Resolve-SDR/SoCal-April-2026-SDR.drp` (plus `SoCal-Resolve-SDR.zip`). User explicitly selected the SoCal storyboard's Hable SDR conversion after comparison; all 115 full-length editing copies are Rec.709, imported into a neutral Resolve project with no compensating grades. Supersedes the original-HDR export in `SoCal-Resolve/`. Exact approved timeline and song boundary verified. See trip notes and export README.

SoCal headings were subsequently renamed as supplied by the user, with Balboa Park merged into Breakfast and Balboa Park, and On to Los Angeles merged into Annie's Canyon. Current SDR export has14 location titles and upright clockwise-rotated C424; all115 shot cuts, runtime and music timing are unchanged. See trip notes and `headings-revision-2026-11-09.json`.


## Delivery preference — November 10, 2026

User now prefers scripted direct video rendering over Resolve export: produce a short representative excerpt first, then render the full film after excerpt approval. This supersedes the earlier editor-export default. The skill documents a shared manifest-driven FFmpeg pipeline, accepted preview color, deterministic caching, compact verification and optional Resolve delivery. Plan approval alone does not count as approval of the rendered excerpt. This was a skill-only update: no new excerpt/full movie was rendered and no reusable renderer was implemented in this turn. Existing SoCal deliverables remain current.

## Reusable tools — November 11, 2026

Seven configurable helpers have been extracted into `skills/vacation-video/scripts/` for motion suggestions, transcription, SDR media preparation, titles, storyboard generation, music assembly and FCP7 XML. Their shared schemas and usage are in `skills/vacation-video/references/script-tools.md`. They use explicit local paths and do not depend on historical `work/` scripts. Synthetic integration checks live in the skill's `tests/` directory. Historical scripts and existing trip artifacts remain unchanged. No trip storyboard, media or export was regenerated. The shared excerpt/full-film renderer is described in the following update.

## Generic MP4 renderer — November 11, 2026

`skills/vacation-video/scripts/render_film.py` now supports both short excerpts and full selected sequences using the shared manifest, approved SDR media map, optional alpha titles, and explicit dialogue/music configuration. See `skills/vacation-video/references/rendering.md`. Excerpts retain the full-film positions of music, titles and optional picture-boundary fades. Lossless picture and float-audio caches support deterministic retries; reports record manifest/input versions and decoded frame/audio checks. Synthetic tests cover alignment, sound policy and cache invalidation. No existing trip media, storyboard or deliverable was rendered or changed. Full-trip rendering still requires the established approval of a representative rendered excerpt.

## Separate trip — Rosemary Beach, 2023

Local review work is isolated in `outputs/rosemary-beach-2023/` and `work/rosemary-beach-2023/`. Read the trip’s `outputs/rosemary-beach-2023/PROJECT.md` before resuming. Initial visual plan: 438 buffered candidates, 152 proposed shots, 47 playable regular-video excerpts and a 6:33 provisional timeline. User supplied Dreams by The Cranberries, then Better Together by Jack Johnson. Travel boundaries and conflicting late GoPro dates remain unresolved. The initial 50.233-second prefix framing/music test used the new renderer; dialogue mixing and most Live Photo edge review were pending at that stage. The approved full-film delivery below supersedes that initial status. All trip files remain local.

Framing preference, November 12, 2026: fill landscape shots with a reviewed fixed crop when people/details remain intact; otherwise preserve the complete foreground over a synchronized enlarged, blurred, darker/desaturated copy. Portraits use the latter by default. The reusable media preparation helper now supports `framing`, `crop_x` and `crop_y`. Rosemary Beach’s revised prefix preview is `outputs/rosemary-beach-2023/preview-framing-v2.mp4`; the initial preview is retained.

Rosemary Beach full film delivered, November 12, 2026: `outputs/rosemary-beach-2023/Rosemary-Beach-2023.mp4` (151 shots, R009 removed, 6:31.5, 1080p30 SDR), with approved crop/blur framing, music-only audio and a gentle closing picture fade. Read the trip’s project notes for verification and source snapshots.
