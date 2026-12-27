<h1 align="center">Paper for Anki</h1>

<p align="center">
  Press <kbd>W</kbd> during a review to check a formula, a diagram, or the periodic table without leaving your card.
</p>

<p align="center">
  <a href="https://ankiweb.net/shared/info/1803057887"><strong>Get Paper on AnkiWeb</strong></a>
  &nbsp; · &nbsp;
  <a href="#quick-start">Quick start</a>
  &nbsp; · &nbsp;
  <a href="#shortcuts">Shortcuts</a>
  &nbsp; · &nbsp;
  <a href="https://github.com/thepeacemonk/Paper/issues">Report a bug</a>
</p>

<p align="center">
  <img src=".github/Paper_group.svg" width="760" alt="Paper’s deck widgets in light and dark mode, and the viewer showing a periodic table, a synapse diagram, and an enzyme kinetics chart.">
</p>

## Quick start

1. In Anki Desktop, open **Tools → Add-ons → Get Add-ons**, enter `1803057887`, and restart Anki.
2. Open **Tools → Paper → Paper Settings**. If you use Onigiri, look under **Onigiri → Paper → Paper Settings**.
3. In **Sheets**, drop your images or click to browse. Paper accepts PNG, JPEG, WebP, GIF, and SVG files.
4. Start a review and press **W**. Pick a sheet by name or number, then press **Esc** to return to your card.

Use the pencil to rename a sheet and the arrows to change its position. The order sets the number shortcuts, so move your most-used sheet to the top to reach it with **W**, then **1**. Changes take effect immediately.

## Shortcuts

| Key | Action |
| --- | --- |
| <kbd>W</kbd> | Open Paper during a review or close it with the default hotkey |
| <kbd>Esc</kbd> | Close the viewer |
| <kbd>1</kbd>–<kbd>9</kbd> | Jump to sheets 1–9 |
| <kbd>0</kbd> | Jump to sheet 10, or reset the zoom if you have fewer sheets |
| <kbd>←</kbd> / <kbd>→</kbd> or <kbd>A</kbd> / <kbd>D</kbd> | Move to the previous or next sheet |
| <kbd>+</kbd> / <kbd>−</kbd> | Zoom in or out |
| <kbd>Ctrl</kbd> or <kbd>⌘</kbd> + scroll | Zoom with the mouse or trackpad |
| <kbd>P</kbd> | Toggle **Always on Top** |

Change the review shortcut in **Paper Settings → Controls → Reviewer Hotkey**.

## Studying with Paper

- **Keep a chart in view.** Press **P** to pin the viewer above Anki. Lower **Viewer Opacity** in **Controls** to see the card underneath.
- **Read small labels.** Fit a sheet to the window for an overview, then zoom in and drag to pan. Turn on **Remember Last Sheet** to reopen the same reference next time.
- **Open a sheet before a review.** Click a thumbnail in the deck browser widget. With [Onigiri](https://ankiweb.net/shared/info/1011095603), you can also add Paper to the Bento grid, pin it to the sidebar, and match Onigiri’s theme and accent color.

## Backups

Paper stores imported images in `user_files/sheets/` and saves their names, order, and your preferences in `user_files/paper_config.json`. To back up both, copy the entire `user_files/` folder from the Paper add-on directory.

## Credits and support

Paper (formerly PopSheet) is by [PeaceMonk](https://github.com/thepeacemonk), inspired by [ChartPop](https://ankiweb.net/shared/info/317566972). Paper is licensed under the [GNU GPL v3](LICENSE) and includes [Allo Variable](web/fonts/OFL.txt) (SIL OFL 1.1) and [dooicons](https://dooicons.vercel.app/) (MIT).

If Paper helps you study, you can [leave a review on AnkiWeb](https://ankiweb.net/shared/info/1803057887) or support development through [GitHub Sponsors](https://github.com/sponsors/thepeacemonk), [Ko-fi](https://ko-fi.com/peacemonk), or [Buy Me a Coffee](https://www.buymeacoffee.com/peacemonk).
