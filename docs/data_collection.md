# Data collection and review protocol

The [LM-002 inventory](source_inventory.md) defines the Downtown study area,
compares City sources and specifies the first sample. LM-003 preserved that
[sample in Bronze](../data/bronze/README.md) with its source and licence
evidence. A meter restriction is a lead for review.
Do not infer curb geometry or access from a nearby meter or address.

## Open-data acquisition (Phase 2)

1. Inventory candidate official Vancouver datasets and identify the publisher,
   exact catalog/resource URL, update cadence, record identifiers, available
   geometry, source CRS, licensing/attribution requirements, and known omissions.
2. Agree a downtown study area and the first small source to investigate. Verify
   whether loading areas are represented directly or only inferred from other
   infrastructure; never relabel unrelated data as verified loading zones.
3. Preserve each downloaded source unchanged in Bronze with retrieval time,
   version/date, source record keys, and a SHA-256 checksum for provenance.
4. Define column mapping, units, null handling, UUID assignment/deduplication,
   and transformations. Quarantine invalid/conflicting records with a reason;
   never silently discard or repair ambiguous evidence.
5. Transform a known source CRS to EPSG:4326. Do not guess a missing CRS or simply
   relabel coordinates. Use EPSG:26910 for local measurements, then export 4326.
6. Load validated records as unverified/private unless an approved review policy
   explicitly supports another state. Source authority is evidence, not permission
   to disclose all fields or a guarantee of current street conditions.

## Review a trial correction

Use the [LM-009 driver guide](field_trial.md) for a small private trial of
v0.2.0. Keep the scorecard and the key linking stop codes to buildings
separate. Use a private, unsynced location outside the repository. The
project workspace may sync to cloud storage. If no suitable storage is
available, use paper and keep it with the owner.

1. **Record the discrepancy.** Keep the first score. In a separate private
   log, record the stop code, door reference, observation time with Vancouver
   offset, source (direct sight or driver report), expected and observed
   behaviour, uncertainty and proposed change. Separate a confusing control
   from a misplaced pin. Leave an unconfirmed door or access rule unknown.
2. **Check privacy.** Take no photos and collect no access instructions,
   codes, personal details or client names for this trial. If someone offers
   an existing image, keep it out of the trial and flag it for the separate
   rights and privacy review below. Do not attach evidence to a PR or issue.
3. **Decide.** The owner compares the report with direct observation or
   independent confirmation. Log the review date, reviewer role, reason and
   outcome (accept, reject or revisit). For a conflict or weak evidence,
   leave the pin unchanged and assign a recheck. Track app issues separately.
4. **Retest.** For an accepted pin correction, back up the directory. Open
   the exact building or entrance, tap **Edit**, adjust the label or pin
   and **Save changes**. Reopen, search and check that the intended door
   changed and other doors stayed intact. Record the retest separately,
   including any failure, and save a fresh backup. Restore adds missing
   pins and cannot undo edits. Other browser copies need their own review.

The owner closes the trial after 3 to 5 distinct building attempts, a
privacy check and a decision or assigned follow-up for each problem.
Review the three sets of counts against the number of stops. Keep skipped
checks explicit. Ask which step cost the most effort and what was missing.
Only share anonymized totals and general feedback. After review, dispose of
unneeded private notes and the code key. The trial changes no canonical
records, verifies no access rights and authorizes no publication.

## Manual field observations

Record observation time (with original time-zone context), a source/evidence
reference, location/entrance geometry and its accuracy, visible sign wording,
operating hours, vehicle restrictions, measured or posted clearance with units,
access direction, and uncertainty. Mark unavailable information as unknown.
Separate what was observed from interpretation. Keep only necessary information.

Do not collect access codes, credentials, personal contact details, license plates,
faces, confidential building procedures, or unauthorized indoor photographs.
Store originals and notes locally under an appropriate private storage policy;
the repository's synced directory may be unsuitable for sensitive material.

Private dock entrances are Points at the observed entrance, not an assumed street
address centroid. Street extents may be LineStrings only when supported by evidence.
An observation should reference an existing candidate location; unmatched evidence
can wait in private Bronze notes until the location is reliably identified.

## Review and publication gate

- Reconcile contradictory and outdated evidence explicitly. A new unverified note
  cannot replace a verified location or rule automatically.
- Verify canonical facts, source traceability, geometry, units, and dates. Set the
  verification timestamp only after that review.
- Review disclosure separately. Confirm dataset permissions and required public
  attribution. Review every free-text public field for confidential/personal detail.
- For photographs, confirm rights, create a separate sanitized copy, remove EXIF
  and other identifying metadata, inspect visible content, and retain the original
  privately. Set rights/privacy flags only after completing those actions.
- Mark eligible records nonconfidential and approved; keep all raw observations
  internal. Approve parent buildings/locations before dependent public records.
- Run database validation. A future exporter must select only allowlisted candidate
  fields, preserve explicit unknowns, check actual photo files and source attribution,
  and review the final outputs before publishing.
- Record correction/withdrawal evidence and withdraw outdated records. A static
  release needs regeneration to remove previously published information.

LM-001 implements schema gates and tests only. The map edits browser drafts.
There is no field observation entry screen for the database, permission
evaluator, promotion service, public export command or photo-processing tool.
