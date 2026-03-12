import pandas as pd
import numpy as np
import requests
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
import os
from scipy import stats
import argparse
from datetime import datetime, timedelta

def get_color_for_score(score, hist_scores):
    """Returns a color (R, G, B) based on the percentile of the score in historical data.
       Green for ethical (low), Red for unethical (high)."""
    pct = stats.percentileofscore(hist_scores, score) / 100.0
    
    # We want green (0, 255, 0) at 0, yellow (255, 255, 0) at 0.5, red (255, 0, 0) at 1.0
    # Let's use a nice custom gradient
    # Color stops:
    # 0.0: #2ecc71 (Green)
    # 0.5: #f1c40f (Yellow)
    # 0.8: #e67e22 (Orange)
    # 1.0: #e74c3c (Red)
    
    stops = [
        (0.00, (46, 204, 113)),   # Deep Green
        (0.04, (88, 214, 141)),   # Medium Green
        (0.10, (171, 235, 198)),  # Light Green
        (0.25, (213, 245, 227)),  # Very Light Green
        (0.50, (255, 255, 255)),  # White
        (0.75, (252, 222, 220)),  # Very Light Red
        (0.90, (242, 171, 159)),  # Light Red
        (0.96, (232, 121, 114)),  # Medium Red
        (1.00, (222, 80, 74))     # Deep Red
    ]
    
    for i in range(len(stops)-1):
        if stops[i][0] <= pct <= stops[i+1][0]:
            pct_range = stops[i+1][0] - stops[i][0]
            factor = (pct - stops[i][0]) / pct_range
            
            r = int(stops[i][1][0] + factor * (stops[i+1][1][0] - stops[i][1][0]))
            g = int(stops[i][1][1] + factor * (stops[i+1][1][1] - stops[i][1][1]))
            b = int(stops[i][1][2] + factor * (stops[i+1][1][2] - stops[i][1][2]))
            return (r, g, b)
            
    # Default to red if above limits
    return stops[-1][1]

def fetch_image(url):
    try:
        response = requests.get(url)
        response.raise_for_status()
        return Image.open(BytesIO(response.content)).convert("RGBA")
    except Exception as e:
        print(f"Error fetching image {url}: {e}")
        return Image.new("RGBA", (100, 100), (200, 200, 200, 255))

def get_team_logo(abbr):
    # Map some known discrepancies between NBA API and ESPN
    espn_map = {
        'UTH': 'utah',
        'UTA': 'utah',
        'NOP': 'no',
        'BKN': 'bkn',
        'NYK': 'ny',
        'SAS': 'sa',
        'GSW': 'gs',
        'WAS': 'wsh'
    }
    espn_abbr = espn_map.get(abbr.upper(), abbr.lower())
    url = f"https://a.espncdn.com/i/teamlogos/nba/500/{espn_abbr}.png"
    return fetch_image(url)

def draw_rounded_rectangle(draw, bounds, radius, color):
    x0, y0, x1, y1 = bounds
    draw.rectangle([x0 + radius, y0, x1 - radius, y1], fill=color)
    draw.rectangle([x0, y0 + radius, x1, y1 - radius], fill=color)
    draw.pieslice([x0, y0, x0 + radius * 2, y0 + radius * 2], 180, 270, fill=color)
    draw.pieslice([x1 - radius * 2, y0, x1, y0 + radius * 2], 270, 360, fill=color)
    draw.pieslice([x0, y1 - radius * 2, x0 + radius * 2, y1], 90, 180, fill=color)
    draw.pieslice([x1 - radius * 2, y1 - radius * 2, x1, y1], 0, 90, fill=color)

