import pandas as pd
import numpy as np
import requests
from io import BytesIO
from PIL import Image, ImageDraw, ImageOps
import matplotlib.pyplot as plt
from matplotlib.offsetbox import OffsetImage, AnnotationBbox
import matplotlib.patheffects as pe
import os
import argparse
from datetime import datetime, timedelta
from scipy import stats

def fetch_image(url):
    try:
        response = requests.get(url)
        response.raise_for_status()
        return Image.open(BytesIO(response.content)).convert("RGBA")
    except Exception as e:
        return Image.new("RGBA", (100, 100), (200, 200, 200, 255))

def make_circle_avatar(img, size=(120, 120)):
    """Creates a high-quality circular crop of an image."""
    # 1. Square crop centered on the face/center
    w, h = img.size
    min_dim = min(w, h)
    left = (w - min_dim) / 2
    top = (h - min_dim) / 2
    right = (w + min_dim) / 2
    bottom = (h + min_dim) / 2
    img = img.crop((left, top, right, bottom))
    
    # 2. Resize to target size with high-quality resampling
    img = img.resize(size, Image.Resampling.LANCZOS)
    
    # 3. Create radial mask
    mask = Image.new('L', size, 0)
    draw_mask = ImageDraw.Draw(mask)
    draw_mask.ellipse((0, 0, size[0], size[1]), fill=255)
    
    # 4. Apply mask
    output = Image.new('RGBA', size, (255, 255, 255, 0))
    output.paste(img, (0, 0), mask)
    
    # 5. Add a clean white/grey border for pop
    draw_border = ImageDraw.Draw(output)
    draw_border.ellipse((0, 0, size[0]-1, size[1]-1), outline="#FFFFFF", width=4)
    draw_border.ellipse((1, 1, size[0]-2, size[1]-2), outline="#DDDDDD", width=1)
    
    return output

def calculate_fta_from_score(fga, score, lftr):
    # Solves Unethical_Score_New = (FTA/FGA - LFTR) * (FTA + FGA) for FTA using quadratic formula
    # y = [-x*(1-L) + sqrt(x^2*(1+L)^2 + 4*T*x)] / 2
    # x = fga, y = fta, T = score, L = lftr
    
    a = 1
    b = fga * (1 - lftr)
    c = - (lftr * (fga**2) + score * fga)
    
    # b^2 - 4ac
    discriminant = (b**2) - (4 * a * c)
    
    # Since FTA must be positive, we only take the + root
    fta = (-b + np.sqrt(discriminant)) / (2 * a)
    
    return fta

