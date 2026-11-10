# Personal setup and existing Seattle work

Read this only when connecting to this user's Immich server or resuming the existing project.

## Workspace

- Canonical folder: `/Users/aliu/PERSONAL/vacation-videos`.
- `PROJECT.md` is the current project handoff; `work/` contains working scripts and caches; `outputs/` contains deliverables.
- The original Codex-generated folder is a compatibility symlink to this folder. Use the canonical folder for new operations.
- Discoverable skill: `~/.codex/skills/vacation-video` points to this project's `skills/vacation-video` folder. The project copy is the editable source.

## Immich connection observed in this project

- Photos UI: `http://192.168.8.175:2283/photos`.
- SSH host: `192.168.8.175`; the previous task explicitly authorized SSH. Use existing SSH configuration; no passwords or API keys are stored here.
- Observed host: `cheznut-server`; SSH account was `aliu`.
- Observed containers: `immich_server`, `immich_postgres`; server storage `/srv/immich` mounts as `/data` in the Immich container.
- Server reported Immich 3.1.0 during the original investigation. Recheck rather than assume the schema/API is unchanged.

Prefer the supported API when an existing authorized credential is available. The original inventory instead used local read-only SQL over authorized SSH, avoiding API-key retrieval/creation. That approach is a fallback for this owned server, not a requirement for every Immich deployment. Wrap SQL in `BEGIN READ ONLY` and `ROLLBACK`; inspect column names before constructing queries. Do not print environment variables or secrets to discover credentials.

Observed inventory fields included `asset.id`, `type`, `originalPath`, `fileCreatedAt`, `localDateTime`, `duration` (milliseconds), `livePhotoVideoId`, `deletedAt`, and dimensions; `asset_exif` supplied GPS/timezone; `asset_file` supplied thumbnails, previews, and transcodes. Hidden linked videos were generally Live Photo companions. Classify by explicit linkage, not visibility alone.

For local review copies, `/data/...` paths mapped to `/srv/immich/...` on the host. Filenames/paths must be safely quoted or passed as argument arrays. Keep original files intact. `tar` over SSH was used to copy batches of known paths without changing the server.

## July 2024 trip facts, not defaults for other trips

- July 22–23, 2024 Seattle visit; one unlocated July 24 departure detail; July 29 return dinner in Tukwila after Canada.
- Current main sections: Arrival & the rooftop; Seattle Center; Pike Place Market and Waterfront; Dinner at Dylan's.
- Do not restore the removed after-dark passage or unchecked S021 while regenerating the plan.
- Some phones stored Eastern local timestamps. Stored UTC capture timestamps aligned the observed scenes when converted to Pacific. Do not sort the uncorrected displayed local timestamps.
- Soundtrack: “Somewhere Only We Know (Remastered 2024),” from the user-provided YouTube link `https://www.youtube.com/watch?v=xFGE8BuOn0g`, downloaded with `yt-dlp` and extracted as MP3. This choice applies to this film only.
- Vancouver uses Tom Petty’s “Free Fallin’” (`https://www.youtube.com/watch?v=1lWJXDG2i0A`); Sea to Sky/Whistler and the return use Lord Huron’s “Ends of the Earth” (`https://www.youtube.com/watch?v=o1XCcET_MFI`). Songs are specific to this film.
- The complete film has a 10-minute maximum. Preserve browser exclusions S021, V049, V050 and V160 and the removed after-dark section unless the user changes them. Expand the Seawall and food coverage as recorded in the current manifest.
- The Seattle-only deliverable was XML plus media. Resolve 21.2 became available during the full-trip export, and a real full-trip `.drp` was created under `outputs/Vacation-Resolve/`. Read current files and verification status before declaring any export finished.
- The user then requested softer song handoffs and a less abrupt ending, followed by “don’t worry about re-building. just update the skill.” These finishing preferences are saved guidance; they have not been applied to the existing exported media. Do not resume that rebuild merely because this note describes it. Read the current `PROJECT.md` and manifest for precise selections/durations instead of assuming historical counts remain current.
