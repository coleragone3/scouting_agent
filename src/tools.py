"""Tool definitions and implementations for the scouting agent."""

import json
import re
from typing import Any

import duckdb

from .db import get_connection


# Tool schemas for OpenAI API
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "fetch_player_stats",
            "description": "Get batting or pitching stats for a player by name. Returns season totals for 2024.",
            "parameters": {
                "type": "object",
                "properties": {
                    "player_name": {
                        "type": "string",
                        "description": "Full player name (e.g., 'Shohei Ohtani', 'Aaron Judge')"
                    },
                    "stat_type": {
                        "type": "string",
                        "enum": ["batting", "pitching"],
                        "description": "Type of stats to retrieve"
                    }
                },
                "required": ["player_name", "stat_type"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "run_sql",
            "description": """Run a read-only SQL query against the baseball stats database.
Available tables:
- batting_stats: Season batting totals (Name, Team, G, AB, PA, H, HR, R, RBI, SB, BB, SO, AVG, OBP, SLG, OPS, WAR, etc.)
- pitching_stats: Season pitching totals (Name, Team, W, L, ERA, G, GS, IP, H, R, ER, HR, BB, SO, WHIP, WAR, etc.)
- stadiums: Stadium metadata (team_abbr, team_name, stadium_name, city, latitude, longitude, timezone, roof_type)
- games: Game schedule with weather (game_id, game_date, day_of_week, home_team, away_team, day_night, temperature_f, wind_speed_mph, wind_direction, precipitation_in, is_outdoor)
- game_batting: Team batting by game (game_id, team, game_date, player_name, AB, R, H, RBI, BB, SO, HR, SB, AVG, OBP, SLG)
- game_pitching: Team pitching by game (game_id, team, game_date, player_name, IP, H, R, ER, BB, SO, HR, ERA)

Use this for leaderboards, filtering, aggregations, or any complex queries.""",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "SQL SELECT query to execute"
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "compare_players",
            "description": "Compare two players side-by-side on specified metrics for 2024.",
            "parameters": {
                "type": "object",
                "properties": {
                    "player1": {
                        "type": "string",
                        "description": "Full name of first player"
                    },
                    "player2": {
                        "type": "string",
                        "description": "Full name of second player"
                    },
                    "stat_type": {
                        "type": "string",
                        "enum": ["batting", "pitching"],
                        "description": "Type of stats to compare"
                    },
                    "metrics": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of stat columns to compare (e.g., ['AVG', 'HR', 'RBI', 'WAR'])"
                    }
                },
                "required": ["player1", "player2", "stat_type", "metrics"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_weather_performance",
            "description": "Analyze team batting or pitching performance by weather conditions. Returns stats split by temperature ranges, precipitation, or wind. Only includes outdoor stadium games.",
            "parameters": {
                "type": "object",
                "properties": {
                    "team": {
                        "type": "string",
                        "description": "Team abbreviation (e.g., 'NYY', 'LAD', 'BOS')"
                    },
                    "stat_type": {
                        "type": "string",
                        "enum": ["batting", "pitching"],
                        "description": "Type of stats to analyze"
                    },
                    "condition": {
                        "type": "string",
                        "enum": ["cold", "hot", "rainy", "windy", "all"],
                        "description": "Weather condition to filter by: cold (<50F), hot (>80F), rainy (precipitation>0), windy (>15mph), or all (show all conditions)"
                    }
                },
                "required": ["team", "stat_type", "condition"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_schedule_performance",
            "description": "Analyze team batting or pitching performance by schedule factors like day/night games, day of week, home/away, or opponent timezone.",
            "parameters": {
                "type": "object",
                "properties": {
                    "team": {
                        "type": "string",
                        "description": "Team abbreviation (e.g., 'NYY', 'LAD', 'BOS')"
                    },
                    "stat_type": {
                        "type": "string",
                        "enum": ["batting", "pitching"],
                        "description": "Type of stats to analyze"
                    },
                    "factor": {
                        "type": "string",
                        "enum": ["day_of_week", "day_night", "home_away", "timezone"],
                        "description": "Schedule factor to analyze: day_of_week, day_night (D/N games), home_away, or timezone (opponent timezone region)"
                    }
                },
                "required": ["team", "stat_type", "factor"]
            }
        }
    }
]


# Dangerous SQL patterns to block
DANGEROUS_PATTERNS = [
    r'\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|TRUNCATE|REPLACE)\b',
    r'\b(ATTACH|DETACH)\b',
    r'--',  # SQL comments
    r';.*;',  # Multiple statements
]


def validate_sql(query: str) -> tuple[bool, str]:
    """Validate that a SQL query is safe to execute.

    Returns (is_valid, error_message).
    """
    query_upper = query.upper().strip()

    # Must start with SELECT
    if not query_upper.startswith("SELECT"):
        return False, "Only SELECT queries are allowed"

    # Check for dangerous patterns
    for pattern in DANGEROUS_PATTERNS:
        if re.search(pattern, query_upper, re.IGNORECASE):
            return False, f"Query contains forbidden pattern"

    return True, ""


def fetch_player_stats(player_name: str, stat_type: str) -> str:
    """Fetch stats for a specific player.

    Args:
        player_name: Full player name
        stat_type: 'batting' or 'pitching'

    Returns:
        JSON string with player stats or error message
    """
    table = "batting_stats" if stat_type == "batting" else "pitching_stats"

    conn = get_connection()
    try:
        # Use ILIKE for case-insensitive matching
        result = conn.execute(
            f"SELECT * FROM {table} WHERE Name ILIKE ?",
            [f"%{player_name}%"]
        ).fetchdf()

        if result.empty:
            return json.dumps({
                "error": f"Player '{player_name}' not found in {stat_type} stats for 2024"
            })

        # If multiple matches, try exact match first
        if len(result) > 1:
            exact_match = result[result["Name"].str.lower() == player_name.lower()]
            if not exact_match.empty:
                result = exact_match

        # Convert to dict for JSON serialization
        player_data = result.iloc[0].to_dict()

        # Clean up NaN values
        for key, value in player_data.items():
            if isinstance(value, float) and (value != value):  # NaN check
                player_data[key] = None

        return json.dumps(player_data, default=str)

    except Exception as e:
        return json.dumps({"error": str(e)})
    finally:
        conn.close()


def run_sql(query: str) -> str:
    """Execute a read-only SQL query.

    Args:
        query: SQL SELECT query

    Returns:
        JSON string with query results or error message
    """
    # Validate query
    is_valid, error_msg = validate_sql(query)
    if not is_valid:
        return json.dumps({"error": error_msg})

    conn = get_connection()
    try:
        result = conn.execute(query).fetchdf()

        # Limit results to prevent huge responses
        if len(result) > 50:
            result = result.head(50)
            truncated = True
        else:
            truncated = False

        # Convert to list of dicts
        records = result.to_dict(orient="records")

        # Clean up NaN values
        for record in records:
            for key, value in record.items():
                if isinstance(value, float) and (value != value):
                    record[key] = None

        response = {
            "data": records,
            "row_count": len(records)
        }
        if truncated:
            response["note"] = "Results truncated to 50 rows"

        return json.dumps(response, default=str)

    except duckdb.Error as e:
        return json.dumps({"error": f"SQL error: {str(e)}"})
    except Exception as e:
        return json.dumps({"error": str(e)})
    finally:
        conn.close()


def compare_players(player1: str, player2: str, stat_type: str, metrics: list[str]) -> str:
    """Compare two players on specified metrics.

    Args:
        player1: First player name
        player2: Second player name
        stat_type: 'batting' or 'pitching'
        metrics: List of stat columns to compare

    Returns:
        JSON string with comparison data or error message
    """
    table = "batting_stats" if stat_type == "batting" else "pitching_stats"

    conn = get_connection()
    try:
        # Get available columns
        columns = conn.execute(f"SELECT * FROM {table} LIMIT 0").description
        available_cols = {col[0] for col in columns}

        # Validate metrics
        invalid_metrics = [m for m in metrics if m not in available_cols]
        if invalid_metrics:
            return json.dumps({
                "error": f"Invalid metrics: {invalid_metrics}. Available columns include: Name, Team, {', '.join(list(available_cols)[:10])}..."
            })

        # Build query with Name + requested metrics
        cols = ["Name"] + metrics
        col_str = ", ".join(f'"{c}"' for c in cols)

        # Fetch both players
        result = conn.execute(
            f"SELECT {col_str} FROM {table} WHERE Name ILIKE ? OR Name ILIKE ?",
            [f"%{player1}%", f"%{player2}%"]
        ).fetchdf()

        if result.empty:
            return json.dumps({
                "error": f"Neither '{player1}' nor '{player2}' found in {stat_type} stats"
            })

        # Try to find exact matches
        p1_data = result[result["Name"].str.lower().str.contains(player1.lower())]
        p2_data = result[result["Name"].str.lower().str.contains(player2.lower())]

        comparison = {
            "player1": None,
            "player2": None,
            "metrics_compared": metrics
        }

        if not p1_data.empty:
            p1_dict = p1_data.iloc[0].to_dict()
            for key, value in p1_dict.items():
                if isinstance(value, float) and (value != value):
                    p1_dict[key] = None
            comparison["player1"] = p1_dict
        else:
            comparison["player1_error"] = f"Player '{player1}' not found"

        if not p2_data.empty:
            p2_dict = p2_data.iloc[0].to_dict()
            for key, value in p2_dict.items():
                if isinstance(value, float) and (value != value):
                    p2_dict[key] = None
            comparison["player2"] = p2_dict
        else:
            comparison["player2_error"] = f"Player '{player2}' not found"

        return json.dumps(comparison, default=str)

    except Exception as e:
        return json.dumps({"error": str(e)})
    finally:
        conn.close()


def analyze_weather_performance(team: str, stat_type: str, condition: str) -> str:
    """Analyze team performance by weather conditions.

    Args:
        team: Team abbreviation (e.g., 'NYY', 'LAD')
        stat_type: 'batting' or 'pitching'
        condition: 'cold', 'hot', 'rainy', 'windy', or 'all'

    Returns:
        JSON string with performance breakdown by weather
    """
    conn = get_connection()
    try:
        # Build condition filter
        if condition == "cold":
            weather_filter = "g.temperature_f < 50"
            condition_label = "Cold (<50°F)"
        elif condition == "hot":
            weather_filter = "g.temperature_f > 80"
            condition_label = "Hot (>80°F)"
        elif condition == "rainy":
            weather_filter = "g.precipitation_in > 0"
            condition_label = "Rainy"
        elif condition == "windy":
            weather_filter = "g.wind_speed_mph > 15"
            condition_label = "Windy (>15 mph)"
        else:
            # 'all' - show breakdown by temperature buckets
            weather_filter = "1=1"
            condition_label = "All Conditions"

        # Always filter to outdoor games only
        base_filter = "g.is_outdoor = true AND g.temperature_f IS NOT NULL"

        if stat_type == "batting":
            query = f"""
                SELECT
                    CASE
                        WHEN g.temperature_f < 50 THEN 'Cold (<50°F)'
                        WHEN g.temperature_f >= 50 AND g.temperature_f <= 80 THEN 'Moderate (50-80°F)'
                        WHEN g.temperature_f > 80 THEN 'Hot (>80°F)'
                    END as temp_range,
                    COUNT(*) as games,
                    SUM(gb.AB) as total_AB,
                    SUM(gb.H) as total_H,
                    SUM(gb.HR) as total_HR,
                    SUM(gb.RBI) as total_RBI,
                    ROUND(SUM(gb.H) * 1.0 / NULLIF(SUM(gb.AB), 0), 3) as team_avg,
                    ROUND(SUM(gb.R) * 1.0 / COUNT(*), 2) as runs_per_game
                FROM game_batting gb
                JOIN games g ON gb.game_id = g.game_id
                WHERE gb.team = ? AND {base_filter}
                {"AND " + weather_filter if condition != "all" else ""}
                GROUP BY temp_range
                ORDER BY games DESC
            """
        else:
            query = f"""
                SELECT
                    CASE
                        WHEN g.temperature_f < 50 THEN 'Cold (<50°F)'
                        WHEN g.temperature_f >= 50 AND g.temperature_f <= 80 THEN 'Moderate (50-80°F)'
                        WHEN g.temperature_f > 80 THEN 'Hot (>80°F)'
                    END as temp_range,
                    COUNT(*) as games,
                    ROUND(SUM(gp.IP), 1) as total_IP,
                    SUM(gp.SO) as total_K,
                    SUM(gp.BB) as total_BB,
                    SUM(gp.ER) as total_ER,
                    ROUND(SUM(gp.ER) * 9.0 / NULLIF(SUM(gp.IP), 0), 2) as team_ERA,
                    ROUND(SUM(gp.SO) * 1.0 / COUNT(*), 2) as k_per_game
                FROM game_pitching gp
                JOIN games g ON gp.game_id = g.game_id
                WHERE gp.team = ? AND {base_filter}
                {"AND " + weather_filter if condition != "all" else ""}
                GROUP BY temp_range
                ORDER BY games DESC
            """

        result = conn.execute(query, [team]).fetchdf()

        if result.empty:
            return json.dumps({
                "error": f"No games found for {team} with condition '{condition}'. Make sure the team abbreviation is correct (e.g., NYY, LAD, BOS)."
            })

        records = result.to_dict(orient="records")

        # Clean up NaN values
        for record in records:
            for key, value in record.items():
                if isinstance(value, float) and (value != value):
                    record[key] = None

        return json.dumps({
            "team": team,
            "stat_type": stat_type,
            "condition": condition_label,
            "data": records
        }, default=str)

    except Exception as e:
        return json.dumps({"error": str(e)})
    finally:
        conn.close()


def analyze_schedule_performance(team: str, stat_type: str, factor: str) -> str:
    """Analyze team performance by schedule factors.

    Args:
        team: Team abbreviation (e.g., 'NYY', 'LAD')
        stat_type: 'batting' or 'pitching'
        factor: 'day_of_week', 'day_night', 'home_away', or 'timezone'

    Returns:
        JSON string with performance breakdown by schedule factor
    """
    conn = get_connection()
    try:
        # Determine grouping column
        if factor == "day_of_week":
            group_col = "g.day_of_week"
            group_alias = "day"
        elif factor == "day_night":
            group_col = "g.day_night"
            group_alias = "time"
        elif factor == "home_away":
            group_col = "CASE WHEN g.home_team = ? THEN 'Home' ELSE 'Away' END"
            group_alias = "location"
        elif factor == "timezone":
            group_col = """
                CASE
                    WHEN s.timezone IN ('America/New_York', 'America/Toronto', 'America/Detroit') THEN 'East'
                    WHEN s.timezone = 'America/Chicago' THEN 'Central'
                    WHEN s.timezone IN ('America/Denver', 'America/Phoenix') THEN 'Mountain'
                    WHEN s.timezone = 'America/Los_Angeles' THEN 'West'
                    ELSE 'Unknown'
                END
            """
            group_alias = "opponent_timezone"
        else:
            return json.dumps({"error": f"Unknown factor: {factor}"})

        # For home_away, we need an extra parameter
        params = [team]
        if factor == "home_away":
            params = [team, team]  # One for the CASE, one for the WHERE

        if stat_type == "batting":
            if factor == "timezone":
                # For timezone, we look at opponent's stadium timezone
                query = f"""
                    SELECT
                        {group_col} as {group_alias},
                        COUNT(*) as games,
                        SUM(gb.AB) as total_AB,
                        SUM(gb.H) as total_H,
                        SUM(gb.HR) as total_HR,
                        ROUND(SUM(gb.H) * 1.0 / NULLIF(SUM(gb.AB), 0), 3) as team_avg,
                        ROUND(SUM(gb.R) * 1.0 / COUNT(*), 2) as runs_per_game
                    FROM game_batting gb
                    JOIN games g ON gb.game_id = g.game_id
                    JOIN stadiums s ON (
                        CASE WHEN g.home_team = gb.team THEN g.away_team ELSE g.home_team END
                    ) = s.team_abbr
                    WHERE gb.team = ?
                    GROUP BY {group_alias}
                    ORDER BY games DESC
                """
            else:
                query = f"""
                    SELECT
                        {group_col} as {group_alias},
                        COUNT(*) as games,
                        SUM(gb.AB) as total_AB,
                        SUM(gb.H) as total_H,
                        SUM(gb.HR) as total_HR,
                        ROUND(SUM(gb.H) * 1.0 / NULLIF(SUM(gb.AB), 0), 3) as team_avg,
                        ROUND(SUM(gb.R) * 1.0 / COUNT(*), 2) as runs_per_game
                    FROM game_batting gb
                    JOIN games g ON gb.game_id = g.game_id
                    WHERE gb.team = ?
                    GROUP BY {group_alias}
                    ORDER BY games DESC
                """
        else:
            if factor == "timezone":
                query = f"""
                    SELECT
                        {group_col} as {group_alias},
                        COUNT(*) as games,
                        ROUND(SUM(gp.IP), 1) as total_IP,
                        SUM(gp.SO) as total_K,
                        SUM(gp.ER) as total_ER,
                        ROUND(SUM(gp.ER) * 9.0 / NULLIF(SUM(gp.IP), 0), 2) as team_ERA,
                        ROUND(SUM(gp.SO) * 1.0 / COUNT(*), 2) as k_per_game
                    FROM game_pitching gp
                    JOIN games g ON gp.game_id = g.game_id
                    JOIN stadiums s ON (
                        CASE WHEN g.home_team = gp.team THEN g.away_team ELSE g.home_team END
                    ) = s.team_abbr
                    WHERE gp.team = ?
                    GROUP BY {group_alias}
                    ORDER BY games DESC
                """
            else:
                query = f"""
                    SELECT
                        {group_col} as {group_alias},
                        COUNT(*) as games,
                        ROUND(SUM(gp.IP), 1) as total_IP,
                        SUM(gp.SO) as total_K,
                        SUM(gp.ER) as total_ER,
                        ROUND(SUM(gp.ER) * 9.0 / NULLIF(SUM(gp.IP), 0), 2) as team_ERA,
                        ROUND(SUM(gp.SO) * 1.0 / COUNT(*), 2) as k_per_game
                    FROM game_pitching gp
                    JOIN games g ON gp.game_id = g.game_id
                    WHERE gp.team = ?
                    GROUP BY {group_alias}
                    ORDER BY games DESC
                """

        result = conn.execute(query, params).fetchdf()

        if result.empty:
            return json.dumps({
                "error": f"No games found for {team}. Make sure the team abbreviation is correct (e.g., NYY, LAD, BOS)."
            })

        records = result.to_dict(orient="records")

        # Clean up NaN values
        for record in records:
            for key, value in record.items():
                if isinstance(value, float) and (value != value):
                    record[key] = None

        return json.dumps({
            "team": team,
            "stat_type": stat_type,
            "factor": factor,
            "data": records
        }, default=str)

    except Exception as e:
        return json.dumps({"error": str(e)})
    finally:
        conn.close()


def execute_tool(name: str, arguments: str) -> str:
    """Execute a tool by name with the given arguments.

    Args:
        name: Tool name
        arguments: JSON string of arguments

    Returns:
        Tool result as a string
    """
    try:
        args = json.loads(arguments)
    except json.JSONDecodeError as e:
        return json.dumps({"error": f"Invalid arguments: {str(e)}"})

    if name == "fetch_player_stats":
        return fetch_player_stats(
            player_name=args.get("player_name", ""),
            stat_type=args.get("stat_type", "batting")
        )
    elif name == "run_sql":
        return run_sql(query=args.get("query", ""))
    elif name == "compare_players":
        return compare_players(
            player1=args.get("player1", ""),
            player2=args.get("player2", ""),
            stat_type=args.get("stat_type", "batting"),
            metrics=args.get("metrics", [])
        )
    elif name == "analyze_weather_performance":
        return analyze_weather_performance(
            team=args.get("team", ""),
            stat_type=args.get("stat_type", "batting"),
            condition=args.get("condition", "all")
        )
    elif name == "analyze_schedule_performance":
        return analyze_schedule_performance(
            team=args.get("team", ""),
            stat_type=args.get("stat_type", "batting"),
            factor=args.get("factor", "day_night")
        )
    else:
        return json.dumps({"error": f"Unknown tool: {name}"})
