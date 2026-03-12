import pandas as pd
from nba_api.stats.endpoints import leaguedashteamstats, leaguegamelog
from datetime import datetime, timedelta

season = '2025-26'
# If today is 2026-03-11 2AM, let's look at 2026-03-10
target_date = "03/10/2026"

print(f"Fetching data for {target_date}...")

try:
    logs = leaguegamelog.LeagueGameLog(season=season, player_or_team_abbreviation='P', date_from_nullable=target_date, date_to_nullable=target_date, timeout=60).get_data_frames()[0]
    print(logs.head())
    print(f"Found {len(logs)} games.")
except Exception as e:
    print("Error:", e)
