---
name: vacation-video
description: Inventory vacation photos and videos from Immich or local files, plan a chronological film by location, create HTML storyboards and short approval excerpts, render finished films with scripts, and optionally prepare editable video-editor exports. Use for trip films and revisions to their shot selections, Live Photo trims, music, or section titles.
---

# Vacation video

Turn a trip's available media into a reviewable film through a small test, a visual plan, and successive edits. Preserve the user's current selections and decisions across revisions. Inventorying or proposing a plan does not require rendering the whole film.

## Establish the project

Use the user's chosen folder. This user's project home is `/Users/aliu/PERSONAL/vacation-videos`; read its `PROJECT.md` before continuing an existing trip. Keep intermediate media/scripts in `work/`, reviewable deliverables in `outputs/`, and maintain a machine-readable edit manifest. Future trips can use their own subfolder under this home; do not mix assets or decisions across trips.

Read [personal setup](references/personal-setup.md) only for this user's existing Immich connection or Seattle project. It records local context, not credentials or standing permission for server changes.

## Editing preferences established by the user

Use these as defaults for this user; explicit instructions for a new film override them.

- Keep the film chronological across cameras, using verified capture times normalized to the trip's local timezone.
- Organize sections by visited places. Nearby places can share a section, with capture order preserved inside it.
- Prefer Live Photo companion videos over still images. Trim phone movement from the beginning/end; retain the natural-speed central moment. Do not loop or freeze-pad short clips merely to hit a target length.
- Prefer regular videos for hikes and scenic places, then Live Photo motion over stills where regular video is unavailable. Favor excerpts with useful dialogue, people's faces, shared reactions, and personal interactions. Preserve complete phrases.
- Give food a meaningful part in the story: dishes, preparation, tasting, desserts and shared meals. Include the food itself as well as the people eating it.
- Keep music steady through Live Photos and non-dialogue video. Lower music only for useful dialogue in regular videos, not incidental crowd noise or footsteps. Live Photo source sound is muted by default.
- Default to landscape 16:9, 1080p30. For landscape media, crop to fill only after checking the retained interval for heads, feet, people at the edges and important details; adjust a fixed crop position when helpful. Otherwise preserve the full image over a blurred, enlarged, slightly darker and less saturated copy of the same footage. Use this blurred-background treatment for portraits by default, preserving the complete foreground image. Keep background motion synchronized; do not add artificial zooming or panning.
- Preserve the accepted trip preview color when rendering or exporting. Reuse approved SDR Rec.709 media and the trip’s HDR conversion rather than switching color pipelines or adding broad compensating grades. When Resolve is requested, use full-length SDR editing copies and a neutral project.
- Prefer a scripted MP4 render over a Resolve export. First provide a short representative excerpt for approval; render the full film after that approval. Resolve projects are an optional deliverable when explicitly requested.
- Introduce each section with a restrained floating lower-right location/date title. It appears automatically in the video; “hover text” does not imply mouse interaction.
- Use stable shot IDs in review artifacts. The finished film has location introductions rather than capture-time captions and review IDs.
- Align song changes with a section/location break. If the supplied tracks do not fit, propose small picture-trim adjustments or another clear tradeoff rather than silently looping or stretching songs.
- With different songs for different destinations, fade the outgoing song fully to silence before starting the next. Favor gentle, unhurried handoffs; the earlier 3-second fade-out / 0.35-second gap / 1.2-second fade-in felt abrupt to this user.
- Give the ending breathing room and a gentle picture/music resolution. Do not cut off the last moment or sentence. Account for any closing fade or black tail inside the user’s runtime limit.
- Respect the current film’s explicit time budget. July 2024 is capped at 10 minutes; that number is a project constraint, not an automatic limit for every future trip.

## Workflow

