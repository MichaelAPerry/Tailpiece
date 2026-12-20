# Tailpiece

[Download for Windows](https://github.com/MichaelAPerry/Tailpiece/releases/latest/download/Tailpiece-Portable.zip) · [Release notes](https://github.com/MichaelAPerry/Tailpiece/releases/latest)

Write a letter on Windows, add a public-domain illustration and print it.
The portable app works offline. Open `Tailpiece.exe` in the extracted folder.
[How to use it](writer/Readme.txt)

Choose blank paper or one of 12 guides. Only the date, your words and your
chosen illustration go on the page. Preview shows the final page breaks.
Print uses the Windows dialog, including Microsoft Print to PDF when installed.

## Rebuilding the portable folder

The editor uses WPF and the Windows .NET Framework. From a Windows PowerShell
session in the repository, run the commands below with a populated collection.
The artwork ingestion tools run separately. An existing Artwork.tpa can also
be copied into the output folder instead of rebuilding the collection.

```powershell
.\writer\build.ps1
python writer/pack.py writer/out/Artwork.tpa
Copy-Item writer/Readme.txt writer/out/
python writer/package.py writer/out Tailpiece-Portable.zip
```

Run `Tailpiece.exe --check` from a disposable build folder with the full
library to run Windows smoke tests. This writes sample letters, UI snapshots,
XPS print proofs and check.log beside the executable. `python -m unittest`
runs the offline Python tests. The release archive contains only the app,
the illustration index and artwork, the quick guide and an empty Letters folder.
The source repository does not include the generated artwork database.

The local index matches titles, artists, subject tags and related terms.
Choosing a guide adds subject suggestions. A manual search takes precedence.
Ranked results favor reviewed scenes and automated QC passes. Every nonblank
conversion remains searchable. Each grayscale cell in the library represents
one IBM shade. The app doubles the row height and renders the grid as a
single image, so the printer does not have to align thousands of tiny glyphs.

## Met collection tools

Use Python 3.10 or newer and put [ascii-image-converter](https://github.com/TheZoraiz/ascii-image-converter/releases) on your PATH. Tested with v1.13.1.

```sh
python3 tailpiece.py mountains --limit 3
python3 -m unittest -v
```

Each run checks one page of up to 25 subject matches. Use `--offset 25` for the next page.
The limit counts new works. A page can yield fewer than requested. The importer skips
existing IDs, missing records and works outside Drawings and Prints. It requires a
public-domain flag, a Met image URL and a medium mentioning etching, engraving or woodcut.

The [Met API](https://metmuseum.github.io/) needs no key. One run uses up to eight
workers sharing a ceiling of 40 request starts per second across searches, metadata
and images. Actual throughput depends on latency and conversion time.

To import the twelve selected woodcuts by ID, run

```sh
python3 tailpiece.py --ids samples/woodcuts.ids --limit 12
```

JPEGs pass through memory. Each local UTF-8 `collection/<id>-ibm-480.json.gz`
is compressed as it is written and contains metadata and 480-column IBM shading (░▒▓█). Use `--width 120` or
`--width 240` for smaller versions and `--no-ibm` for plain ASCII.
120-column records retain their original filenames. To view a saved work offline
in a terminal wide enough for 480 characters, run

```sh
python3 -c 'from tailpiece import read_record; print(read_record("collection/359418-ibm-480.json")["ascii"])'
```

The reader accepts both JSON and gzip records. Existing JSON files stay in place and are skipped on repeat imports.

## Smithsonian collection

The Smithsonian importer uses the [Open Access bulk repository](https://registry.opendata.aws/smithsonian-open-access/).
It reads the American Art, Freer/Sackler, Cooper Hewitt and American History
metadata partitions. Only images individually marked CC0 qualify. Title and
subject terms narrow the print and drawing selection. Catalog tags can describe
a small detail, so inclusion alone says little about the finished illustration.

```sh
python3 smithsonian.py catalog
python3 smithsonian.py images --limit 10
```

Omit the limit for the full candidate set. This can transfer tens of gigabytes.
The limit selects the first N distinct media IDs, including previously saved
ones. Use `--unit SAAM`, `FS`, `CHSDM`, `NMAH` or `SIA` to select a media prefix.
Each process spaces requests at least 250 ms apart. A 403, 429 or 503 response
creates a HALTED marker. Inspect the cause before resuming. Completed files
survive interruptions. Requests and missing files are logged under
`collection/smithsonian/`. Only the converted text and metadata are saved in
`art/*.json.gz`. No calls to The Met are involved.

For offline quality checks install NumPy and Pillow, then run

```sh
python3 smithsonian_qc.py
python3 smithsonian_qc.py --sheet 0
```

The first command writes `collection/smithsonian/qc.csv`. The second creates
`review.png` there with 40 previews, starting at the specified zero-based row.
Review numbers can change on a new scan. Use the media ID for persistent
references. Flags identify candidates for closer inspection. A blank flags
column means the automatic checks passed. Always inspect a final print layout
for stray captions, borders and unrelated panels.

### Reviewed scenes

`samples/smithsonian-scenes.txt` lists 72 visually selected media IDs in
preview order. The matching CSV adds zero-based, right- and bottom-exclusive
crop coordinates. `smithsonian.scene_art(record, bounds)` applies a CSV row to
the corresponding archived JSON record in memory. Always check the result at
the intended print size. The preview shades approximate ink density.

The first full run recovered four missing S3 objects individually from their
CC0 catalog image links. The bulk command logs missing objects for separate
review. It does not automatically switch to the live museum site.

## Landing page

Run `python3 site_guides.py` after changing the guides. Stage all files in site/ beside Tailpiece-Portable.zip from the packaging step. The browser example renders the 480-column shading values for Smithsonian CHSDM-553BBD3874CA2-000001 from Artwork.tpa, with two vertical pixels per cell. Keep the ZIP outside source control.
