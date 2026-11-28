# Solar T/L Status Dashboard

Live dashboard for GULF solar transmission-line (T/L) work, by partner (G100, Gunkul, Ratch/RPE, EGCO) and project, from pre-NTP to SCOD.

- `index.html`: Dashboard. Pick a partner and project to see the current step (status up-to-date), plant layout, connection point, risks and a block schematic.
- `timeline.html`: The full step plan for each project. Delayed steps are red.
- `data.json`: All data shown on the pages. Generated, don't edit by hand.
- `img/`: Plant layouts and route maps.

## Weekly update

The data comes from the partner trackers that a Power Automate flow copies every day into OneDrive `Documents/TL2027/Partner trackers`:

| File | Partner |
|---|---|
| `G100 - PEA 115kV TL_SS Flow Chart Plan SOSB R.1.xlsx` | G100 (sheets "(ENCOM) Transmission Line" and "(กบศ.) Transmission Line") |
| `Gunkul - Offsite Work Tracking SCOD70-73.xlsx` | Gunkul |
| `Ratch RPE - Offsite Work Tracking SCOD70-73.xlsx` | Ratch (RPE) |
| `EGCO - Offsite Work Tracking EGGO 5 Project.xlsx` | EGCO |

To rebuild:

```bash
# put the four files in raw/ as g100.xlsx, gunkul.xlsx, ratch.xlsx, egco.xlsx
python3 -I tools/extract.py raw tools/steps.json YYYY-MM-DD
python3 -I tools/kml2json.py tools/kml tools/routes.json   # only when route KMLs change
python3 -I tools/build_data.py tools/steps.json tools/risks.json data.json tools/routes.json
git add data.json && git commit -m "Weekly T/L update YYYY-MM-DD" && git push
```

Project details that are not in the trackers (company, MW, connection point, layout image, Gulf/PEA contacts) and the EGCO dates taken from the PEA TL Survey Report are set in `tools/build_data.py`. Risks are in `tools/risks.json`. Anything missing shows as "TBC".
