# Inventory, visual review, and iterative editing

## Inventory and chronology

Collect enough metadata to connect every edit decision back to its original: asset ID, filename, type, capture UTC, source-local timestamp/timezone, GPS/city, dimensions, orientation, duration, Live Photo companion ID, favorite status, and thumbnail/preview/original locations. Store private paths locally, not in externally shared pages.

Search a buffered date window, then apply the intended trip-local bounds after timestamp conversion. A phone left in a home timezone can cross a displayed calendar boundary. Include potentially relevant media without GPS, inspect departure/return days, and distinguish candidate scope from confirmed trip inclusion.

Count each Live Photo as one photo with motion available. Exclude its explicitly linked companion from standalone-video totals. Fetch companion metadata by ID even when its timestamps fall outside the initial date window. Hidden visibility alone does not prove a clip is a Live Photo companion. Do not call repeated shots or copies unique moments unless deduplication was actually performed.

Validate chronology across cameras using shared events and light/location cues. Converting a valid stored UTC timestamp to the trip's timezone can fix inconsistent displayed local times, but cannot repair a genuinely wrong device clock. Record uncertain offsets; do not silently “correct” originals. Keep capture UTC and the chosen display timezone in the manifest.

Group by visited places without shuffling time. Nearby places can form a combined section. If a place is revisited later, either keep separate visits or keep the internal sequence in one broad section. A return to Seattle after Canada must not be placed before the Canadian trip just to collect all Seattle material.

Make a concise counts table by local day/place. Clearly label missing GPS, approximate locations, repeated images, and Live Photo companions. Do not infer a ride or attraction visit merely because its exterior appears in the background.

## Visual review and selection

Assign stable short IDs once. Their numbers need not increase on a page after timezone normalization or regrouping. Preserve asset IDs underneath. Contact sheets should show shot ID, corrected local capture time, type, and video duration.

Food is an established editorial priority for this user. Review meal, market, bakery, dessert and cooking media deliberately. A table portrait alone does not substitute for showing the dishes or preparation. Preserve food stops in capture order rather than collecting them into an out-of-order montage.

Look at all in-scope thumbnails before proposing the route. Review candidate videos at several points across the full clip. Initial thumbnails often miss the best face, dialogue, or reaction later in the footage. Choose a representative view, a few personal moments, and useful detail; avoid long runs of near-duplicate portraits or scenery.

Use actual frames/thumbnails in the plan. Mark a thumbnail as a video/Live Photo/still, and distinguish full source duration from the proposed excerpt. A thumbnail is not evidence that an excerpt contains dialogue.

Local transcription can locate speech without sending private media to another service. The Seattle work used `faster-whisper` with a locally downloaded small model. Check uncertain language and low-confidence segments, especially when crowds, music, or silence cause hallucinations. Never turn an unverified transcript into exact quotation/subtitles. Original dialogue should be listenable in the review excerpt.

## HTML storyboard and edit manifest

A useful storyboard includes:

- Proposed location sections and their chronological flow.
- A shortlist with reasons, stable IDs, source links, and actual thumbnails.
- Playable, trimmed review clips where practical, with native clip sound for evaluating dialogue.
- A mode for inspecting alternatives, not just the selected shots.
- Exact source in/out values and positions in the edited video for each selected shot.
- Section start/end/duration, total runtime, and a separate position-unassigned coda when intervening chapters do not exist yet.
- Editable selection state and an exportable JSON decision list.
- A preview of the floating location-title treatment.

Read the current browser's selected checkboxes/export before rebuilding. A developer file's defaults may be older than user choices stored in the page. When changing the schema or storage key, migrate valid selections; do not re-add a deliberately unchecked shot. Synchronize accepted choices into the canonical manifest so downstream exports do not depend on browser-only state.

Calculate time from frame-quantized selected source intervals. An overlay adds no timeline length. Cross-dissolves overlap picture clips and shorten elapsed time unless compensating source handles are deliberately used; do not just subtract a duration label without changing the edit. Update the storyboard, cut list, previews, and exports together when trims change.

A practical manifest has `sections[]` with `id`, `title`, chronological `ids`, `optional`, and `coda`; `assets[]` has stable `id`, original `assetId`, aware capture `time`, `kind`, `selected`, `excluded`, `trim: [source_start_seconds, kept_seconds]`, and `plannedDuration`. Keep source duration and review status as additional fields. The helper computes frame positions from this shape; it does not decide which shots are good.

