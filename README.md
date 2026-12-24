# ZYRON UABE WEB

Flask web app for Unity asset workflows.

## Deploy on Render
- Build: `pip install -r requirements.txt`
- Start: `gunicorn app:app --workers 1 --threads 2 --timeout 300`
- Set `SITE_PASSWORD` and `FLASK_SECRET_KEY` in the service environment.

## This revision
- Raises batch ID parsing ceiling to 5000 (subject to Render Free memory/CPU limits).
- Adds clearer mass replacement diagnostics for unmatched PathIDs and TXT/JSON type mismatches.
- Explains that TXT replacement is for TextAsset; JSON is used for other parseable object types.
- Improves TXT/JSON search-and-replace in ZIP files, including UTF-8, UTF-8 BOM, UTF-16, CP1256 and CP1252 text encodings.
- Prevents an edited JSON file from being returned if the replacement makes it invalid.

The application still needs real-world verification with the user's Unity file and exported TXT/JSON files. The source has been syntax-checked; ArisuFxPy operations cannot be fully validated without those actual assets.
