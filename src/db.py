"""DuckDB setup and data loading from pybaseball."""

import duckdb
import pybaseball as pyb
import requests
import time
from datetime import datetime
from pathlib import Path

from .config import DB_PATH, DATA_DIR, DEFAULT_YEAR, WEATHER_API_BASE_URL
from .stadiums import STADIUMS, INDOOR_STADIUMS, RETRACTABLE_STADIUMS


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
    conn.execute("CREATE TABLE batting_stats AS SELECT * FROM batting_df").fetchall()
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
    conn.execute("CREATE TABLE pitching_stats AS SELECT * FROM pitching_df").fetchall()
    conn.unregister("pitching_df")

    count = conn.execute("SELECT COUNT(*) FROM pitching_stats").fetchone()[0]
    print(f"Loaded {count} pitching records")
    return count


def load_stadiums(conn: duckdb.DuckDBPyConnection) -> int:
    """Load stadium metadata into DuckDB.

    Returns the number of rows loaded.
    """
    if table_exists(conn, "stadiums"):
        count = conn.execute("SELECT COUNT(*) FROM stadiums").fetchone()[0]
        print(f"stadiums table already exists with {count} rows")
        return count

    print("Loading stadium metadata...")

    conn.execute("""
        CREATE TABLE stadiums (
            team_abbr VARCHAR PRIMARY KEY,
            team_name VARCHAR,
            stadium_name VARCHAR,
            city VARCHAR,
            latitude DOUBLE,
            longitude DOUBLE,
            timezone VARCHAR,
            roof_type VARCHAR
        )
    """).fetchall()

    for abbr, info in STADIUMS.items():
        conn.execute(
            """INSERT INTO stadiums VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            [
                abbr,
                info["team_name"],
                info["stadium_name"],
                info["city"],
                info["latitude"],
                info["longitude"],
                info["timezone"],
                info["roof_type"],
            ],
        ).fetchall()

    count = conn.execute("SELECT COUNT(*) FROM stadiums").fetchone()[0]
    print(f"Loaded {count} stadium records")
    return count


def fetch_weather_for_game(lat: float, lon: float, date: str) -> dict | None:
    """Fetch weather from Open-Meteo archive API for a specific date and location.

    Args:
        lat: Latitude of the stadium
        lon: Longitude of the stadium
        date: Date in YYYY-MM-DD format

    Returns:
        Dict with temperature_f, wind_speed_mph, precipitation_in or None on error
    """
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": date,
        "end_date": date,
        "daily": "temperature_2m_max,precipitation_sum,wind_speed_10m_max,wind_direction_10m_dominant",
        "temperature_unit": "fahrenheit",
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "timezone": "auto",
    }

    try:
        response = requests.get(WEATHER_API_BASE_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        daily = data.get("daily", {})
        if not daily:
            return None

        # Extract values (arrays with single element for single-day query)
        temp = daily.get("temperature_2m_max", [None])[0]
        precip = daily.get("precipitation_sum", [None])[0]
        wind = daily.get("wind_speed_10m_max", [None])[0]
        wind_dir = daily.get("wind_direction_10m_dominant", [None])[0]

        # Convert wind direction degrees to cardinal direction
        wind_direction = None
        if wind_dir is not None:
            directions = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
            idx = int((wind_dir + 22.5) / 45) % 8
            wind_direction = directions[idx]

        return {
            "temperature_f": temp,
            "wind_speed_mph": wind,
            "wind_direction": wind_direction,
            "precipitation_in": precip,
        }

    except Exception as e:
        print(f"  Warning: Failed to fetch weather for {date}: {e}")
        return None


def load_game_schedule(
    conn: duckdb.DuckDBPyConnection, year: int = DEFAULT_YEAR, fetch_weather: bool = True
) -> int:
    """Load game schedule with weather data into DuckDB.

    Args:
        conn: Database connection
        year: Season year
        fetch_weather: Whether to fetch weather data (slow, makes API calls)

    Returns the number of games loaded.
    """
    if table_exists(conn, "games"):
        count = conn.execute("SELECT COUNT(*) FROM games").fetchone()[0]
        print(f"games table already exists with {count} rows")
        return count

    print(f"Loading game schedule for {year}...")
    pyb.cache.enable()

    conn.execute("""
        CREATE TABLE games (
            game_id VARCHAR PRIMARY KEY,
            game_date DATE,
            day_of_week VARCHAR,
            home_team VARCHAR,
            away_team VARCHAR,
            day_night VARCHAR,
            temperature_f DOUBLE,
            wind_speed_mph DOUBLE,
            wind_direction VARCHAR,
            precipitation_in DOUBLE,
            is_outdoor BOOLEAN
        )
    """).fetchall()

    # Track unique games to avoid duplicates (each game appears for both teams)
    seen_games = set()
    games_loaded = 0
    weather_calls = 0

    # Fetch schedule for each team
    for team_abbr in STADIUMS.keys():
        try:
            schedule = pyb.schedule_and_record(year, team_abbr)
            if schedule is None or schedule.empty:
                print(f"  No schedule data for {team_abbr}")
                continue
        except Exception as e:
            print(f"  Failed to fetch schedule for {team_abbr}: {e}")
            continue

        for _, game in schedule.iterrows():
            # Create unique game ID from date and teams
            game_date = game.get("Date")
            if game_date is None:
                continue

            # Parse date - handle different formats
            if isinstance(game_date, str):
                # Format like "Monday, Apr 1"
                try:
                    game_date_parsed = datetime.strptime(f"{game_date}, {year}", "%A, %b %d, %Y")
                except ValueError:
                    try:
                        game_date_parsed = datetime.strptime(game_date, "%Y-%m-%d")
                    except ValueError:
                        continue
            else:
                game_date_parsed = game_date

            date_str = game_date_parsed.strftime("%Y-%m-%d")

            # Determine home/away
            opponent = game.get("Opp", "")
            if str(opponent).startswith("@"):
                # Away game - skip, we'll get it from home team's schedule
                continue
            else:
                home_team = team_abbr
                away_team = str(opponent).replace("@", "").strip()

            # Create game ID
            game_id = f"{date_str}_{home_team}_{away_team}"
            if game_id in seen_games:
                continue
            seen_games.add(game_id)

            # Get day of week
            day_of_week = game_date_parsed.strftime("%A")

            # Day/Night indicator
            day_night = game.get("D/N", "N")
            if day_night not in ("D", "N"):
                day_night = "N"  # Default to night

            # Determine if outdoor game
            is_outdoor = home_team not in INDOOR_STADIUMS
            # For retractable roofs, we assume closed in bad weather, but we'll still record weather
            # The analysis tools will filter as needed

            # Fetch weather for outdoor stadiums
            weather = None
            if fetch_weather and home_team in STADIUMS:
                stadium = STADIUMS[home_team]
                weather = fetch_weather_for_game(
                    stadium["latitude"], stadium["longitude"], date_str
                )
                weather_calls += 1

                # Rate limiting: be nice to the free API
                if weather_calls % 50 == 0:
                    print(f"  Fetched weather for {weather_calls} games...")
                    time.sleep(1)  # Brief pause every 50 requests

            # Insert game record
            conn.execute(
                """INSERT INTO games VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                [
                    game_id,
                    date_str,
                    day_of_week,
                    home_team,
                    away_team,
                    day_night,
                    weather["temperature_f"] if weather else None,
                    weather["wind_speed_mph"] if weather else None,
                    weather["wind_direction"] if weather else None,
                    weather["precipitation_in"] if weather else None,
                    is_outdoor,
                ],
            ).fetchall()
            games_loaded += 1

    count = conn.execute("SELECT COUNT(*) FROM games").fetchone()[0]
    print(f"Loaded {count} games with weather data")
    return count


