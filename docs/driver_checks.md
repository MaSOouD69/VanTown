# Downtown driver checks (LM-018)

Open `data/silver/lm-018/review.html` on the laptop in a regular browser
profile only you use. Start with a few addresses the driver knows. You can also
use **Print blank** before going out. The printout contains the 20 candidates
and empty answer cells, even when there are saved reports.

**Every location starts unchecked. Loading access stays unknown.** The list
comes from the City's Downtown planning area and is independent of the
buildings saved in the live app. The numbers reproduce the LM-017 shortlist
order. They do not prescribe a driving route.

## Ask the driver

While safely parked, ask the driver to point out the delivery entrance and
describe how they recognized it before comparing the nearby evidence. Do
not enter a restricted area to complete a check.

| Check | What to compare |
| --- | --- |
| Address | Does the building match the street and number at the green City address point? |
| Entrance | Could the driver identify an actual delivery door or bay? The point on the map represents the address only. |
| Lane | Does the particular blue lane serve this building? Compare the actual connection to the door. |
| Sign | Does the current sign at the orange meter match the displayed label? Use the meter IDs to distinguish nearby posts. Leave unclear codes unknown. |

Choose **On site** for your own direct observation or **Driver report** for
someone else's account. Record **Yes**, **No** or **Unknown** independently.
Use Unknown for skipped, unsafe or unclear checks. **Save check locally** puts
one stop into **Needs review**. The progress count tracks distinct stops with
a report, including revisits and uncertain results. Recording a second report
preserves earlier reports and reopens review. An answer never propagates to
another stop, even if both link to the same post or lane.

## Owner review

Use **History & review** to compare the latest report with prior findings
and independent evidence. Only the owner should record a decision. This is a
workflow convention on a private device. The file has no authentication.

- **Revisit** when evidence is incomplete or reports disagree. Resolve a
  conflict by checking the precise location again.
- **Set aside** for a mismatch after reviewing a No. Preserve the report
  and the source map.
- **Corroborated** requires four Yes answers and a separate owner decision
  attesting to direct observation on site or independent confirmation of
  all four findings. A driver's report requires independent confirmation.
  This status covers the four comparisons only.

Check actual signs, hours, eligibility, clearance and access separately.
The checklist cannot establish permission to stop, unload or enter. It
does not save a door pin, update a canonical record or publish evidence.

## Keep reports private

Save in one tab and reopen the **same file at the same path in the same
browser profile**. The browser stores structured answers and decisions locally
without encryption. Each entry has a UUID and a UTC logging time displayed in
Vancouver time. Each review refers to its specific report. The storage key
includes the map digest and address, lane and post IDs. There is no account,
automatic transfer or backup. A copied HTML file contains no saved reports.

Local file storage varies by browser. Clearing data, using private browsing,
moving the file, changing profiles or a different map snapshot can leave the
history unavailable. Record the actual visit time with Vancouver offset and
any extra evidence on private paper. If saving fails or another tab changes
the history, keep the answers on paper and reload before trying again.
Use a blank sheet if local storage is blocked.

Keep completed sheets out of Git, synced folders, messages and issue trackers.
Exclude names, clients, codes, faces, plates, photos and confidential entry
instructions. Follow the [evidence review protocol](data_collection.md).
Share only aggregate counts and general issues. Review and publication are
separate decisions.

## Rebuild and validate

The [LM-017 research snapshot](https://github.com/MaSOouD69/VanTown/pull/17)
supplies the local `review.html` and `audit.json` in `data/silver/lm-017/`.
Neither file ships in Git. Use the [project Python environment](../README.md#separate-data-tools)
and locked Leaflet 1.9.4 from a clean `frontend/` install with
`npm ci --ignore-scripts`. Run from the repository root with Python 3.13 and
Node 22. On POSIX substitute `.venv/bin/python`.

```powershell
.\.venv\Scripts\python.exe -m scripts.driver_checks
.\.venv\Scripts\python.exe -m pytest -q
node --test tests/driver_checks.test.cjs
```

Use `--source` with the path to the LM-017 folder if it is in another
checkout. Use `--name lm-018-2` for a fresh output folder. Keep the original
file in place if it has browser history. The tool reads the audited data
block without executing the source page. It checks the map hash, attribution,
20 ranks, original links, unflagged posts and geometry strictly inside the
supplied boundary. It checks each distance in EPSG:26910 against the 50 m
limit and the supplied value rounded to a tenth of a metre. Coordinates in
the file remain longitude then latitude in EPSG:4326.

The initial snapshot covers 20 addresses, 18 distinct lanes and 17 distinct
meter posts. Fourteen addresses link to a CVLZ post and six to a LOADING ZONE
post. Distance is measured from the address, and curb side or an entrance
cannot be inferred from proximity. The generated audit records the input and
output hashes. No City requests, app integration or deployment are needed.

Contains information licensed under the
[Open Government Licence – Vancouver](https://opendata.vancouver.ca/pages/licence/).
