import time
from nba_api.stats.endpoints import leaguedashteamstats, leaguegamelog

def check_season(season):
    try:
        logs = leaguegamelog.LeagueGameLog(season=season, player_or_team_abbreviation='P').get_data_frames()[0]
        return len(logs) > 0
    except Exception as e:
        print(f"Failed {season}: {e}")
        return False

print("1996-97:", check_season("1996-97"))
time.sleep(1)
print("1980-81:", check_season("1980-81"))
time.sleep(1)
print("1946-47:", check_season("1946-47"))
