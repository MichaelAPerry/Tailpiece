# Tailpiece

[![CI](https://github.com/MichaelAPerry/Tailpiece/actions/workflows/ci.yml/badge.svg)](https://github.com/MichaelAPerry/Tailpiece/actions/workflows/ci.yml)

**Write someone a letter.** Tailpiece is a portable Windows typewriter with a collection of 9,706 illustrations. Write at your own pace, find a picture that belongs with the story, and print a letter you can fold into an envelope.

[Download Tailpiece for Windows (84 MB ZIP)](https://github.com/MichaelAPerry/Tailpiece/releases/latest/download/Tailpiece-Portable.zip) · [Write in your browser](https://michaelaperry.github.io/Tailpiece/write.html) (1,000 illustrations, works offline once saved) · [See the illustrations](https://michaelaperry.github.io/Tailpiece/) · [Read the 12 letter guides](https://michaelaperry.github.io/Tailpiece/guides.html)

![Tailpiece on Windows showing a letter about a pier, a grey-capped gull below the signature and six illustration choices](docs/desk.png)

## From blank paper to the mailbox

Extract the ZIP and open **Tailpiece.exe**. Everything you need travels in that folder. Copy it to a USB drive to write on another Windows computer. The app uses the Windows .NET Framework and works offline.

- **Write.** Start with a blank page or choose a guide. For a reply, the guide suggests answering your friend’s questions before sharing your own news. The prompts stay off the printed page. Press **F11** to put the sidebar away.
- **Edit.** The Edit menu has undo, redo, cut, copy, paste, select all, optional spelling checks and find and replace. The word count follows you as you type. Open an existing text file or save a draft as a .letter file.
- **Illustrate.** A tailpiece is a small picture at the end of a chapter. Here it sits below your signature. Choose a suggestion, search the collection, or leave the space blank.
- **Print.** Preview the page breaks and check the artwork. Your picture appears on the last sheet. Use US Letter paper in portrait orientation or select Microsoft Print to PDF.

## Where the pictures come from

The portable library holds 9,613 works from the Smithsonian and 93 from The Metropolitan Museum of Art. Each public-domain image was converted to rows of characters in five shades for black-and-white printing. Some scans retain captions and borders.

Words from your letter and the guide you choose help rank the suggestions. Try a subject like *gull*, an artist like *Hiroshige*, or a museum ID. Click a thumbnail to see the picture on the page and its credit in the sidebar.

## What stays with your letter

The **Letters** folder is the default place for drafts. Each .letter file keeps your text, date, guide and the museum ID of the selected work. The files are readable, unencrypted text. Keep **Artwork.tpa** beside **Tailpiece.exe** so saved letters can find their pictures.

## Looking for more artwork?

The [museum importers](IMPORTERS.md) are separate tools for people who want to expand the collection. They fetch eligible works, convert the images and save compressed records. The packer merges those records with a copy of your existing library. Put the resulting Artwork.tpa next to the app and reopen Tailpiece to search the new pictures.

[Keyboard shortcuts and guide sources](writer/Readme.txt) · [Build the Windows app](BUILD.md) · [Release notes](https://github.com/MichaelAPerry/Tailpiece/releases/latest)

## License

The Tailpiece code is under the [MIT License](LICENSE). The illustrations are not covered by it: they come from public-domain and CC0 works at the Smithsonian and The Metropolitan Museum of Art.