Keep title wording user-confirmed. A broad location name is better than a guessed restaurant/hotel. Private family labels such as “Dinner at Dylan's” can replace geographic labels when the user supplies them.

## Motion, audio, and finishing

### Live Photo edges

Use the original motion companion, with display orientation applied. Inspect original start/end plus retained start/middle/end. Distinguish subject motion from global camera movement. A child moving or someone smiling is valuable; the phone being lowered after a photo is usually expendable.

Global optical-flow tracking with a robust affine estimate can flag translation, rotation, and scale changes near the edges. Retain previously accepted manual trims; do not overwrite them by rerunning a draft analyzer. In the full-trip pass, retained start/middle/end sheets revealed residual phone drift that needed five manual end trims even after automated analysis. Treat thresholds as a draft, not a universal guarantee. In the Seattle analysis, sampled frames were scaled to a 320-pixel long side; feature tracks plus RANSAC helped detect camera shake. Central motion informed a threshold, and original/retained edge frames were visually checked. Some recommendations were manually adjusted after review.

Preserve the useful central interval and natural speed. Some usable clips are only about one second long. Do not fabricate duration through automatic loops, freeze extensions, or slow motion. If trimming leaves no satisfying moment, use an alternative or explicitly propose a still. A looped webpage demonstration is separate from looping footage in the actual edit.

Re-render review proxies after changing trims. Display the same source interval in the page and exported decisions. Frame rounding must not move an out point beyond the available source.

### Regular videos and dialogue

Prefer faces and interactions; keep a whole useful phrase with a little breathing room. Use scenery briefly to establish a place. A face-forward reaction near the end can be better than the opening action. Background sales patter or unrelated talk is not automatically useful dialogue.

Retain original sound for selected conversations. Live Photo audio stays muted by default. Keep non-dialogue ambience restrained if used. Schedule music dips around actual useful speech, with short smooth ramps; a loudness-based sidechain alone can duck for footsteps/crowds and violate the user's preference.

When a song is explicitly supplied, fetch the requested track/source with the requested tool where available. The prior task used `yt-dlp -x --audio-format mp3 --audio-quality 0` and retained metadata. Keep the original music separately from any ducked WAV. Fade the excerpt in/out; do not imply the full song plays in a short test.

Check the summed dialogue/music peaks, not just each stem. A limited voice stem plus music can still exceed full scale. Avoid repeated attenuation or processing during retries: regenerate from immutable sources or overwrite derived files deterministically.

### Song handoffs and the ending

This user wants destination-specific songs to play sequentially: outgoing music must reach silence before incoming music begins. Do not substitute an overlapping audio crossfade. Keep the picture moving through the handoff unless a different treatment is requested.

The first full-trip guide used a 3-second fade-out, 0.35-second gap and 1.2-second fade-in; the user found the transitions abrupt. A softer starting proposal is roughly 6–8 seconds out, around 0.8–1.2 seconds of silence, and 2–3 seconds in. These are adjustable audition values, not an approved universal preset. Choose outgoing musical phrases and incoming source positions deliberately; a longer volume ramp can still sound abrupt if it interrupts a phrase or introduces a loud passage. Keep source-in values in the manifest and retain the original tracks.

Audition short excerpts with several seconds before and after each handoff, including any dialogue. Check that the outgoing tail resolves, the silence feels intentional, and the new track enters gently. Confirm no unintended overlap or sudden loudness jump. Regenerate timing tables, stems and previews together only when that revision is requested.

The user also found the initial ending abrupt. Let the last human moment or sentence finish, then let picture and music resolve gently. When appropriate, propose a short picture fade and a little black at the end, with the music tail settling naturally. Do not extend a Live Photo by looping, freezing, or retaining shaky phone movement to create breathing room. Use available stable source handles or a deliberate closing treatment, and include its entire duration in the film’s budget. If a black tail is added, distinguish it from captured-media shot counts.

Review the final 10–15 seconds as a whole, not just the last frame. Check the last title’s exit, complete dialogue, the picture fade, the music tail, and the final file end. A structurally valid timeline can still feel cut off.

### Picture and titles

