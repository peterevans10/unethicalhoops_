import subprocess
import argparse
import time
from datetime import datetime, timedelta
from nba_api.stats.endpoints import scoreboardv2

def has_games(date_obj):
    """Check if any NBA games occurred on the given date."""
    date_str = date_obj.strftime('%m/%d/%Y')
    try:
        sb = scoreboardv2.ScoreboardV2(game_date=date_str)
        games = sb.get_dict()['resultSets'][0]['rowSet']
        return len(games) > 0
    except Exception as e:
        print(f"Error checking scoreboard for {date_str}: {e}")
        return False

def run_backfill():
    parser = argparse.ArgumentParser(description="Backfill historical Ethical Hoops posts to Twitter.")
    parser.add_argument('--start', type=str, default='2025-10-12', help='Start date (YYYY-MM-DD)')
    parser.add_argument('--end', type=str, help='End date (YYYY-MM-DD), defaults to today')
    parser.add_argument('--delay', type=int, default=60, help='Seconds to wait between days to avoid rate limits')
    parser.add_argument('--dry-run', action='store_true', help='Check days but do not generate or post')
    args = parser.parse_args()

    start_date = datetime.strptime(args.start, '%Y-%m-%d')
    if args.end:
        end_date = datetime.strptime(args.end, '%Y-%m-%d')
    else:
        end_date = datetime.now()

    current_date = start_date
    python_bin = "/Users/peterevans/.gemini/antigravity/scratch/ethical_hoops/venv/bin/python"

    print(f"🚀 Starting backfill from {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
    print(f"Delay: {args.delay}s between days")
    if args.dry_run:
        print("!!! DRY RUN MODE - No posts will be made !!!")

    while current_date <= end_date:
        date_str = current_date.strftime('%Y-%m-%d')
        
        print(f"\n--- Processing {date_str} ---")
        
        if not has_games(current_date):
            print(f"No games found on {date_str}. Skipping.")
        else:
            print(f"Games found! Executing report pipeline...")
            if not args.dry_run:
                # Call the master runner with the --post flag
                cmd = [python_bin, "run_reports_and_post.py", "--date", date_str, "--post"]
                result = subprocess.run(cmd)
                
                if result.returncode == 0:
                    print(f"✅ Successfully posted reports for {date_str}")
                else:
                    print(f"❌ Failed to post reports for {date_str}")
                
                print(f"Waiting {args.delay}s before next day...")
                time.sleep(args.delay)
            else:
                print(f"[DRY RUN] Would execute: run_reports_and_post.py --date {date_str} --post")

        current_date += timedelta(days=1)

    print("\n✅ Backfill process complete!")

if __name__ == "__main__":
    run_backfill()
