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

## Manual field observations (future collection task)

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

LM-001 implements schema gates and tests only. No permission evaluator, data-entry
UI, promotion service, export command, or photo-processing tool exists yet.
