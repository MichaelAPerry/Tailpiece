# Adding museum illustrations

The [Windows download](https://github.com/MichaelAPerry/Tailpiece/releases/latest) already includes the library. These optional Python tools run separately on a machine with internet access. They never need your letters.

## Extend the portable library

1. Download the source for the release. Run the commands from its root. Use Python 3.10 or newer and put [ascii-image-converter](https://github.com/TheZoraiz/ascii-image-converter/releases) on your PATH.
2. Copy the installed Artwork.tpa into the source root. Keep the original with the app.
3. Run an importer. For example, collect up to three Met prints, then build a new archive.

```sh
python3 tailpiece.py mountains --limit 3
python3 writer/pack.py Expanded.tpa --base Artwork.tpa
```

For Smithsonian works, run the catalog, images and quality checks below before packing. Both importers write to the same collection tree. The packer includes nonblank Smithsonian records and Met records in the default 480-column IBM format. With --base it keeps the existing entries and adds only new museum IDs. Choose a new output filename on every run. If a run fails, keep using the original library.

4. Copy the portable folder to a new location. In that copy, rename Artwork.tpa to Original.tpa and place Expanded.tpa beside Tailpiece.exe under the name **Artwork.tpa**. Launch that copy, search for a new title or ID and check it in Preview. Keep the new archive with the app when moving to USB.

There is one active library per folder. Tailpiece reads its index at startup. An illustration in a saved letter is a reference to its museum ID. If you build a smaller library without that ID, the letter loses access to the picture. Use the original archive to recover it.

## Build a library from scratch

Run `python3 writer/pack.py Custom.tpa` after collecting works. Without --base, the output contains only the records in your local collection and an existing output file will be overwritten. Smithsonian records without a quality report are marked unscreened.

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