For landscape sources, fill 16:9 with a fixed crop only when the retained interval preserves people, heads, feet and important details. Review motion throughout the interval, not just its poster; shift the fixed crop when useful. If safety is uncertain, preserve the full image over a blurred extension. For portrait sources, keep the complete sharp image centered over an enlarged, strongly blurred copy of the same footage. Slightly darken and desaturate that background so it stays subordinate. Keep it synchronized and avoid added zooming/panning. Set the per-source framing and crop anchors in `prepare_media.py` inputs; do not crop an existing padded copy as a substitute for returning to its source. Correct orientation before sizing. Compare color across devices. Detect HLG/PQ and P3 metadata; do not merely retag HDR as Rec.709. Tone-map intentionally for an SDR delivery, preserve originals for future finishing, and state when color is baked into transcodes.

Check installed FFmpeg filters before depending on `zscale`. It was absent from this Mac's FFmpeg build and present on the owned Linux server. A remote render against already-authorized server files was streamed back over SSH; no originals were modified. Use a supported alternative when appropriate rather than silently omitting color conversion.

Default location introduction: lower-right, white serif place name, small uppercase date/subtitle, fine warm accent rule, gentle dark gradient/shadow for readability. Keep about 5% safe margins. Fade up roughly 0.5s, hold about 3s, fade out roughly 0.5s. It can span consecutive short shots in one section. Keep text clear of faces. Wrap long names intentionally. Introduce the combined market/waterfront section once rather than labelling every nearby stop again.

Optional restrained finishing choices: fade from/to black at the film boundaries; 0.3–0.5s dissolves between major places when enough handles exist; a few cuts aligned to musical phrases; dialogue beginning slightly before its picture; small color/exposure matching; extra time on a strong portrait or smile. These are suggestions, not automatic additions. Short Live Photo clips often work better with direct cuts.

## Scripted rendering and excerpt approval

For this user, a scripted MP4 is the default final deliverable; Resolve export is optional. After the visual plan is settled, render a short excerpt before the complete film. Roughly 30–60 seconds from a coherent location is a useful starting point. Include representative source color, people, portrait fitting and a location title. If a song handoff or ending remains uncertain, provide a separate short check rather than rebuilding the whole film. Identify each excerpt’s interval in the full timeline; label a non-contiguous demonstration as a montage.

Use the bundled `scripts/render_film.py`, documented in [rendering](rendering.md). It reads the canonical manifest and approved SDR media map and accepts an excerpt interval or full-sequence mode. Both modes must share shot trims, frame rounding, approved HDR-to-SDR conversion, rotations, title layout, source-sound policy and music automation. Slice music at its full-film position so an excerpt does not accidentally restart a song or move its fades. Keep the source manifest and originals immutable during rendering; write versioned derived outputs.

Before asking for approval, decode the excerpt, inspect representative frames and check its audio. Present the actual playable excerpt, its time range, and any material unfinished work. Do not silently treat unreviewed dialogue as a finished mix. Save the approved excerpt/version and settings with the plan. Wait for explicit excerpt approval before a full render unless the user already authorized skipping it. Once approved, complete the full render without asking for the same approval again. If requested changes materially alter the approved color, framing, title treatment or sound, revise the affected short excerpt first.

Use the bundled renderer for routine assembly; extend it when an approved finishing requirement is not yet supported. It should validate files, source bounds and chronology; apply orientation before sizing; reuse accepted SDR media; assemble frame-accurate picture and titles; mix music and approved dialogue; encode the MP4; and emit duration, decoding and audio-headroom checks. Keep working files in `work/` and deliverables in `outputs/`. Existing trip scripts may contain historical snapshots: inspect their inputs before reuse.

Reduce model/tool cycles: let one command carry the render through verification, cache reusable media/title/audio intermediates by source and processing settings, and print concise status or a small JSON report rather than full manifests and frame logs. A changed title should invalidate its affected outputs, not all camera media. Poll only when needed for progress or intervention. Technical checks can be scripted; subjective color, motion, dialogue and musical phrasing still require review. The bundled renderer has synthetic integration coverage; validate its outputs against the current trip’s accepted excerpt before a full render.

## Review and validation

Start with one coherent location/day, then broaden after its style is accepted. The Seattle task progressed from a 58s still/video test to Live Photo motion with music, dialogue/face-focused revisions, a full visual inventory, and an editor export. Those exact runtimes and songs are not templates for other trips.

For each deliverable, check missing files, chronology, source bounds, section durations, image/video orientation, alpha/readability, and audio. Decode rendered references with FFmpeg and inspect representative frames. Browser-check storyboard filtering, selection preservation, preview playback, and timeline recalculation. Keep an honest distinction between structural validation and testing in the target editing application.
