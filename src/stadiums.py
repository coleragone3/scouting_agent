"""MLB stadium metadata with coordinates, timezones, and roof types."""

# All 30 MLB stadiums with metadata for weather and timezone analysis
STADIUMS = {
    # American League East
    "BAL": {
        "team_name": "Baltimore Orioles",
        "stadium_name": "Oriole Park at Camden Yards",
        "city": "Baltimore",
        "latitude": 39.2838,
        "longitude": -76.6218,
        "timezone": "America/New_York",
        "roof_type": "outdoor"
    },
    "BOS": {
        "team_name": "Boston Red Sox",
        "stadium_name": "Fenway Park",
        "city": "Boston",
        "latitude": 42.3467,
        "longitude": -71.0972,
        "timezone": "America/New_York",
        "roof_type": "outdoor"
    },
    "NYY": {
        "team_name": "New York Yankees",
        "stadium_name": "Yankee Stadium",
        "city": "New York",
        "latitude": 40.8296,
        "longitude": -73.9262,
        "timezone": "America/New_York",
        "roof_type": "outdoor"
    },
    "TB": {
        "team_name": "Tampa Bay Rays",
        "stadium_name": "Tropicana Field",
        "city": "St. Petersburg",
        "latitude": 27.7682,
        "longitude": -82.6534,
        "timezone": "America/New_York",
        "roof_type": "domed"
    },
    "TOR": {
        "team_name": "Toronto Blue Jays",
        "stadium_name": "Rogers Centre",
        "city": "Toronto",
        "latitude": 43.6414,
        "longitude": -79.3894,
        "timezone": "America/Toronto",
        "roof_type": "retractable"
    },
    # American League Central
    "CLE": {
        "team_name": "Cleveland Guardians",
        "stadium_name": "Progressive Field",
        "city": "Cleveland",
        "latitude": 41.4962,
        "longitude": -81.6852,
        "timezone": "America/New_York",
        "roof_type": "outdoor"
    },
    "CWS": {
        "team_name": "Chicago White Sox",
        "stadium_name": "Guaranteed Rate Field",
        "city": "Chicago",
        "latitude": 41.8299,
        "longitude": -87.6338,
        "timezone": "America/Chicago",
        "roof_type": "outdoor"
    },
    "DET": {
        "team_name": "Detroit Tigers",
        "stadium_name": "Comerica Park",
        "city": "Detroit",
        "latitude": 42.3390,
        "longitude": -83.0485,
        "timezone": "America/Detroit",
        "roof_type": "outdoor"
    },
    "KC": {
        "team_name": "Kansas City Royals",
        "stadium_name": "Kauffman Stadium",
        "city": "Kansas City",
        "latitude": 39.0517,
        "longitude": -94.4803,
        "timezone": "America/Chicago",
        "roof_type": "outdoor"
    },
    "MIN": {
        "team_name": "Minnesota Twins",
        "stadium_name": "Target Field",
        "city": "Minneapolis",
        "latitude": 44.9817,
        "longitude": -93.2776,
        "timezone": "America/Chicago",
        "roof_type": "outdoor"
    },
    # American League West
    "HOU": {
        "team_name": "Houston Astros",
        "stadium_name": "Minute Maid Park",
        "city": "Houston",
        "latitude": 29.7573,
        "longitude": -95.3555,
        "timezone": "America/Chicago",
        "roof_type": "retractable"
    },
    "LAA": {
        "team_name": "Los Angeles Angels",
        "stadium_name": "Angel Stadium",
        "city": "Anaheim",
        "latitude": 33.8003,
        "longitude": -117.8827,
        "timezone": "America/Los_Angeles",
        "roof_type": "outdoor"
    },
    "OAK": {
        "team_name": "Oakland Athletics",
        "stadium_name": "Oakland Coliseum",
        "city": "Oakland",
        "latitude": 37.7516,
        "longitude": -122.2005,
        "timezone": "America/Los_Angeles",
        "roof_type": "outdoor"
    },
    "SEA": {
        "team_name": "Seattle Mariners",
        "stadium_name": "T-Mobile Park",
        "city": "Seattle",
        "latitude": 47.5914,
        "longitude": -122.3325,
        "timezone": "America/Los_Angeles",
        "roof_type": "retractable"
    },
    "TEX": {
        "team_name": "Texas Rangers",
        "stadium_name": "Globe Life Field",
        "city": "Arlington",
        "latitude": 32.7473,
        "longitude": -97.0845,
        "timezone": "America/Chicago",
        "roof_type": "retractable"
    },
    # National League East
    "ATL": {
        "team_name": "Atlanta Braves",
        "stadium_name": "Truist Park",
        "city": "Atlanta",
        "latitude": 33.8907,
        "longitude": -84.4677,
        "timezone": "America/New_York",
        "roof_type": "outdoor"
    },
    "MIA": {
        "team_name": "Miami Marlins",
        "stadium_name": "loanDepot park",
        "city": "Miami",
        "latitude": 25.7781,
        "longitude": -80.2196,
        "timezone": "America/New_York",
        "roof_type": "retractable"
    },
    "NYM": {
        "team_name": "New York Mets",
        "stadium_name": "Citi Field",
        "city": "New York",
        "latitude": 40.7571,
        "longitude": -73.8458,
        "timezone": "America/New_York",
        "roof_type": "outdoor"
    },
    "PHI": {
        "team_name": "Philadelphia Phillies",
        "stadium_name": "Citizens Bank Park",
        "city": "Philadelphia",
        "latitude": 39.9061,
        "longitude": -75.1665,
        "timezone": "America/New_York",
        "roof_type": "outdoor"
    },
    "WSH": {
        "team_name": "Washington Nationals",
        "stadium_name": "Nationals Park",
        "city": "Washington",
        "latitude": 38.8730,
        "longitude": -77.0074,
        "timezone": "America/New_York",
        "roof_type": "outdoor"
    },
    # National League Central
    "CHC": {
        "team_name": "Chicago Cubs",
        "stadium_name": "Wrigley Field",
        "city": "Chicago",
        "latitude": 41.9484,
        "longitude": -87.6553,
        "timezone": "America/Chicago",
        "roof_type": "outdoor"
    },
    "CIN": {
        "team_name": "Cincinnati Reds",
        "stadium_name": "Great American Ball Park",
        "city": "Cincinnati",
        "latitude": 39.0979,
        "longitude": -84.5082,
        "timezone": "America/New_York",
        "roof_type": "outdoor"
    },
    "MIL": {
        "team_name": "Milwaukee Brewers",
        "stadium_name": "American Family Field",
        "city": "Milwaukee",
        "latitude": 43.0280,
        "longitude": -87.9712,
        "timezone": "America/Chicago",
        "roof_type": "retractable"
    },
    "PIT": {
        "team_name": "Pittsburgh Pirates",
        "stadium_name": "PNC Park",
        "city": "Pittsburgh",
        "latitude": 40.4469,
        "longitude": -80.0057,
        "timezone": "America/New_York",
        "roof_type": "outdoor"
    },
    "STL": {
        "team_name": "St. Louis Cardinals",
        "stadium_name": "Busch Stadium",
        "city": "St. Louis",
        "latitude": 38.6226,
        "longitude": -90.1928,
        "timezone": "America/Chicago",
        "roof_type": "outdoor"
    },
    # National League West
    "ARI": {
        "team_name": "Arizona Diamondbacks",
        "stadium_name": "Chase Field",
        "city": "Phoenix",
        "latitude": 33.4455,
        "longitude": -112.0667,
        "timezone": "America/Phoenix",
        "roof_type": "retractable"
    },
    "COL": {
        "team_name": "Colorado Rockies",
        "stadium_name": "Coors Field",
        "city": "Denver",
        "latitude": 39.7559,
        "longitude": -104.9942,
        "timezone": "America/Denver",
        "roof_type": "outdoor"
    },
    "LAD": {
        "team_name": "Los Angeles Dodgers",
        "stadium_name": "Dodger Stadium",
        "city": "Los Angeles",
        "latitude": 34.0739,
        "longitude": -118.2400,
        "timezone": "America/Los_Angeles",
        "roof_type": "outdoor"
    },
    "SD": {
        "team_name": "San Diego Padres",
        "stadium_name": "Petco Park",
        "city": "San Diego",
        "latitude": 32.7076,
        "longitude": -117.1570,
        "timezone": "America/Los_Angeles",
        "roof_type": "outdoor"
    },
    "SF": {
        "team_name": "San Francisco Giants",
        "stadium_name": "Oracle Park",
        "city": "San Francisco",
        "latitude": 37.7786,
        "longitude": -122.3893,
        "timezone": "America/Los_Angeles",
        "roof_type": "outdoor"
    },
}

