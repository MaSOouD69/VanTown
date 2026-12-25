"""Small SQLite lifecycle helpers; no server, ORM, or implicit migrations."""

from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path
import sqlite3


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "data" / "silver" / "loadmap.sqlite3"
SCHEMA_PATH = Path(__file__).with_name("schema.sql")
SCHEMA_VERSION = 1
TABLES = ("buildings", "loading_locations", "loading_rules", "observations", "photos")


def check_runtime() -> None:
    if sqlite3.sqlite_version_info < (3, 38, 0):
        raise RuntimeError("SQLite 3.38+ with JSON support is required.")


@contextmanager
def connect_database(
    path: Path, *, readonly: bool = False, create: bool = False
) -> Iterator[sqlite3.Connection]:
    """Always enforce foreign keys, close connections, and avoid implicit creation."""
    check_runtime()
    mode = "ro" if readonly else ("rwc" if create else "rw")
    connection = sqlite3.connect(f"{Path(path).resolve().as_uri()}?mode={mode}", uri=True)
    try:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        if connection.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
            raise RuntimeError("Foreign key enforcement could not be enabled.")
        connection.execute("SELECT json_valid('{}')")
        yield connection
        if not readonly:
            connection.commit()
    except BaseException:
        connection.rollback()
        raise
    finally:
        connection.close()


def schema_objects(connection: sqlite3.Connection) -> dict[tuple[str, str], str]:
    return {
        (row["type"], row["name"]): row["sql"]
        for row in connection.execute(
            "SELECT type, name, sql FROM sqlite_schema WHERE name NOT GLOB 'sqlite_*'"
        )
    }


def expected_schema() -> dict[tuple[str, str], str]:
    """Build the canonical object definitions in memory, never in the user's DB."""
    with closing(sqlite3.connect(":memory:")) as reference:
        reference.row_factory = sqlite3.Row
        reference.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        result = schema_objects(reference)
    return result


def execute_schema(connection: sqlite3.Connection) -> None:
    """Execute complete SQL statements without executescript's implicit commit."""
    statement = ""
    for line in SCHEMA_PATH.read_text(encoding="utf-8").splitlines(keepends=True):
        statement += line
        if sqlite3.complete_statement(statement):
            connection.execute(statement)
            statement = ""
    if statement.strip():
        raise RuntimeError("Schema contains an incomplete SQL statement.")


def initialize_database(path: Path = DEFAULT_DB) -> bool:
    """Create v1 atomically; return False for an existing matching schema.

    Never reset, repair, or migrate an existing database. A version or schema
    mismatch is an error requiring an explicit future migration task.
    """
    path = Path(path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    with connect_database(path, create=True) as connection:
        connection.execute("BEGIN IMMEDIATE")
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        objects = schema_objects(connection)
        if version == SCHEMA_VERSION and objects == expected_schema():
            return False
        if version != 0 or objects:
            raise ValueError("Existing database has an unsupported version or schema; left unchanged.")
        execute_schema(connection)
    return True
