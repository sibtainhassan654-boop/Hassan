# Footage, photos, licences

1. Search Wikimedia Commons for long walks and single clips (`filetype:video`), then photos per stop, station first (nameboard, trains, station house). Only the real place. Read the licence on the file page.
2. Allowed: CC0, public domain, CC BY. CC BY-SA works too but asks that the film is shared alike: list them and tell the user. Never NC or ND, never "free to view".
3. `scout.py measure` looks at every second of a small copy of the walk (sharpness, light, shake, turning), `scout.py pick --ask "a person riding a bicycle"` finds moments by meaning. Look at the sheet, not only at the numbers.
4. `fetch.sh` takes the chosen pieces in the best size the server gives, picture only.
5. Avoid: faces close to the camera, masks and other marks of a special time, number plates, advertising, graffiti, scaffolding, places being rebuilt.
6. `sources.json` + `assets.py` write `ASSETS.md` and `CREDITS.txt`.
No footage of a stop: photos with depth, and say so in the report. Do not fill the gap with another place.

## Photos from Wikimedia Commons

Use `engine/picture/commons.py`. It asks the API once for many files and downloads only from the address the API gives (`thumb.wikimedia.org`). Never build addresses on `upload.wikimedia.org` by hand: the server answers 429 "does not comply with our robot policy". Look at every door, tower and bridge closely: in Würzburg a photo of the west door nearly stood in for the north door.
