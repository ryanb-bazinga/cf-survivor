# Wall prints

These scripts make the printed pieces for the office wall: the weekly 11x17 standings, the final standings, the wall headers, the cast cards and the Cricut badges. They read the season's tracking workbook from the Vault folder `15 Survivor League/Season NN/` and save the PDFs back into that same folder.

## One-time setup on this Mac

Run these three commands in Terminal. They make a private Python setup inside the repo folder (`.venv`, kept out of git). Nothing is installed system-wide.

```
cd ~/Projects/personal/cf-survivor
python3 -m venv .venv
.venv/bin/pip install -r tools/wallprints/requirements.txt
```

## Every week, after the episode

1. Tick the boxes on the episode's tab in `Survivor Tracking Season NN.xlsx`, then save the workbook in Excel.
2. Rebuild the site data: `.venv/bin/python build.py NN`
3. Make the wall print, using the episode number that just aired: `.venv/bin/python tools/wallprints/standings11x17.py 5`
4. Open `Season NN/Survivor NN Weekly Standings 11x17 - After E5.pdf` and check the four boxes across the top (immunity, voted out, idols, top scorer) against the episode.
5. If one box needs special wording this week (a coin flip, a double boot), add a line under `notes` for that episode in `settings.json` and run step 3 again. Example: `"notes": {"9": {"voted_out": "Merged, lost coin flip"}}`. The keys are `voted_out`, `immunity` and `idols`.
6. Send the PDF for printing, the same as last season.

On the last episode, once someone has Win Survivor ticked, step 3 makes the Final Standings page instead. Its wording comes from the season's `final` block in `settings.json` (jury vote line, finale note, footer, QR caption).

The script works every score out from the checkboxes and the point values in row 3 of each episode tab. It never uses Excel's saved totals. If those totals don't match the checkboxes, it prints a warning: open the workbook in Excel, save it, and run again. The print is right either way.

## Once a season

1. Add the season to the site's `data/config.json` first (tribes and colors, merge episode, air dates). The prints read the same facts, so they are typed once.
2. Add the season under `seasons` in `settings.json`. Only the parts that differ from the defaults are needed. The defaults are: the logo at `Season NN/Graphics/US_SNN_logo.png`, photos in `Season NN/Graphics/Survivor Pictures/` and the workbook at `Season NN/Survivor Tracking Season NN.xlsx`.
3. Wall headers: `.venv/bin/python tools/wallprints/wall11x17.py`. You get a logo page, one page per tribe and JURY. Use `wall_headers` in `settings.json` to choose the pages.
4. Cast cards: `.venv/bin/python tools/wallprints/cards.py`. The first run with no `cards` list prints one built from the workbook's Cast tab. Paste it into `settings.json`, fix the nicknames, and run again. A castaway with no photo is skipped with a message. To check one card first, add `--proof "Full Name"`.
5. Badges: `.venv/bin/python tools/wallprints/badges.py`. You get a PDF and a transparent 300 dpi PNG for each badge in `Season NN/Badges/`, plus a preview sheet.

## Settings

`settings.json` holds the league folder (`root`), the site link for the QR code, and one block per season. Every script also takes `--season NN` (default: the site's current season), `--root` and `--out DIR` (for test runs into another folder).

The episode count comes from the workbook: every tab named E1, E2 and so on counts. If Season 52 scores each 2-hour broadcast as one tab, the prints follow on their own. To cap it, set `episodes` for the season in `settings.json`.

## Fonts

Poppins is in `fonts/` (open font license, see `fonts/Poppins-OFL.txt`). Extenda and Aileron stay in the Vault at `15 Survivor League/HQ/wallprints/` and are read from there. Extenda is a paid font marked "all rights reserved", so it does not go in this public repo.

## Tested

On 2026-12-23 these scripts remade the Season 51 Final Standings, wall headers, all 42 cast cards and the badge sheet. Each one matched the printed Season 51 PDF pixel for pixel. The badge PNGs match apart from edge smoothing.
