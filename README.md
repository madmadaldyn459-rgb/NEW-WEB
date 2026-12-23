# ZYRON UABE WEB

Flask web edition of the ZYRON UABE Unity asset workflow.

## Render settings

- Runtime: Python
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app --workers 1 --threads 2 --timeout 300`

Set these environment variables in Render. Never put passwords in GitHub:

- `SITE_PASSWORD`: website login password.
- `FLASK_SECRET_KEY`: generate a long random secret in Render and keep it unchanged between deploys.
- `MAX_UPLOAD_MB`: optional; defaults to 100.
- `DATA_DIR`: optional; defaults to `/tmp/zyron_uabe_workspaces`.

## Included tools

- Password-protected Arabic web workspace.
- Unity upload, object list, and search by PathID / Type / Name.
- TXT / JSON extraction and replacement by selected PathIDs.
- Object-table deletion by PathID, Type, or Name, with a reopen-and-verify step and best-effort cleanup of script/container references. Other asset references may still point to removed objects, so use a backup.
- ZIP mass replacement by PathID in each filename.
- Mass extraction by Type or Name; mass replacement from ZIP for those selected objects.
- Multi-file replacement where each filename starts with its PathID.
- PNG export for Texture2D, Sprite, and Texture2DArray.
- PNG replacement for Texture2D using a ZIP whose PNG filenames start with PathID. Texture2DArray editing is not supported by ArisuFxPy; Sprite replacement is not included because the documented API only confirms Sprite export.
- TXT string replacement inside ZIP archives.
- MeshCollider Test and Avatar Headshot script tools.
- Location Reveal (Shader / Optional) using the public `shader_colors` GitHub folder.
- Map ZIP wall-collider workflow: processes the largest file in the ZIP, then places the modified file back into the archive with the selected Unity packer.
- PathID list download, RGB color picker, and Unity repacking options.

## Not included / limitations

- Object deletion removes entries from each serialized file object table and verifies that the selected PathIDs are absent after reopening the output. It also filters matching script-type and resolvable AssetBundle container entries. It cannot guarantee that every arbitrary PPtr inside every asset is updated; deleting referenced objects can leave broken references. Keep the original file and test on a copy.
- The interface is Arabic for now; language switching is intentionally postponed.
- The development environment did not have Flask or ArisuFxPy installed, and no real Unity test bundle was available. Python compilation and browser-JavaScript syntax checks passed, but actual Unity parsing, modification, and repacking still require a deployment test with a copy of a real file.
- Render Free uses temporary storage; files can disappear after a restart or redeploy. Its 512 MB RAM limit can be insufficient for large Unity files or ZIP archives. The wall ZIP tool therefore has stricter size limits.

Always test on a copy of your Unity file and keep the original backup.
