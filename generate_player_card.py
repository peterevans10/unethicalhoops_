import pandas as pd
import numpy as np
import requests
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
import os
import argparse
from datetime import datetime, timedelta

def get_color_for_score(score, hist_scores):
    # Same gradient logic as the list
    from scipy import stats
    pct = stats.percentileofscore(hist_scores, score) / 100.0
    
    stops = [
        (0.00, (46, 204, 113)),   # Deep Green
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
    return stops[-1][1]

def fetch_image(url):
    try:
        response = requests.get(url)
        response.raise_for_status()
        return Image.open(BytesIO(response.content)).convert("RGBA")
    except Exception as e:
        return Image.new("RGBA", (100, 100), (200, 200, 200, 255))

def get_team_logo(abbr):
    espn_map = {
        'UTH': 'utah', 'UTA': 'utah', 'NOP': 'no', 'BKN': 'bkn',
        'NYK': 'ny', 'SAS': 'sa', 'GSW': 'gs', 'WAS': 'wsh'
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

def draw_stamp(img, text, position, font, color=(222, 80, 74, 180), angle=15):
    # Create a blank image for the text
    stamp_img = Image.new('RGBA', (800, 200), (255, 255, 255, 0))
    stamp_draw = ImageDraw.Draw(stamp_img)
    
    # Draw text with outline for stamp effect
    stamp_draw.text((400, 100), text, fill=color, font=font, anchor="mm", stroke_width=4, stroke_fill=color)
    
    # Draw a bounding box around it to look like a stamp
    bbox = stamp_draw.textbbox((400, 100), text, font=font, anchor="mm")
    pad = 20
    stamp_draw.rectangle([bbox[0]-pad, bbox[1]-pad, bbox[2]+pad, bbox[3]+pad], outline=color, width=8)
    
    # Rotate
    rotated_stamp = stamp_img.rotate(angle, expand=1, resample=Image.BICUBIC)
    
    # Paste using alpha composite
    img.alpha_composite(rotated_stamp, (position[0] - rotated_stamp.width//2, position[1] - rotated_stamp.height//2))

def generate_player_card(csv_path, hist_csv_path, output_path, target_date_str, report_type="unethical"):
    print(f"Loading data for {report_type} player card...")
    df = pd.read_csv(csv_path)
    hist_df = pd.read_csv(hist_csv_path)
    
    if len(df) == 0:
        print("No players found in data.")
        return
        
    # Get the #1 most unethical player
    row = df.iloc[0]
    score = row['Unethical_Score_New']
    
    # Calculate historical rank
    hist_scores = hist_df['Unethical_Score_New'].values
    total_historical = len(hist_scores)
    
    if report_type == "ethical":
        rank = (hist_scores < score).sum() + 1
        title_text = "COMMENDATION REPORT:"
        severity_text = f"DATE: {target_date_str.upper()} | PURITY: HIGH"
        pill_label = "ETHICAL SCORE"
        stamp_color = (46, 204, 113, 180)
        footer_word = "ETHICAL"
    else:
        rank = (hist_scores > score).sum() + 1
        title_text = "INCIDENT REPORT:"
        severity_text = f"DATE: {target_date_str.upper()} | SEVERITY: HIGH"
        pill_label = "UNETHICAL SCORE"
        stamp_color = (222, 80, 74, 180)
        footer_word = "UNETHICAL"
    
    # Image Dimensions (1080x1080 square for optimal social media)
    width = 1080
    height = 1080
    img = Image.new('RGBA', (width, height), '#FFFFFF')
    draw = ImageDraw.Draw(img)
    
    # Fonts
    try:
        title_font = ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", 60)
        subtitle_font = ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", 30)
        name_font = ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", 80) # bold might be better, relying on default
        stat_label_font = ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", 24)
        stat_value_font = ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", 72)
        score_font = ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", 100)
        meme_font = ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", 40)
        footer_font = ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", 24)
        stamp_font = ImageFont.truetype("/System/Library/Fonts/Impact.ttf", 100)
    except IOError:
        # Fallback if standard mac fonts aren't accessible easily
        title_font = ImageFont.load_default()
        subtitle_font = ImageFont.load_default()
        name_font = ImageFont.load_default()
        stat_label_font = ImageFont.load_default()
        stat_value_font = ImageFont.load_default()
        score_font = ImageFont.load_default()
        meme_font = ImageFont.load_default()
        footer_font = ImageFont.load_default()
        stamp_font = ImageFont.load_default()

    # Layout colors
    score_color = get_color_for_score(score, hist_scores)
    
    # --- HEADER ---
    draw.rectangle([0, 0, width, 180], fill="#111111")
    draw.text((60, 50), title_text, fill="#FFFFFF", font=title_font)
    draw.text((60, 120), severity_text, fill="#AAAAAA", font=subtitle_font)
    
    # --- PLAYER GRAPHICS ---
    # Team Logo Background
    team_logo = get_team_logo(row['TEAM_ABBREVIATION'])
    team_logo = team_logo.resize((400, 400), Image.Resampling.LANCZOS)
    
    # Put a subtle grey circle behind the logo
    logo_center = (360, 480)
    draw.ellipse([logo_center[0]-220, logo_center[1]-220, logo_center[0]+220, logo_center[1]+220], fill="#F5F5F5")
    
    # Paste logo centrally
    img.alpha_composite(team_logo, (logo_center[0] - 200, logo_center[1] - 200))
    
    # Player Headshot covering it
    headshot = fetch_image(row['HEADSHOT_URL'])
    hs_ratio = headshot.width / headshot.height
    hs_height = 450
    hs_width = int(hs_height * hs_ratio)
    headshot = headshot.resize((hs_width, hs_height), Image.Resampling.LANCZOS)
    
    hs_x = logo_center[0] - (hs_width // 2) + 40
    hs_y = logo_center[1] - (hs_height // 2) + 20
    img.alpha_composite(headshot, (hs_x, hs_y))
    
    # --- BIG SCORE PILL ---
    pill_w = 280
    pill_h = 120
    pill_x = width - pill_w - 60
    pill_y = 240
    draw_rounded_rectangle(draw, [pill_x, pill_y, pill_x + pill_w, pill_y + pill_h], 20, score_color)
    
    # Pill Label
    draw.text((pill_x + pill_w//2, pill_y - 25), pill_label, fill="#888888", font=stat_label_font, anchor="mm")
    
    if score < 0:
        score_str = f"+{score * -1:.1f}"
    else:
        score_str = f"{score:.1f}"
        
    brightness = (score_color[0] * 299 + score_color[1] * 587 + score_color[2] * 114) / 1000
    text_color = "#FFFFFF" if brightness < 128 else "#111111"
    
    try:
        draw.text((pill_x + pill_w//2, pill_y + pill_h//2), score_str, fill=text_color, font=score_font, anchor="mm", stroke_width=2, stroke_fill="#111111")
    except TypeError:
        draw.text((pill_x + pill_w//2, pill_y + pill_h//2), score_str, fill=text_color, font=score_font, anchor="mm")

    # --- PLAYER NAME ---
    name_str = row['PLAYER_NAME'].upper()
    try:
        bbox = draw.textbbox((0, 0), name_str, font=name_font)
        name_w = bbox[2] - bbox[0]
    except AttributeError:
        name_w = draw.textsize(name_str, font=name_font)[0]
    
    # Check if name is too long, shrink if necessary (rough estimation)
    display_font = name_font
    if name_w > width - pill_w - 150:
        try:
            display_font = ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", 60)
        except IOError:
            pass

    draw.text((60, 240), name_str, fill="#111111", font=display_font)
    draw.text((60, 330), f"{row['TEAM_ABBREVIATION']} | {row['MATCHUP']}", fill="#666666", font=subtitle_font)
    
    # --- RUBBER STAMP STATS ---
    if report_type == "ethical":
        if rank < 100:
            stamp_word = "PURE HOOPER"
        elif score < -5:
            stamp_word = "ETHICAL BUCKETS"
        else:
            stamp_word = "CLEAN GAME"
    else:
        if rank < 100:
            stamp_word = "WAR CRIMES"
        elif row['FGA'] < 10 and row['FTA'] > 15:
            stamp_word = "FOUL MERCHANT"
        elif score > 30:
            stamp_word = "INVESTIGATE"
        else:
            stamp_word = "UNWATCHABLE"
    
    # --- STATS BOXES ---
    stat_y = 750
    box_w = 280
    box_h = 160
    gap = 40
    start_x = (width - (3 * box_w + 2 * gap)) // 2
    
    stats_to_show = [
        ("FREE THROWS", f"{row['FTM']}/{row['FTA']}", score_color),
        ("FIELD GOALS", f"{row['FGM']}/{row['FGA']}", "#F5F5F5"),
        ("TOTAL POINTS", f"{row['PTS']}", "#F5F5F5")
    ]
    
    for i, (label, val, bg_col) in enumerate(stats_to_show):
        bx = start_x + i * (box_w + gap)
        # Background
        draw_rounded_rectangle(draw, [bx, stat_y, bx + box_w, stat_y + box_h], 15, bg_col)
        # Value
        v_col = "#111111"
        if bg_col == score_color and text_color == "#FFFFFF":
            v_col = "#FFFFFF"
            
        try:
            draw.text((bx + box_w//2, stat_y + 85), val, fill=v_col, font=stat_value_font, anchor="mm", stroke_width=1, stroke_fill="#111111" if v_col=="#FFFFFF" else None)
        except TypeError:
            draw.text((bx + box_w//2, stat_y + 85), val, fill=v_col, font=stat_value_font, anchor="mm")
            
        # Label
        l_col = "#FFFFFF" if v_col == "#FFFFFF" else "#666666"
        draw.text((bx + box_w//2, stat_y + 25), label, fill=l_col, font=stat_label_font, anchor="mm")

    # --- RUBBER STAMP ---
    # We stamp it over the headshot area
    draw_stamp(img, stamp_word, (380, 520), stamp_font, color=stamp_color, angle=25)

    # --- FOOTER (HISTORICAL CONTEXT) ---
    footer_bg = "#111111"
    draw.rectangle([0, height-100, width, height], fill=footer_bg)
    
    rank_str = f"{rank:,}"
    total_str = f"{total_historical:,}"
    
    # Formatting the suffix correctly (st, nd, rd, th)
    def ordinal(n):
        if 11 <= (n % 100) <= 13: return str(n) + 'TH'
        return str(n) + {1: 'ST', 2: 'ND', 3: 'RD'}.get(n % 10, 'TH')
        
    context_str = f"THIS RANKS AS THE {ordinal(rank)} MOST {footer_word} GAME IN NBA HISTORY (OUT OF {total_str})"
    draw.text((width//2, height-50), context_str, fill="#F5F5F5", font=footer_font, anchor="mm")
    
    # Save as RGB to drop alpha for JPEG/PNG
    final_img = img.convert("RGB")
    final_img.save(output_path)
    print(f"Player graphic saved to {output_path}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate nightly Unethical Player Graphic")
    parser.add_argument('--date', type=str, help='Date to fetch (YYYY-MM-DD).')
    parser.add_argument('--type', type=str, choices=['unethical', 'ethical'], default='unethical', help='Type of report to generate')
    args = parser.parse_args()
    
    if args.date:
        target_date = datetime.strptime(args.date, '%Y-%m-%d')
    else:
        target_date = datetime.now() - timedelta(days=1)
        
    date_formatted = target_date.strftime('%Y_%m_%d')
    date_display = target_date.strftime('%b %d, %Y')
    
    # Ensure output directory exists
    output_dir = "output/player_cards"
    os.makedirs(output_dir, exist_ok=True)
    
    if args.type == "ethical":
        csv_file = f"data/top10_ethical_{date_formatted}.csv"
        output = os.path.join(output_dir, f"player_card_ethical_{date_formatted}.png")
    else:
        csv_file = f"data/top10_unethical_{date_formatted}.csv"
        output = os.path.join(output_dir, f"player_card_unethical_{date_formatted}.png")
        
    hist_csv_file = "data/historical_unethical_games.csv"
    
    if not os.path.exists(csv_file):
        print(f"Data file {csv_file} not found. Did you run collect_nightly_data.py?")
    else:
        generate_player_card(csv_file, hist_csv_file, output, date_display, report_type=args.type)
