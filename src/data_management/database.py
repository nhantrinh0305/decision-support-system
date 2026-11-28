from contextlib import closing
from pathlib import Path
import sqlite3

PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]
DEFAULT_SCHEMA_PATH: Path = PROJECT_ROOT / "data" / "schema" / "schema.sql"
DEFAULT_RAW_DATA_DIR: Path = PROJECT_ROOT / "data" / "raw"
DEFAULT_DB_PATH: Path = PROJECT_ROOT / "data" / "processed" / "supplier_dss.db"


def get_connection(db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON;")
    return connection


def initialize_database(
    db_path: Path = DEFAULT_DB_PATH,
    schema_path: Path = DEFAULT_SCHEMA_PATH,
    reset: bool = False,
) -> Path:
    if not schema_path.exists():
        raise FileNotFoundError(f"Schema file not found: {schema_path}")
    if reset and db_path.exists():
        db_path.unlink()
    schema_sql = schema_path.read_text(encoding="utf-8")
    with closing(get_connection(db_path)) as connection:
        connection.executescript(schema_sql)
        connection.commit()
    return db_path