def generate_list_graphic(csv_path, hist_csv_path, output_path, target_date_str, report_type="unethical"):
    print("Loading data...")
    df = pd.read_csv(csv_path)
    hist_df = pd.read_csv(hist_csv_path)
    
    # We only take top 5 or top 10 depending on height, let's do top 10
    top_n = min(10, len(df))
    df = df.head(top_n)
    
    # Setup Image Dimensions
    width = 800
    row_height = 100
    header_height = 200
    footer_height = 50
    height = header_height + (row_height * top_n) + footer_height
    
    # Create base image
    img = Image.new('RGB', (width, height), '#FFFFFF')
    draw = ImageDraw.Draw(img)
    
    try:
        title_font = ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", 48)
        subtitle_font = ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", 22)
        name_font = ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", 24)
        desc_font = ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", 16)
        score_font = ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", 32)
    except IOError:
        # Fallback to default if Arial isn't found
        title_font = ImageFont.load_default()
        subtitle_font = ImageFont.load_default()
        name_font = ImageFont.load_default()
        desc_font = ImageFont.load_default()
        score_font = ImageFont.load_default()

    # Draw Header
    if report_type == "ethical":
        draw.text((40, 40), "ETHICAL HOOPS REPORT", fill="#111111", font=title_font)
        subtitle = f"{target_date_str}\nEthical Scores calculated by scaling expected free throw rate \nagainst shot volume (min 10 shots)."
    else:
        draw.text((40, 40), "UNETHICAL HOOPS REPORT", fill="#111111", font=title_font)
        subtitle = f"{target_date_str}\nUnethical Scores calculated by scaling expected free throw rate \nagainst shot volume (min 10 shots)."
        
    draw.text((40, 100), subtitle, fill="#666666", font=subtitle_font)
    
    # Header Divider
    draw.line([(40, 180), (width - 40, 180)], fill="#EEEEEE", width=3)
    
    hist_scores = hist_df['Unethical_Score_New'].values
    
    y_offset = header_height
    
    for i, row in df.iterrows():
        # Get score and color
        score = row['Unethical_Score_New']
        score_color = get_color_for_score(score, hist_scores)
        
        # Draw alternating background tint
        if i % 2 == 1:
            draw.rectangle([0, y_offset, width, y_offset + row_height], fill="#F8F9FA")

        # Draw Row Divider
        if i > 0:
            draw.line([(40, y_offset), (width - 40, y_offset)], fill="#F5F5F5", width=1)
            
        # Draw Team Logo Circle Context
        team_abbr = row['TEAM_ABBREVIATION']
        team_logo = get_team_logo(team_abbr)
        # Resize team logo
        team_logo = team_logo.resize((70, 70), Image.Resampling.LANCZOS)
        
        # Calculate positions
        logo_x = 40
        logo_y = y_offset + 15
        
        # Draw a circle backing for the logo just in case
        draw.ellipse([logo_x, logo_y, logo_x+70, logo_y+70], fill="#F0F0F0")
        img.paste(team_logo, (logo_x, logo_y), team_logo)
        
        # Player Headshot
        headshot_url = row['HEADSHOT_URL']
        headshot = fetch_image(headshot_url)
        # Original is 1040x760, resize proportionally
        hs_ratio = headshot.width / headshot.height
        hs_height = 80
        hs_width = int(hs_height * hs_ratio)
        headshot = headshot.resize((hs_width, hs_height), Image.Resampling.LANCZOS)
        
        # Paste overlapping the logo slightly
        hs_x = logo_x + 35
        hs_y = y_offset + 10
        img.paste(headshot, (hs_x, hs_y), headshot)
        
        # Unethical Score Pill
        pill_width = 120
        pill_height = 50
        pill_x = hs_x + hs_width + 20
        pill_y = y_offset + 25
        
        # Create subtle drop shadow or highlight for pill
        draw_rounded_rectangle(draw, [pill_x, pill_y, pill_x + pill_width, pill_y + pill_height], 10, score_color)
        
        # Score Text inside Pill
        if score < 0:
            score_str = f"+{score * -1:.1f}"
        else:
            score_str = f"{score:.1f}"
        
        # We need text size to center it (using textbbox for newer Pillow)
        try:
            bbox = draw.textbbox((0, 0), score_str, font=score_font, stroke_width=1)
            text_w = bbox[2] - bbox[0]
            text_h = bbox[3] - bbox[1]
        except AttributeError:
            text_w, text_h = draw.textsize(score_str, font=score_font)
            
        t_x = pill_x + (pill_width - text_w) / 2
        t_y = pill_y + (pill_height - text_h) / 2 - 4 # slight vertical offset tweak
        
        try:
            draw.text((t_x, t_y), score_str, fill="#FFFFFF", font=score_font, stroke_width=1, stroke_fill="#111111")
        except TypeError:
            # Fallback for older Pillow versions
            draw.text((t_x, t_y), score_str, fill="#FFFFFF", font=score_font)
        
        # Player Name
        name_x = pill_x + pill_width + 20
        name_y = y_offset + 20
        draw.text((name_x, name_y), row['PLAYER_NAME'].upper(), fill="#222222", font=name_font)
        
        # Stats / Matchup Text
        desc_y = name_y + 35
        stats_str = f"{row['FTM']}/{row['FTA']} FT vs {row['FGM']}/{row['FGA']} FG  |  {row['MATCHUP']}  |  {row['PTS']} PTS"
        draw.text((name_x, desc_y), stats_str, fill="#888888", font=desc_font)
        
        y_offset += row_height
    
    # Footer
    draw.line([(40, height - footer_height), (width - 40, height - footer_height)], fill="#333333", width=3)
    draw.text((width - 250, height - footer_height + 15), "ETHICAL HOOPS DATABASE", fill="#888888", font=desc_font)
    
    img.save(output_path)
    print(f"Graphic saved to {output_path}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate nightly Unethical Hoops graphic")
    parser.add_argument('--date', type=str, help='Date to fetch (YYYY-MM-DD). Defaults to yesterday.')
    parser.add_argument('--type', type=str, choices=['unethical', 'ethical'], default='unethical', help='Type of report to generate')
    args = parser.parse_args()
    
    if args.date:
        target_date = datetime.strptime(args.date, '%Y-%m-%d')
    else:
        # Default to yesterday
        target_date = datetime.now() - timedelta(days=1)
        
    date_formatted = target_date.strftime('%Y_%m_%d')
    date_display = target_date.strftime('%B %d, %Y')
    
    # Ensure output directory exists
    output_dir = "output/list_reports"
    os.makedirs(output_dir, exist_ok=True)
    
    if args.type == "ethical":
        csv_file = f"data/top10_ethical_{date_formatted}.csv"
        output = os.path.join(output_dir, f"ethical_report_{date_formatted}.png")
    else:
        csv_file = f"data/top10_unethical_{date_formatted}.csv"
        output = os.path.join(output_dir, f"unethical_report_{date_formatted}.png")
        
    hist_csv_file = "data/historical_unethical_games.csv"
    
    if not os.path.exists(csv_file):
        print(f"Data file {csv_file} not found. Did you run collect_nightly_data.py?")
    else:
        generate_list_graphic(csv_file, hist_csv_file, output, date_display, report_type=args.type)

