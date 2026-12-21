# Building Tailpiece for Windows

## Rebuilding the portable folder

The editor uses WPF and the Windows .NET Framework. From a Windows PowerShell
session in the repository, run the commands below with Artwork.tpa from the portable download in the repository root.
The artwork ingestion tools run separately. See [the importer guide](IMPORTERS.md) to build a custom library.

```powershell
.\writer\build.ps1
Copy-Item .\Artwork.tpa writer/out/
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

## Landing page

Run `python3 site_guides.py` after changing the guides. Stage all files in site/ beside Tailpiece-Portable.zip from the packaging step. The browser example renders the 480-column shading values for Smithsonian CHSDM-553BBD3874CA2-000001 from Artwork.tpa, with two vertical pixels per cell. Keep the ZIP outside source control.

## Browser version

Run `python3 site/build_web.py Artwork.tpa` from the repository root. Use
`--count 100` for a smaller library (default 1,000). The generated
`site/write.html` opens offline in a browser with raw DEFLATE support.
Publish it alongside index.html on gh-pages. Letters with pictures outside
the subset retain their IDs, but need the Windows library to print with art.
