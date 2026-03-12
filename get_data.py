import pandas as pd
from nba_api.stats.endpoints import leaguedashteamstats, leaguegamelog, playergamelog
from nba_api.stats.static import players

def get_league_ftr(season='2023-24'):
    team_stats = leaguedashteamstats.LeagueDashTeamStats(season=season).get_data_frames()[0]
    league_fta = team_stats['FTA'].sum()
    league_fga = team_stats['FGA'].sum()
    return league_fta / league_fga, league_fta, league_fga

def get_unethical_games(season='2023-24'):
    lftr, _, _ = get_league_ftr(season)
    print(f"League FTR for {season}: {lftr:.4f}")
    
    # Try leaguegamelog with Player instead of Team
    logs = leaguegamelog.LeagueGameLog(season=season, player_or_team_abbreviation='P', timeout=60).get_data_frames()[0]
    
    logs = logs[logs['FGA'] > 0].copy()
    logs['PGFTR'] = logs['FTA'] / logs['FGA']
    logs['Unethical_Score'] = (logs['PGFTR'] - lftr) * logs['FTA']
    
    top_unethical = logs.sort_values(by='Unethical_Score', ascending=False)
    
    cols = ['PLAYER_NAME', 'TEAM_ABBREVIATION', 'MATCHUP', 'GAME_DATE', 'PTS', 'FGM', 'FGA', 'FTM', 'FTA', 'PGFTR', 'Unethical_Score']
    print("\nTop 10 Most Unethical Games:")
    print(top_unethical[cols].head(10).to_string(index=False))

if __name__ == '__main__':
    get_unethical_games()