# Teams with indoor stadiums (exclude from weather analysis)
INDOOR_STADIUMS = {"TB"}  # Domed
RETRACTABLE_STADIUMS = {"ARI", "HOU", "MIA", "MIL", "SEA", "TEX", "TOR"}

# Timezone regions for analysis
TIMEZONE_REGIONS = {
    "East": ["America/New_York", "America/Toronto", "America/Detroit"],
    "Central": ["America/Chicago"],
    "Mountain": ["America/Denver", "America/Phoenix"],
    "West": ["America/Los_Angeles"],
}


def get_stadium(team_abbr: str) -> dict | None:
    """Get stadium info for a team abbreviation."""
    return STADIUMS.get(team_abbr)


def is_outdoor_stadium(team_abbr: str) -> bool:
    """Check if a stadium is fully outdoor (no roof)."""
    stadium = STADIUMS.get(team_abbr)
    if not stadium:
        return True  # Default to outdoor if unknown
    return stadium["roof_type"] == "outdoor"


def get_timezone_region(team_abbr: str) -> str | None:
    """Get the timezone region (East/Central/Mountain/West) for a team."""
    stadium = STADIUMS.get(team_abbr)
    if not stadium:
        return None
    tz = stadium["timezone"]
    for region, timezones in TIMEZONE_REGIONS.items():
        if tz in timezones:
            return region
    return None
