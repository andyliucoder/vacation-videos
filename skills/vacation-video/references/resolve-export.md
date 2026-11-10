# DaVinci Resolve export

Use this workflow only when an editable editor deliverable is requested. The default is now a scripted MP4: a short approval excerpt first, then the full render after approval. See [scripted rendering](workflow.md#scripted-rendering-and-excerpt-approval).

## Choose the deliverable honestly

A native `.drp` is a Resolve project export; creating and testing it requires Resolve (and its available UI or scripting integration). If it is installed, create a separate project/timeline without changing unrelated user projects, import the edit, verify it, and export the native project. Recheck availability at export time: Resolve was absent during the Seattle-only export but installed and running during the full-trip export.

Without Resolve, deliver a supported interchange timeline and media package, clearly labelled as such. Do not rename XML to `.drp`. The Seattle package uses Final Cut Pro 7 XML (`xmeml` version 5); import inside Resolve was not tested. Read the current official documentation when implementing a different interchange format or application version.

References: [Blackmagic XML-import guide](https://documents.blackmagicdesign.com/UserManuals/DaVinci-Resolve-15-Color-Correction.pdf), [Apple FCP7 XML elements](https://developer.apple.com/library/archive/documentation/AppleApplications/Reference/FinalCutPro_XML/Elements/Elements.html).

## Media and timeline

For this user, preserve the accepted SDR editing-copy workflow when making a new trip export. Keep each source separate and full length for trim handles, but normalize it to consistently tagged Rec.709 before importing. Build a neutral SDR Resolve project without another HDR conversion or compensating grades. Use originals directly only when requested or after representative native checks establish a match to the accepted look. Do not substitute thumbnail-only or short review proxies for full-length editing media.

Tone curves are trip decisions, not universal presets. July 2024 used FFmpeg Mobius; the user rejected that exact conversion as too bright on the newer SoCal footage and explicitly chose the Hable conversion already used by its storyboard previews. Reuse the accepted trip preview conversion at export resolution, compare source thumbnails/playable previews with native Resolve frames, and check highlights, skin tones, shadow contrast and portrait framing. Preserve camera originals read-only outside the editing copies. State that normalized 1080p SDR copies lose HDR latitude/original-resolution reframing.

Use unique filenames derived from stable shot IDs. Include original-source links and enough full-duration source handles to adjust reviewed cuts. State whether packaged files are camera originals or normalized transcodes. The Seattle media are high-quality H.264 SDR Rec.709 1080p30 transcodes with portrait pictures fitted in full; source in/out values are frame-quantized. Do not assume these transcodes preserve HDR or original-resolution reframing latitude.

In FCP7 XML:

- Set the sequence rate, dimensions, sample characteristics, duration, and timecode consistently. Seattle uses 30 fps, non-drop-frame, and a 00:00:00:00 sequence start to match the storyboard.
- Encode frame-based `start/end` and `in/out`; their differences must match. Validate source bounds against actual normalized media frames. Still sources can have a sufficient declared hold duration.
- Use proper local `file:///` media URLs and percent-encode paths. File IDs and clip IDs must be consistent. `file` references without metadata must resolve to a full definition in that XML.
- Put picture cuts on V1 and separate location overlays on V2. Source clips remain distinct; do not flatten the whole film and call it an editable timeline.
- Use section markers and preserve shot names/IDs.
- Keep a return-day coda in a separate timeline when intervening trip chapters have not been built.
- If encoding split stereo channels, route left/right to their corresponding outputs and link each pair. Link dialogue to its picture clip. Do not include a comparison mix on top of the active stems, which doubles the sound.

Native Text+ may not survive interchange. The current fallback is four-second-ish ProRes 4444 overlays with alpha, plus editable SVG and PNG sources. Fade animation is rendered into those overlay clips. They are movable/removable, but their wording is not native editable Resolve text. Verify transparency and contrast in a reference render; state this limitation.

For predictable sound, the current export uses separate dialogue and music WAVs. Dialogue-only music dips are baked into the ducked WAV; the original song is included for replacing it with editable automation. Moving conversations requires updating music automation. Do not imply baked stems have native editable gain keyframes.

## Portability and verification

Provide a relinking helper or clear media-relink instructions when using absolute local paths. On moving a project folder, rewrite XML paths, regenerate checksums, and rebuild ZIPs. Keep the folder structure intact. An archive made before relocation may still contain old absolute URLs.

Validate XML parsing, unique clip IDs, full file definitions, media existence, all link targets, source bounds, contiguous primary video, exact sequence duration, title alpha, and actual media durations. `scripts/validate_resolve_xml.py` handles the structural/local-path checks. It targets explicit direct-cut timelines like this project; add transition or nested-sequence handling before using it for those exports. It does not validate Resolve's interpretation of effects or audio routing.

When a full reference render is requested, render it from the same decisions, check summed-audio headroom, decode it, and inspect section titles/representative cuts. For project-only delivery, use structural checks plus actual Resolve timeline/media/title/audio checks and short spot previews as needed; do not render the whole movie merely to satisfy export verification. Include import instructions and mark actual Resolve import as unverified when the app is unavailable. Verify an archive can be read before delivering it.

Existing project scripts under `work/resolve_*.py` are Seattle-specific historical implementation, not generic skill helpers. Some cache transcodes by filename; changed color settings can require explicit regeneration. `resolve_finish.py` applies attenuation in-place and is not safe to rerun repeatedly against already-finished stems. Rebuild audio from sources before applying finishing, or refactor to deterministic outputs first.

## Native integration observed on this Mac

Resolve 21.2 and its local scripting documentation were present during the full-trip work. Read the installed documentation at `/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/` before relying on version-specific APIs. An external `scriptapp("Resolve")` connection returned no application object; internal Lua in Workspace → Console worked. Do not enable external/network scripting merely to make an export when the internal console is sufficient.

The safe internal console did not expose `dofile`; a directly entered, locally prepared Lua command successfully created a separate project, imported the XML through `MediaPool.ImportTimelineFromFile`, checked picture/title counts and timeline length, saved it, and called `ProjectManager.ExportProject` to produce a real `.drp`. Avoid assuming unrestricted Lua file I/O. Verify the exported file and inspect the resulting project in Resolve before reporting success. Refresh native window/menu state after project or page changes; do not replay stale element indices.

Keep the native project and all referenced media under the final export folder before exporting. Deliver the `.drp` with its media package and relinking instructions; a `.drp` by itself does not embed the source videos. A reference render from a separate FFmpeg pipeline verifies that pipeline, while actual Resolve import/playback checks establish what Resolve interpreted. Report the two separately.

### HDR and mixed-rate native checks

Do not rely on merely selecting color-managed mode: verify that tone mapping is enabled. A SoCal export initially retained `inputDRT=None` and `outputDRT=None`, producing oversaturated, clipped iPhone HLG footage despite automatic color-management labels. The initial correction used custom DaVinci YRGB Color Managed, DaVinci Wide Gamut/Intermediate working space and Rec.709 Gamma 2.4 output. The user then found dual DaVinci input/output DRT too bright and flat; the later SoCal revision used input DRT None and output DRT DaVinci, plus an editable HLG-only exposure/contrast grade. Do not treat either configuration as a universal approved look. Retain correctly detected per-clip HLG, P3 or Rec.709 input tags. Read back each setting after applying it; a batch setter may partially apply settings before returning false. Inspect native exported stills from HDR and SDR shots, skin tones, bright skies and titles before saving the final `.drp`. Check brightness and shadow contrast as well as saturation; numerically valid settings alone do not establish a pleasing conversion. Apply editable exposure/contrast adjustments only to the affected source class and compare bright, shaded and indoor examples. Keep project-specific grading numbers in the trip notes, rather than using them as a universal preset.

Mixed source frame rates can round `AppendToTimeline` durations differently from the sequence frame rate. Assert every resulting start/end against the approved frame timeline. On Resolve versions exposing `SetRightOffset`, adjust the right edit point by the measured duration difference and recheck; never leave one-frame gaps. In FCP7 XML with original mixed-rate sources, compare source and sequence durations after rate conversion, rather than requiring equal raw frame counts.

If a multichannel camera audio stream cannot append to a stereo track, preserve the original and prepare a separate full-length stereo WAV for editable sound. Keep unreviewed camera sound muted and say so; do not describe it as finished dialogue mixing. Link matching camera sound and picture where supported.
