# ReadAhead-Scores
MusicXml Scores for ReadAhead Sightreading

These scores are bundled into the [ReadAhead](https://github.com/ajayveeage/ReadAhead)
app, which includes this repository as its `scores/` submodule. 

- Add `.musicxml` or `.mxl` files. Folders become categories in the app.
- Set initial difficulty in the `work-number` field: 1–5, or 0 for Unknown.
- Before committing, run `python3 update_difficulties.py -u -d`.
  `-u` copies the level from each `.musicxml` file whose work number is
  `category-level` (for example `practice-2`) into `difficulties.txt`. `-d`
  removes entries whose file does not exist. Without options, it prints help.
- `-ub` (update backwards) sets the work number in each listed `.musicxml` file
  from `difficulties.txt`. It cannot be combined with `-u`.
- Only add music you are allowed to redistribute.