def generate_recap_graph(all_csv_path, hist_csv_path, output_path, target_date_str):
    print("Loading data...")
    df = pd.read_csv(all_csv_path)
    hist_df = pd.read_csv(hist_csv_path)
    
    if len(df) == 0:
        print("No player data to graph.")
        return
        
    # Get LFTR from the daily data (if FGA and FTA > 0 somewhere)
    # Old Score = (FTA/FGA - LFTR) * FTA -> LFTR = FTA/FGA - OldScore/FTA
    sample_row = df[(df['FTA'] > 0) & (df['FGA'] > 0)].iloc[0]
    lftr = (sample_row['FTA'] / sample_row['FGA']) - (sample_row['Unethical_Score_Old'] / sample_row['FTA'])
    
    # Historical Thresholds
    hist_scores = hist_df['Unethical_Score_New'].values
    t_war_crimes = np.percentile(hist_scores, 98)     # Top 2%
    t_merchant = np.percentile(hist_scores, 90)       # Top 10%
    t_unethical = np.percentile(hist_scores, 50)      # Top 50%
    t_ethical = np.percentile(hist_scores, 10)        # Bottom 10%
    
    # Set up the plot
    plt.style.use('bmh') # Clean aesthetic baseline
    fig, ax = plt.subplots(figsize=(12, 12), dpi=150)
    fig.patch.set_facecolor('#FFFFFF')
    ax.set_facecolor('#FFFFFF')
    
    max_fga = max(25, df['FGA'].max() + 2)
    max_fta = max(25, df['FTA'].max() + 2)
    
    # Ensure axes are squared up slightly for readability
    ax.set_xlim(0, max_fga)
    ax.set_ylim(0, max_fta)
    
    # Plot grid
    ax.grid(True, linestyle='-', alpha=0.3, color='#CCCCCC')
    
    # Remove top and right spines
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#EEEEEE')
    ax.spines['bottom'].set_color('#EEEEEE')
    
    # Create x-values array for drawing regions
    x_vals = np.linspace(0.1, max_fga, 500)
    
    # Calculate the boundaries
    y_lftr = x_vals * lftr
    y_war_crimes = calculate_fta_from_score(x_vals, t_war_crimes, lftr)
    y_merchant = calculate_fta_from_score(x_vals, t_merchant, lftr)
    y_unethical = calculate_fta_from_score(x_vals, t_unethical, lftr)
    y_ethical = calculate_fta_from_score(x_vals, t_ethical, lftr)
    
    # Assign categories and select top 2 per category
    # Thresholds: 
    # War Crimes (Top 2% of history)
    # Foul Merchant (Top 10% of history)
    # Unethical (Score > 0 to 90th Pct)
    # Ethical (Score < 0 to 10th Pct)
    # Pure Hooper (Bottom 10% of history)
    
    def get_category(score):
        if score >= t_war_crimes: return "WAR CRIMES"
        if score >= t_merchant: return "FOUL MERCHANT"
        if score > 0: return "UNETHICAL"
        if score > t_ethical: return "ETHICAL"
        return "PURE HOOPER"
        
    df['category'] = df['Unethical_Score_New'].apply(get_category)
    
    # Redraw regions with better centering and saturation
    # Calculate boundaries relative to Score=0 (the LFTR line)
    y_zero = calculate_fta_from_score(x_vals, 0, lftr) # This SHOULD be same as y_lftr
    
    # Fill Regions
    # War Crimes (Deep Red)
    ax.fill_between(x_vals, y_war_crimes, max_fta * 2, color='#E74C3C', alpha=0.2, zorder=1)
    # Foul Merchant (Medium Red)
    ax.fill_between(x_vals, y_merchant, y_war_crimes, color='#E74C3C', alpha=0.12, zorder=1)
    # Unethical (Light Red) - Ends exactly at LFTR
    ax.fill_between(x_vals, y_zero, y_merchant, color='#E74C3C', alpha=0.06, zorder=1)
    
    # Ethical (Light Green) - Starts exactly at LFTR
    ax.fill_between(x_vals, y_ethical, y_zero, color='#2ECC71', alpha=0.06, zorder=1)
    # Pure Hooper (Medium Green)
    ax.fill_between(x_vals, 0, y_ethical, color='#2ECC71', alpha=0.15, zorder=1)
    
    # Draw LFTR Baseline prominently
    ax.plot(x_vals, y_lftr, color='#333333', linestyle='--', linewidth=2, alpha=0.8, zorder=2)
    
    # Labels for regions using PathEffects
    txt_kws = dict(fontsize=15, weight='black', alpha=0.9, ha='center', va='center',
                   path_effects=[pe.withStroke(linewidth=5, foreground="white")])
    
    ax.text(max_fga * 0.2, calculate_fta_from_score(max_fga * 0.2, t_war_crimes, lftr) + 3.5, 'WAR CRIMES', color='#C0392B', **txt_kws)
    ax.text(max_fga * 0.3, calculate_fta_from_score(max_fga * 0.3, t_merchant, lftr) + 2, 'FOUL MERCHANT', color='#E67E22', **txt_kws)
    ax.text(max_fga * 0.85, y_lftr[-1] + 2.5, 'UNETHICAL', color='#E74C3C', **txt_kws)
    ax.text(max_fga * 0.85, y_lftr[-1] - 2.5, 'ETHICAL', color='#2ECC71', **txt_kws)
    ax.text(max_fga * 0.7, calculate_fta_from_score(max_fga * 0.7, t_ethical, lftr) - 2.5, 'PURE HOOPER', color='#27AE60', **txt_kws)
    
    # LFTR Label
    ax.text(max_fga * 0.9, (max_fga * 0.9 * lftr) - 0.5, 'LEAGUE AVG', color='#111111', fontsize=12, weight='bold', alpha=0.7, rotation=np.degrees(np.arctan(lftr)))
    
    # Select top 2 per category based on extremity
    selected_players = []
    for cat in ["WAR CRIMES", "FOUL MERCHANT", "UNETHICAL", "ETHICAL", "PURE HOOPER"]:
        cat_df = df[df['category'] == cat].copy()
        if cat in ["WAR CRIMES", "FOUL MERCHANT", "UNETHICAL"]:
            cat_df = cat_df.sort_values(by='Unethical_Score_New', ascending=False)
        else:
            cat_df = cat_df.sort_values(by='Unethical_Score_New', ascending=True)
        selected_players.append(cat_df.head(2))
        
    plot_heads_df = pd.concat(selected_players).drop_duplicates(subset=['PLAYER_ID'])
    
    # Plot background dots for everyone else
    rest_df = df[~df['PLAYER_ID'].isin(plot_heads_df['PLAYER_ID'])]
    ax.scatter(rest_df['FGA'], rest_df['FTA'], color='#999999', alpha=0.5, s=45, edgecolors='white', linewidth=0.5, zorder=3)
    
    # Add Image Annotations
    print(f"Drawing {len(plot_heads_df)} high-quality player heads...")
    for idx, row in plot_heads_df.iterrows():
        img_raw = fetch_image(row['HEADSHOT_URL'])
        circle_img = make_circle_avatar(img_raw, size=(120, 120))
        
        imagebox = OffsetImage(circle_img, zoom=0.5, resample=True)
        imagebox.image.axes = ax
        
        ab = AnnotationBbox(
            imagebox, 
            (row['FGA'], row['FTA']),
            xycoords='data',
            frameon=False,
            zorder=10
        )
        ax.add_artist(ab)
        
    # Axis styling
    ax.set_xlabel('← SHOTS →', fontsize=14, weight='bold', color='#666666', labelpad=15)
    ax.set_ylabel('← FREE THROWS →', fontsize=14, weight='bold', color='#666666', labelpad=15)
    ax.tick_params(axis='both', which='major', labelsize=12, labelcolor='#888888')
    
    # Title & Subtitle using FigText for global alignment
    plt.figtext(0.08, 0.94, "NIGHTLY RECAP: ETHICS METRICS", fontsize=28, weight='heavy', color='#111111')
    plt.figtext(0.08, 0.91, f"{target_date_str.upper()} | Last night's foul baiters and pure buckets", fontsize=14, color='#666666')

    plt.tight_layout(rect=[0.05, 0.05, 0.95, 0.88])
    plt.savefig(output_path, dpi=150, format='png', transparent=False)
    print(f"Graph generated at {output_path}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate Nightly Recap Scatter Graph")
    parser.add_argument('--date', type=str, help='Date to fetch (YYYY-MM-DD).')
    args = parser.parse_args()
    
    if args.date:
        target_date = datetime.strptime(args.date, '%Y-%m-%d')
    else:
        target_date = datetime.now() - timedelta(days=1)
        
    date_formatted = target_date.strftime('%Y_%m_%d')
    date_display = target_date.strftime('%B %d, %Y')
    
    # Ensure output directory exists
    output_dir = "output/recap_graphs"
    os.makedirs(output_dir, exist_ok=True)
    
    csv_file = f"data/all_scores_{date_formatted}.csv"
    hist_csv_file = "data/historical_unethical_games.csv"
    output = os.path.join(output_dir, f"recap_graph_{date_formatted}.png")
    
    if not os.path.exists(csv_file):
        print(f"Data file {csv_file} not found. Did you run collect_nightly_data.py?")
    else:
        generate_recap_graph(csv_file, hist_csv_file, output, date_display)
