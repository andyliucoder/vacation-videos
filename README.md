# Vacation videos

Local vacation-film planning and rendering workspace. Read [PROJECT.md](PROJECT.md)
for accepted decisions, current artifacts, and processing steps that should not be
repeated. The reusable workflow lives in [skills/vacation-video](skills/vacation-video/SKILL.md).

Git tracks root project documentation and the reusable skill in `skills/`.
The `work/` and `outputs/` folders are ignored entirely: trip scripts, edit
manifests, inventories, media, previews, soundtracks, and exports stay local.
Move any trip scripts or manifests that should be versioned into a dedicated
source folder before adding them to Git.

This repository is not a backup of trip data. A fresh checkout needs the
corresponding local working files and media before previews or renders work.
Keep independent backups of those files. Project notes can contain private trip
metadata and local paths.

Keep intermediate files in `work/` and deliverables in `outputs/`, with separate
subfolders for new trips. Do not modify the original Immich assets or metadata.
