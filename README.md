# Vacation videos

Local vacation-film planning and rendering workspace. Read [PROJECT.md](PROJECT.md)
for accepted decisions, current artifacts, and processing steps that should not be
repeated. The reusable workflow lives in [skills/vacation-video](skills/vacation-video/SKILL.md).

Git tracks root project documentation and the reusable skill in `skills/`.
The `work/` and `outputs/` folders are ignored entirely: trip scripts, edit
manifests, inventories, media, previews, soundtracks, and exports stay local.
Reusable tools extracted from trip scripts live in the tracked skill; see
[script tools](skills/vacation-video/references/script-tools.md) for their inputs,
dependencies and commands. The [generic renderer](skills/vacation-video/references/rendering.md)
uses the same pipeline for preview excerpts and full films. Trip-specific manifests
and media stay local.

This repository is not a backup of trip data. A fresh checkout needs the
corresponding local working files and media before previews or renders work.
Keep independent backups of those files. Project notes can contain private trip
metadata and local paths.

Keep intermediate files in `work/` and deliverables in `outputs/`, with separate
subfolders for new trips. Do not modify the original Immich assets or metadata.
