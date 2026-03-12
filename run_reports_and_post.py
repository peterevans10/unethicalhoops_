import subprocess
import argparse
import os
import pandas as pd
import random
from datetime import datetime, timedelta
import twitter_poster

def run_command(command):
    print(f"Executing: {' '.join(command)}")
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Error executing command: {result.stderr}")
    return result.returncode == 0

def get_top_players(csv_path, n=3):
    """Read top players from CSV and return as a list of dicts."""
    if not os.path.exists(csv_path):
        return []
    try:
        df = pd.read_csv(csv_path)
        return df.head(n).to_dict('records')
    except Exception as e:
        print(f"Error reading {csv_path}: {e}")
        return []

def get_meme_footer(report_type, score):
    """Return a dynamic, meme-y footer based on severity and type."""
    unethical_phrases = [
        "Basketball terrorism at its finest 🤢",
        "Investigate this man immediately 🕵️‍♂️",
        "The league has a problem 🚨",
        "A true merchant of the highest order 🏛️",
        "Absolute cinema. Disgusting. 🍿",
        "The whistle is his best friend 🤝",
        "Haram hoops in broad daylight 🚫"
    ]
    
    ethical_phrases = [
        "Real hoops is back 🕊️",
        "Nature is healing 🌿",
        "Honest buckets only 💎",
        "A masterclass in integrity 🎓",
        "Protect this man at all costs 🛡️",
        "Pure hooper energy 🔋",
        "The league's last hope 🕯️"
    ]
    
    # Severity-based additions
    if report_type == "unethical" and score > 25:
        unethical_phrases.append("A war crime of historic proportions 💀")
        unethical_phrases.append("Geneva Convention violation 📜")
    elif report_type == "ethical" and score < -15:
        ethical_phrases.append("This is basketball nirvana 🧘‍♂️")
        ethical_phrases.append("God's plan 🕊️🏆")

    phrases = unethical_phrases if report_type == "unethical" else ethical_phrases
    return random.choice(phrases)

def main():
    parser = argparse.ArgumentParser(description="Run daily Ethical Hoops reports and post to Twitter")
    parser.add_argument('--date', type=str, help='Date to process (YYYY-MM-DD).')
    parser.add_argument('--post', action='store_true', help='Actually post to Twitter (requires .env)')
    args = parser.parse_args()

    if args.date:
        target_date = datetime.strptime(args.date, '%Y-%m-%d')
    else:
        target_date = datetime.now() - timedelta(days=1)

    date_str = target_date.strftime('%Y-%m-%d')
    date_file = target_date.strftime('%Y_%m_%d')
    date_short = target_date.strftime('%b %-d, %Y')
    display_date = target_date.strftime('%B %d, %Y')

    python_bin = "/Users/peterevans/.gemini/antigravity/scratch/ethical_hoops/venv/bin/python"

    # 1. Collect Data
    print(f"\n--- STEP 1: Collecting data for {date_str} ---")
    if not run_command([python_bin, "collect_nightly_data.py", "--date", date_str]):
        return

    # 2. Generate Graphics
    print(f"\n--- STEP 2: Generating graphics ---")
    run_command([python_bin, "generate_daily_list.py", "--date", date_str])
    run_command([python_bin, "generate_daily_list.py", "--date", date_str, "--type", "ethical"])
    run_command([python_bin, "generate_player_card.py", "--date", date_str])
    run_command([python_bin, "generate_player_card.py", "--date", date_str, "--type", "ethical"])
    run_command([python_bin, "generate_graph.py", "--date", date_str])

    # 3. Prepare Data for Tweets
    unethical_csv = f"data/top10_unethical_{date_file}.csv"
    ethical_csv = f"data/top10_ethical_{date_file}.csv"
    
    top_unethical = get_top_players(unethical_csv, 3)
    top_ethical = get_top_players(ethical_csv, 3)

    # POST 1: Overview
    overview_text = f"UNETHICAL HOOPS REPORT — {date_short}\n\nTop offenders:\n"
    for i, p in enumerate(top_unethical, 1):
        overview_text += f"{i}. {p['PLAYER_NAME']} — {p['Unethical_Score_New']:.1f}\n"
    
    overview_text += "\nPure buckets:\n"
    for i, p in enumerate(top_ethical, 1):
        overview_text += f"{i}. {p['PLAYER_NAME']}\n"

    # POST 2: Focused Cards
    unethical_text = ""
    if top_unethical:
        p = top_unethical[0]
        unethical_text = f"🚨🚨 Unethical Player of the Night ({date_short}) 🚨🚨\n\n{p['PLAYER_NAME']}\n{int(p['FTA'])} FT on {int(p['FGA'])} shots\n\n"
        unethical_text += get_meme_footer("unethical", p['Unethical_Score_New'])

    ethical_text = ""
    if top_ethical:
        p = top_ethical[0]
        ethical_text = f"🕊️🕯️ Ethical Player of the Night ({date_short}) 🕯️🕊️\n\n{p['PLAYER_NAME']}\n{int(p['FTA'])} FT on {int(p['FGA'])} shots\n\n"
        ethical_text += get_meme_footer("ethical", p['Unethical_Score_New'])

    # 4. Cleanup Temporary Data Files
    temp_files = [
        f"data/all_scores_{date_file}.csv",
        f"data/top10_unethical_{date_file}.csv",
        f"data/top10_ethical_{date_file}.csv"
    ]

    print("\n--- PREVIEW: TWEET CONTENT ---")
    print(f"\n[POST 1: OVERVIEW]\n{overview_text}")
    print(f"\n[POST 2: UNETHICAL]\n{unethical_text}")
    print(f"\n[POST 3: ETHICAL]\n{ethical_text}")
    print("----------------------------\n")

    if not args.post:
        print("\n--- STEP 4: Cleaning up temporary data files ---")
        for f in temp_files:
            if os.path.exists(f):
                os.remove(f)
                print(f"Deleted temporary file: {f}")
        print("\nGraphics generated. Use --post to tweet them.")
        return

    # 5. Post to Twitter
    print(f"\n--- STEP 3: Posting to Twitter ---")
    
    unethical_card = f"output/player_cards/player_card_unethical_{date_file}.png"
    ethical_card = f"output/player_cards/player_card_ethical_{date_file}.png"
    unethical_list = f"output/list_reports/unethical_report_{date_file}.png"
    ethical_list = f"output/list_reports/ethical_report_{date_file}.png"
    recap_graph = f"output/recap_graphs/recap_graph_{date_file}.png"

    twitter_poster.post_report(overview_text, [recap_graph, unethical_list, ethical_list])
    if unethical_text:
        twitter_poster.post_report(unethical_text, [unethical_card])
    if ethical_text:
        twitter_poster.post_report(ethical_text, [ethical_card])

    # Final cleanup
    print(f"\n--- STEP 4: Cleaning up temporary data files ---")
    for f in temp_files:
        if os.path.exists(f):
            os.remove(f)
            print(f"Deleted temporary file: {f}")

if __name__ == "__main__":
    main()