def load_game_batting_stats(conn: duckdb.DuckDBPyConnection, year: int = DEFAULT_YEAR) -> int:
    """Load game-level batting stats into DuckDB.

    Returns the number of rows loaded.
    """
    if table_exists(conn, "game_batting"):
        count = conn.execute("SELECT COUNT(*) FROM game_batting").fetchone()[0]
        print(f"game_batting table already exists with {count} rows")
        return count

    print(f"Loading game-level batting stats for {year}...")
    pyb.cache.enable()

    conn.execute("""
        CREATE TABLE game_batting (
            game_id VARCHAR,
            team VARCHAR,
            game_date DATE,
            player_name VARCHAR,
            AB INTEGER,
            R INTEGER,
            H INTEGER,
            RBI INTEGER,
            BB INTEGER,
            SO INTEGER,
            HR INTEGER,
            SB INTEGER,
            AVG DOUBLE,
            OBP DOUBLE,
            SLG DOUBLE,
            PRIMARY KEY (game_id, team, player_name)
        )
    """).fetchall()

    total_rows = 0

    # Load game logs for each team
    for team_abbr in STADIUMS.keys():
        try:
            game_logs = pyb.team_game_logs(year, team_abbr, "batting")
            if game_logs is None or game_logs.empty:
                continue
        except Exception as e:
            print(f"  Failed to fetch batting logs for {team_abbr}: {e}")
            continue

        # team_game_logs returns team totals per game, not individual player stats
        # We need to process this differently
        for _, log in game_logs.iterrows():
            game_date = log.get("Date")
            if game_date is None:
                continue

            # Parse date
            if isinstance(game_date, str):
                try:
                    date_obj = datetime.strptime(game_date, "%Y-%m-%d")
                except ValueError:
                    continue
            else:
                date_obj = game_date

            date_str = date_obj.strftime("%Y-%m-%d")

            # Determine opponent and home/away from the log
            opp = str(log.get("Opp", ""))
            if opp.startswith("@"):
                away_team = team_abbr
                home_team = opp.replace("@", "").strip()
            else:
                home_team = team_abbr
                away_team = opp.strip()

            game_id = f"{date_str}_{home_team}_{away_team}"

            # Insert team-level batting stats (using "Team" as player_name for team totals)
            conn.execute(
                """INSERT OR IGNORE INTO game_batting VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                [
                    game_id,
                    team_abbr,
                    date_str,
                    "Team",  # Team totals
                    int(log.get("AB", 0)) if log.get("AB") else 0,
                    int(log.get("R", 0)) if log.get("R") else 0,
                    int(log.get("H", 0)) if log.get("H") else 0,
                    int(log.get("RBI", 0)) if log.get("RBI") else 0,
                    int(log.get("BB", 0)) if log.get("BB") else 0,
                    int(log.get("SO", 0)) if log.get("SO") else 0,
                    int(log.get("HR", 0)) if log.get("HR") else 0,
                    int(log.get("SB", 0)) if log.get("SB") else 0,
                    float(log.get("BA", 0)) if log.get("BA") else None,
                    float(log.get("OBP", 0)) if log.get("OBP") else None,
                    float(log.get("SLG", 0)) if log.get("SLG") else None,
                ],
            ).fetchall()
            total_rows += 1

    count = conn.execute("SELECT COUNT(*) FROM game_batting").fetchone()[0]
    print(f"Loaded {count} game batting records")
    return count


def load_game_pitching_stats(conn: duckdb.DuckDBPyConnection, year: int = DEFAULT_YEAR) -> int:
    """Load game-level pitching stats into DuckDB.

    Returns the number of rows loaded.
    """
    if table_exists(conn, "game_pitching"):
        count = conn.execute("SELECT COUNT(*) FROM game_pitching").fetchone()[0]
        print(f"game_pitching table already exists with {count} rows")
        return count

    print(f"Loading game-level pitching stats for {year}...")
    pyb.cache.enable()

    conn.execute("""
        CREATE TABLE game_pitching (
            game_id VARCHAR,
            team VARCHAR,
            game_date DATE,
            player_name VARCHAR,
            IP DOUBLE,
            H INTEGER,
            R INTEGER,
            ER INTEGER,
            BB INTEGER,
            SO INTEGER,
            HR INTEGER,
            ERA DOUBLE,
            PRIMARY KEY (game_id, team, player_name)
        )
    """).fetchall()

    total_rows = 0

    # Load game logs for each team
    for team_abbr in STADIUMS.keys():
        try:
            game_logs = pyb.team_game_logs(year, team_abbr, "pitching")
            if game_logs is None or game_logs.empty:
                continue
        except Exception as e:
            print(f"  Failed to fetch pitching logs for {team_abbr}: {e}")
            continue

        for _, log in game_logs.iterrows():
            game_date = log.get("Date")
            if game_date is None:
                continue

            # Parse date
            if isinstance(game_date, str):
                try:
                    date_obj = datetime.strptime(game_date, "%Y-%m-%d")
                except ValueError:
                    continue
            else:
                date_obj = game_date

            date_str = date_obj.strftime("%Y-%m-%d")

            # Determine opponent and home/away
            opp = str(log.get("Opp", ""))
            if opp.startswith("@"):
                away_team = team_abbr
                home_team = opp.replace("@", "").strip()
            else:
                home_team = team_abbr
                away_team = opp.strip()

            game_id = f"{date_str}_{home_team}_{away_team}"

            # Insert team-level pitching stats
            conn.execute(
                """INSERT OR IGNORE INTO game_pitching VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                [
                    game_id,
                    team_abbr,
                    date_str,
                    "Team",  # Team totals
                    float(log.get("IP", 0)) if log.get("IP") else 0,
                    int(log.get("H", 0)) if log.get("H") else 0,
                    int(log.get("R", 0)) if log.get("R") else 0,
                    int(log.get("ER", 0)) if log.get("ER") else 0,
                    int(log.get("BB", 0)) if log.get("BB") else 0,
                    int(log.get("SO", 0)) if log.get("SO") else 0,
                    int(log.get("HR", 0)) if log.get("HR") else 0,
                    float(log.get("ERA", 0)) if log.get("ERA") else None,
                ],
            ).fetchall()
            total_rows += 1

    count = conn.execute("SELECT COUNT(*) FROM game_pitching").fetchone()[0]
    print(f"Loaded {count} game pitching records")
    return count


def initialize_database(
    year: int = DEFAULT_YEAR, include_weather: bool = True
) -> duckdb.DuckDBPyConnection:
    """Initialize the database with all required tables.

    This is idempotent - will skip tables that already exist.

    Args:
        year: Season year to load
        include_weather: Whether to load game schedule and weather data (slower)
    """
    conn = get_connection()

    print(f"Initializing database for {year} season...")
    print("-" * 40)

    # Core stats tables
    load_batting_stats(conn, year)
    load_pitching_stats(conn, year)

    # Stadium and game-level data for weather/schedule analysis
    load_stadiums(conn)

    if include_weather:
        print("\nLoading game-level data (this may take a few minutes)...")
        load_game_schedule(conn, year, fetch_weather=True)
        load_game_batting_stats(conn, year)
        load_game_pitching_stats(conn, year)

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
