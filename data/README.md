# Local data workspace

Only these directory instructions are tracked. All data files are ignored,
including generated public candidates. Do not force-add them to Git.

| Directory | Purpose |
| --- | --- |
| `bronze/` | Unmodified source files and acquisition metadata |
| `silver/` | Validated working data and `loadmap.sqlite3` |
| `gold/` | Future approved public GeoJSON/JSON candidates |
| `private/` | Field observations, original photos, access details, review evidence |

LM-003 captured a [local Bronze sample](bronze/README.md) of five City meter
records. They have not been imported into SQLite or approved for publication.
The separate [LM-014 review](../docs/loading_inventory.md) keeps its original
City responses in `bronze/lm-014/` and offline review files in `silver/lm-014/`.
Keep both folders out of Git, the app build and Pages.

These folders are not encryption or access controls. Use appropriate local
permissions and backups. A synced workspace may sync ignored files too; review
the storage location before collecting private data. Do not put credentials here.