1. **Inventory first.** Bound the dates and geography, distinguish Live Photo companions from standalone videos, normalize times, and account for missing GPS and repeated shots. Make a daily/location summary and a CSV with links back to the source. See [workflow](references/workflow.md#inventory-and-chronology).
2. **Review visually.** Make contact sheets with stable IDs. Check candidate videos across their duration, not only their initial thumbnail. Use local speech transcription to locate dialogue when helpful; it is fallible and does not by itself establish what was said.
3. **Start small.** Select one coherent location/day and make a short test. Carry the accepted framing, audio policy, and title style forward. Do not reset accepted choices when broadening the scope.
4. **Make an HTML storyboard.** Group by place, show actual candidate thumbnails, proposed excerpts, source trims, section/shot positions in the edited video, and optional alternatives. Preserve browser selections before rebuilding. Calculate runtime from selected source intervals; overlay titles add no duration. See [workflow](references/workflow.md#html-storyboard-and-edit-manifest).
5. **Refine motion and sound.** Review the selected Live Photo edges and update both the manifest and the playable previews. Choose dialogue/face moments in regular videos. Add the user's selected music and deliberate dialogue-only dips. Review each song handoff and the ending as short audiovisual excerpts; numerical fades alone do not establish that they feel natural. See [workflow](references/workflow.md#motion-audio-and-finishing).
6. **Render a short approval excerpt.** Use the bundled `scripts/render_film.py` (see [rendering](references/rendering.md)). Preserve a dated plan snapshot, then use the current manifest to render roughly 30–60 seconds at the intended final color, framing, title and audio settings. Choose a representative continuous interval; add a short handoff or ending check only when needed. Use the same scripted pipeline as the full film. Clearly state any unreviewed dialogue or muted camera sound. Present the excerpt and wait for approval before rendering the full film, unless the user explicitly authorizes skipping that checkpoint. Plan approval alone is not excerpt approval.
7. **Render the full film after excerpt approval.** Run the same script and approved settings over the complete timeline, without another redundant confirmation. Prefer FFmpeg and existing approved media over video-editor UI automation. Cache derived media, make retries deterministic, and return a compact verification summary. Check source bounds, exact cuts/runtime, rotation, HDR/SDR consistency, title readability and audio headroom; decode the result and inspect representative frames and the ending. Deliver the MP4 and record its manifest/version and verification limits. See [scripted rendering](references/workflow.md#scripted-rendering-and-excerpt-approval).
8. **Export for editing only when requested.** Create the requested Resolve/interchange package with separate clips, titles, source sound and music. A project-only request does not require a full movie render. See [Resolve export](references/resolve-export.md).

## Useful helpers

The timeline and XML validator use Python 3’s standard library and operate locally:

- `scripts/build_timeline.py MANIFEST --output TIMELINE.json`: quantize selected trims to frames, calculate section/shot positions, and keep return-day codas separate. Accepts the project's `sections` / `assets` manifest shape. Read its `--help` for the fields. Preserve IDs and selection flags when adapting another schema.
- `scripts/validate_resolve_xml.py Seattle.xml Return-dinner.xml`: check media references, source bounds, contiguous picture edits, link targets, and sequence duration. It does not launch Resolve or prove importer compatibility.

Seven configurable helpers are also bundled: `trim_live_motion.py`, `transcribe.py`, `prepare_media.py`, `build_titles.py`, `build_storyboard.py`, `build_music.py`, and `export_xml.py`. Read [script tools](references/script-tools.md) for shared JSON schemas, dependencies, command examples, browser-selection synchronization, caching and verification limits before using them. They take explicit local paths; no trip-specific data or connection is built in. Keep generated files outside the skill. The storyboard builder preserves browser choices through export/import; synchronize that snapshot before downstream exports.

Use `render_film.py` for both excerpt and full-film MP4 rendering from the shared manifest and approved SDR media map; read [rendering](references/rendering.md) for commands, dialogue/music configuration, title timing, cache behavior and verification. Preview approval remains a workflow checkpoint; adding or testing this helper does not authorize a trip’s full render.

For DaVinci Resolve delivery, read [Resolve export](references/resolve-export.md). Native `.drp` creation requires Resolve; do not rename XML to `.drp` or claim an import was tested without opening it in Resolve.

## Boundaries and continuity

Use the media server read-only for this workflow. Do not alter original assets, timestamps, albums, database contents, or access settings unless the current task calls for it. Never write credentials into skills or exported manifests. Download a specific soundtrack when requested, using the user's source and tool preference.

When the user requests a skill-only update or says not to rebuild, stop render/export work and save the guidance without applying it to existing media. Distinguish a saved preference from an implemented revision.

Record accepted choices, unresolved venue names, manifest/version locations, and verification limits in the trip's project notes. Separate implemented changes from optional ideas. For example, music-aligned cuts and dissolves suggested in chat are not part of the film until actually implemented and reviewed.
