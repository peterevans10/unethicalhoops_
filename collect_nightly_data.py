import pandas as pd
import argparse
from nba_api.stats.endpoints import leaguedashteamstats, leaguegamelog
from datetime import datetime, timedelta
import os

def get_league_ftr(season='2025-26'):
    team_stats = leaguedashteamstats.LeagueDashTeamStats(season=season).get_data_frames()[0]
    league_fta = team_stats['FTA'].sum()
    league_fga = team_stats['FGA'].sum()
    return league_fta / league_fga

def retrieve_nightly_data(target_date, season='2025-26', min_fta=0):
    date_str = target_date.strftime('%m/%d/%Y')
    print(f"Fetching games for {date_str}...")
    
    try:
        logs = leaguegamelog.LeagueGameLog(
            season=season, 
            player_or_team_abbreviation='P', 
            date_from_nullable=date_str, 
            date_to_nullable=date_str, 
            timeout=60
        ).get_data_frames()[0]
        
        if logs.empty:
            print(f"No games found on {date_str}.")
            return pd.DataFrame()
            
        logs = logs[logs['FGA'] > 0]
        
        # Apply volume filter: (FGA + 0.44 * FTA > 10) OR (FTA >= 15)
        logs = logs[(logs['FGA'] + 0.44 * logs['FTA'] > 10) | (logs['FTA'] >= 15)]
            
        return logs
    except Exception as e:
        print(f"Error fetching data: {e}")
        return pd.DataFrame()

def process_nightly_unethical_scores(logs, lftr):
    if logs.empty:
        return logs
        
    logs['PGFTR'] = logs['FTA'] / logs['FGA']
    logs['Unethical_Score_Old'] = (logs['PGFTR'] - lftr) * logs['FTA']
    logs['Unethical_Score_New'] = (logs['PGFTR'] - lftr) * (logs['FTA'] + logs['FGA'])
    
    # Add player headshots
    logs['HEADSHOT_URL'] = logs['PLAYER_ID'].apply(
        lambda player_id: f"https://cdn.nba.com/headshots/nba/latest/1040x760/{player_id}.png"
    )
    
    # Sort and return
    logs_sorted = logs.sort_values(by='Unethical_Score_New', ascending=False).reset_index(drop=True)
    return logs_sorted

def persist_to_historical(new_df, hist_path="data/historical_unethical_games.csv"):
    """Appends new games to historical database, avoiding duplicates."""
    if not os.path.exists(hist_path):
        new_df.to_csv(hist_path, index=False)
        print(f"Created new historical database at {hist_path}")
        return

    hist_df = pd.read_csv(hist_path)
    
    # Create a unique key for comparison (PLAYER_ID + GAME_ID)
    # We combine them into a string or tuple to check for existence
    new_df['unique_id'] = new_df['PLAYER_ID'].astype(str) + "_" + new_df['GAME_ID'].astype(str)
    hist_df['unique_id'] = hist_df['PLAYER_ID'].astype(str) + "_" + hist_df['GAME_ID'].astype(str)
    
    # Filter out rows that already exist in history
    existing_ids = set(hist_df['unique_id'])
    filtered_df = new_df[~new_df['unique_id'].isin(existing_ids)].copy()
    
    if len(filtered_df) > 0:
        # Drop the temporary unique_id before saving
        filtered_df = filtered_df.drop(columns=['unique_id'])
        hist_df = hist_df.drop(columns=['unique_id'])
        
        # Append and save
        updated_df = pd.concat([hist_df, filtered_df], ignore_index=True)
        updated_df.to_csv(hist_path, index=False)
        print(f"Added {len(filtered_df)} new games to {hist_path}. Total records: {len(updated_df)}")
    else:
        print(f"No new games to add. All {len(new_df)} records already exist in {hist_path}.")

def main():
    parser = argparse.ArgumentParser(description="Collect nightly Unethical Hoops data")
    parser.add_argument('--date', type=str, help='Date to fetch (YYYY-MM-DD). Defaults to yesterday.')
    parser.add_argument('--season', type=str, default='2025-26', help='NBA Season')
    args = parser.parse_args()
    
    if args.date:
        target_date = datetime.strptime(args.date, '%Y-%m-%d')
    else:
        # Default to yesterday
        target_date = datetime.now() - timedelta(days=1)
        
    print("Calculating League Free Throw Rate...")
    lftr = get_league_ftr(season=args.season)
    print(f"League FTR for {args.season}: {lftr:.3f}")
    
    logs = retrieve_nightly_data(target_date, season=args.season)
    
    if not logs.empty:
        processed_logs = process_nightly_unethical_scores(logs, lftr)
        top_10 = processed_logs.head(10)
        
        # Select columns to save
        cols_to_save = [
            'PLAYER_NAME', 'PLAYER_ID', 'TEAM_ABBREVIATION', 'MATCHUP', 'GAME_DATE',
            'FGA', 'FGM', 'FTA', 'FTM', 'PTS', 'PGFTR', 'Unethical_Score_Old', 'Unethical_Score_New', 'HEADSHOT_URL'
        ]
        
        output_data = processed_logs[cols_to_save]
        top_10_output = top_10[cols_to_save]
        
        date_formatted = target_date.strftime('%Y_%m_%d')
        output_dir = "data"
        os.makedirs(output_dir, exist_ok=True)
        
        # Save all data
        all_csv_path = os.path.join(output_dir, f"all_scores_{date_formatted}.csv")
        output_data.to_csv(all_csv_path, index=False)
        
        # Save top 10
        top10_csv_path = os.path.join(output_dir, f"top10_unethical_{date_formatted}.csv")
        top_10_output.to_csv(top10_csv_path, index=False)
        
        # Save top 10 ethical
        top10_ethical = processed_logs.tail(10).iloc[::-1]
        top10_ethical_output = top10_ethical[cols_to_save]
        top10_ethical_csv_path = os.path.join(output_dir, f"top10_ethical_{date_formatted}.csv")
        top10_ethical_output.to_csv(top10_ethical_csv_path, index=False)
        
        print("\n--- TOP 10 UNETHICAL PERFORMANCES ---")
        for i, row in top_10.iterrows():
            print(f"{i+1}. {row['PLAYER_NAME']} ({row['TEAM_ABBREVIATION']}) - {row['FTM']}/{row['FTA']} FT vs {row['FGM']}/{row['FGA']} FG")
            print(f"    Old Score: {row['Unethical_Score_Old']:.2f} | New Score: {row['Unethical_Score_New']:.2f}")

        print("\n--- TOP 5 LEAST UNETHICAL (MOST ETHICAL) PERFORMANCES ---")
        bottom_5 = processed_logs.tail(5)
        for i, row in bottom_5.iterrows():
            print(f"{row['PLAYER_NAME']} ({row['TEAM_ABBREVIATION']}) - {row['FTM']}/{row['FTA']} FT vs {row['FGM']}/{row['FGA']} FG")
            print(f"    Old Score: {row['Unethical_Score_Old']:.2f} | New Score: {row['Unethical_Score_New']:.2f}")
            
        print(f"\nSaved all player data to: {all_csv_path}")
        print(f"Saved Top 10 Unethical to: {top10_csv_path}")
        print(f"Saved Top 10 Ethical to: {top10_ethical_csv_path}")

if __name__ == "__main__":
    main()
