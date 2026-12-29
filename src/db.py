"""DuckDB setup and data loading from pybaseball."""

import duckdb
import pybaseball as pyb
from pathlib import Path

from .config import DB_PATH, DATA_DIR, DEFAULT_YEAR


def get_connection() -> duckdb.DuckDBPyConnection:
    """Get a connection to the DuckDB database."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(DB_PATH))


def table_exists(conn: duckdb.DuckDBPyConnection, table_name: str) -> bool:
    """Check if a table exists in the database."""
    result = conn.execute(
        "SELECT COUNT(*) FROM information_schema.tables WHERE table_name = ?",
        [table_name]
    ).fetchone()
    return result[0] > 0


def load_batting_stats(conn: duckdb.DuckDBPyConnection, year: int = DEFAULT_YEAR) -> int:
    """Load batting stats from pybaseball into DuckDB.

    Returns the number of rows loaded.
    """
    if table_exists(conn, "batting_stats"):
        count = conn.execute("SELECT COUNT(*) FROM batting_stats").fetchone()[0]
        print(f"batting_stats table already exists with {count} rows")
        return count

    print(f"Fetching batting stats for {year}...")
    # Enable cache to speed up repeated calls
    pyb.cache.enable()

    df = pyb.batting_stats(year)

    # Register the DataFrame and create the table
    conn.register("batting_df", df)
    conn.execute("CREATE TABLE batting_stats AS SELECT * FROM batting_df")
    conn.unregister("batting_df")

    count = conn.execute("SELECT COUNT(*) FROM batting_stats").fetchone()[0]
    print(f"Loaded {count} batting records")
    return count


def load_pitching_stats(conn: duckdb.DuckDBPyConnection, year: int = DEFAULT_YEAR) -> int:
    """Load pitching stats from pybaseball into DuckDB.

    Returns the number of rows loaded.
    """
    if table_exists(conn, "pitching_stats"):
        count = conn.execute("SELECT COUNT(*) FROM pitching_stats").fetchone()[0]
        print(f"pitching_stats table already exists with {count} rows")
        return count

    print(f"Fetching pitching stats for {year}...")
    pyb.cache.enable()

    df = pyb.pitching_stats(year)

    conn.register("pitching_df", df)
    conn.execute("CREATE TABLE pitching_stats AS SELECT * FROM pitching_df")
    conn.unregister("pitching_df")

    count = conn.execute("SELECT COUNT(*) FROM pitching_stats").fetchone()[0]
    print(f"Loaded {count} pitching records")
    return count


def initialize_database(year: int = DEFAULT_YEAR) -> duckdb.DuckDBPyConnection:
    """Initialize the database with all required tables.

    This is idempotent - will skip tables that already exist.
    """
    conn = get_connection()

    print(f"Initializing database for {year} season...")
    print("-" * 40)

    load_batting_stats(conn, year)
    load_pitching_stats(conn, year)

    print("-" * 40)
    print("Database initialization complete!")

    return conn


def get_table_schema(conn: duckdb.DuckDBPyConnection, table_name: str) -> str:
    """Get the schema (column names and types) for a table."""
    result = conn.execute(f"DESCRIBE {table_name}").fetchall()
    schema_lines = [f"  {row[0]}: {row[1]}" for row in result]
    return f"Table: {table_name}\n" + "\n".join(schema_lines)


def get_all_schemas(conn: duckdb.DuckDBPyConnection) -> str:
    """Get schemas for all tables in the database."""
    tables = conn.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main'"
    ).fetchall()

    schemas = []
    for (table_name,) in tables:
        schemas.append(get_table_schema(conn, table_name))

    return "\n\n".join(schemas)


if __name__ == "__main__":
    # Test database initialization
    conn = initialize_database()
    print("\nDatabase schemas:")
    print(get_all_schemas(conn))
    conn.close()
