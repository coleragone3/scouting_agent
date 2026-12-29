"""Configuration and environment loading."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# OpenAI API key
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Database configuration
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "scouting.db"

# Default year for data loading
DEFAULT_YEAR = 2024

# OpenAI model
MODEL = "gpt-4o"

# Maximum tool loop iterations (safety limit)
MAX_ITERATIONS = 10

# Weather API configuration (Open-Meteo - free, no API key required)
WEATHER_API_BASE_URL = "https://archive-api.open-meteo.com/v1/archive"
