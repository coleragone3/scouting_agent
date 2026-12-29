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
- batting_stats: Contains batting statistics (Name, Team, G, AB, PA, H, HR, R, RBI, SB, BB, SO, AVG, OBP, SLG, OPS, WAR, etc.)
- pitching_stats: Contains pitching statistics (Name, Team, W, L, ERA, G, GS, IP, H, R, ER, HR, BB, SO, WHIP, WAR, etc.)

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
    else:
        return json.dumps({"error": f"Unknown tool: {name}"})
