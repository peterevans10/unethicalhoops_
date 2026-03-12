import pandas as pd
import time
import os
from nba_api.stats.endpoints import leaguegamelog

def get_season_string(year):
    next_year = str(year + 1)[-2:]
    return f"{year}-{next_year}"

def build_historical_database(start_year=1980, end_year=2025):
    all_games_list = []
    lftr_records = []
    players_dict = {}

    output_dir = "data"
    os.makedirs(output_dir, exist_ok=True)
    
    print("Beginning Historical Data Pull (This may take a few minutes...)")
    for year in range(start_year, end_year + 1):
        season_str = get_season_string(year)
        print(f"Fetching data for {season_str}...")
        
        try:
            # Get Game Logs
            time.sleep(1) # Be nice to the API
            
            # Use player logs and sum them up to calculate the accurate League FTR
            logs = leaguegamelog.LeagueGameLog(season=season_str, player_or_team_abbreviation='P').get_data_frames()[0]
            
            if len(logs) == 0:
                print(f"No games found for {season_str}")
                continue
                
            league_fta = logs['FTA'].sum()
            league_fga = logs['FGA'].sum()
            
            if league_fga > 0:
                lftr = league_fta / league_fga
            else:
                lftr = 0
            
            lftr_records.append({'Season': season_str, 'LFTR': lftr})
            
            if lftr == 0:
                print(f"Skipping {season_str} because LFTR couldn't be calculated.")
                continue
                
            # Filter logs based on our agreed rules
            # (FGA + 0.44 * FTA > 10) OR (FTA >= 15) AND FGA > 0
            logs = logs[logs['FGA'] > 0]
            filtered_logs = logs[(logs['FGA'] + 0.44 * logs['FTA'] > 10) | (logs['FTA'] >= 15)].copy()
            
            # Add Season and calculated scores
            filtered_logs['SEASON'] = season_str
            filtered_logs['LFTR'] = lftr
            filtered_logs['PGFTR'] = filtered_logs['FTA'] / filtered_logs['FGA']
            filtered_logs['Unethical_Score_Old'] = (filtered_logs['PGFTR'] - lftr) * filtered_logs['FTA']
            filtered_logs['Unethical_Score_New'] = (filtered_logs['PGFTR'] - lftr) * (filtered_logs['FTA'] + filtered_logs['FGA'])
            
            all_games_list.append(filtered_logs)
            
            # Gather players for the Headshot DB
            for _, row in filtered_logs.iterrows():
                pid = row['PLAYER_ID']
                if pid not in players_dict:
                    players_dict[pid] = row['PLAYER_NAME']
                    
        except Exception as e:
            print(f"Error processing season {season_str}: {e}")

    # 2. Save League FTR table
    lftr_df = pd.DataFrame(lftr_records)
    lftr_path = os.path.join(output_dir, "league_ftr_history.csv")
    lftr_df.to_csv(lftr_path, index=False)
    print(f"Saved League FTR history to {lftr_path}")
    
    # 3. Save Player Headshot table
    player_records = []
    for pid, pname in players_dict.items():
        player_records.append({
            'PLAYER_ID': pid,
            'PLAYER_NAME': pname,
            'HEADSHOT_URL': f"https://cdn.nba.com/headshots/nba/latest/1040x760/{pid}.png"
        })
    players_df = pd.DataFrame(player_records)
    players_path = os.path.join(output_dir, "player_headshots.csv")
    players_df.to_csv(players_path, index=False)
    print(f"Saved Player Headshots to {players_path} ({len(players_df)} players)")
    
    # 4. Save Combined Historical Games
    if all_games_list:
        all_games_df = pd.concat(all_games_list, ignore_index=True)
        cols_to_save = [
            'SEASON', 'GAME_DATE', 'PLAYER_NAME', 'PLAYER_ID', 'TEAM_ABBREVIATION', 'MATCHUP', 
            'FGA', 'FGM', 'FTA', 'FTM', 'PTS', 'PGFTR', 'LFTR', 'Unethical_Score_Old', 'Unethical_Score_New'
        ]
        # Keep only the columns we actually care about
        all_games_df = all_games_df[[c for c in cols_to_save if c in all_games_df.columns]]
        
        # Sort by most unethical new score ever
        all_games_df = all_games_df.sort_values(by='Unethical_Score_New', ascending=False)
        
        games_path = os.path.join(output_dir, "historical_unethical_games.csv")
        all_games_df.to_csv(games_path, index=False)
        print(f"Saved Historical Games database to {games_path} ({len(all_games_df)} records)")
        
        print("\n--- TOP 10 MOST UNETHICAL GAMES IN HISTORY (Since 1980) ---")
        top10 = all_games_df.head(10)
        for i, row in top10.iterrows():
            print(f"{row['SEASON']} | {row['PLAYER_NAME']} - {row['FTM']}/{row['FTA']} FT vs {row['FGM']}/{row['FGA']} FG | Score: {row['Unethical_Score_New']:.2f}")

if __name__ == "__main__":
    # 1983-84 is the definitive start for reliable LeagueGameLog data according to testing
    build_historical_database(start_year=1983, end_year=2025)
