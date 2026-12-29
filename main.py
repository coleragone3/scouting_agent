#!/usr/bin/env python3
"""CLI entry point for the baseball scouting agent."""

import argparse
import sys

from src.db import initialize_database, get_connection
from src.agent import run_agent


def main():
    parser = argparse.ArgumentParser(
        description="Baseball Scouting Agent - Ask questions about MLB players and stats"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Show tool calls and intermediate results"
    )
    parser.add_argument(
        "--init-only",
        action="store_true",
        help="Only initialize the database, then exit"
    )
    parser.add_argument(
        "query",
        nargs="?",
        help="Single query to run (if not provided, enters interactive mode)"
    )

    args = parser.parse_args()

    # Initialize database
    print("Initializing database...")
    try:
        conn = initialize_database()
        conn.close()
    except Exception as e:
        print(f"Error initializing database: {e}")
        sys.exit(1)

    if args.init_only:
        print("Database initialized successfully.")
        return

    print()

    # Single query mode
    if args.query:
        response = run_agent(args.query, verbose=args.verbose)
        print(response)
        return

    # Interactive mode
    print("=" * 60)
    print("Baseball Scouting Agent")
    print("Ask questions about 2024 MLB player statistics")
    print("Type 'quit' or 'exit' to leave")
    print("=" * 60)
    print()

    while True:
        try:
            query = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not query:
            continue

        if query.lower() in ("quit", "exit", "q"):
            print("Goodbye!")
            break

        try:
            response = run_agent(query, verbose=args.verbose)
            print(f"\nAgent: {response}\n")
        except Exception as e:
            print(f"\nError: {e}\n")


if __name__ == "__main__":
    main()
