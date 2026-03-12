import os
import time
import json
import random
import tweepy
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# CONFIGURATION & LIMITS
LIMITS = {
    'hour': {'replies': 5, 'likes': 10, 'retweets': 2},
    'day': {'replies': 40, 'likes': 100, 'retweets': 15}
}

KEYWORDS = ["NBA", "free throws", "foul bait", "flop", "refs", "Giannis", "Embiid", "SGA", "Harden"]
COUNTER_FILE = "data/engagement_counters.json"

PHRASES = [
    "Ethical Hoops Committee disagrees.",
    "Investigate this man immediately 🕵️‍♂️",
    "The league has a problem 🚨",
    "A true merchant of the highest order 🏛️",
    "Absolute cinema. Disgusting. 🍿",
    "The whistle is his best friend 🤝",
    "Haram hoops in broad daylight 🚫",
    "Real hoops is back 🕊️",
    "Nature is healing 🌿",
    "Honest buckets only 💎",
    "Protect this man at all costs 🛡️",
    "Pure hooper energy 🔋",
    "Ethics Committee verified pure hoop.",
    "Not on the Ethical Hoops Committee's watch."
]

def load_counters():
    if os.path.exists(COUNTER_FILE):
        try:
            with open(COUNTER_FILE, 'r') as f:
                data = json.load(f)
                # Check if reset needed (new day)
                last_reset = datetime.fromisoformat(data.get('last_reset', datetime.now().isoformat()))
                if last_reset.date() < datetime.now().date():
                    return reset_counters()
                return data
        except Exception:
            return reset_counters()
    return reset_counters()

def reset_counters():
    data = {
        'last_reset': datetime.now().isoformat(),
        'counts': {
            'day': {'replies': 0, 'likes': 0, 'retweets': 0},
            'hour': {'replies': 0, 'likes': 0, 'retweets': 0, 'timestamp': datetime.now().isoformat()}
        }
    }
    save_counters(data)
    return data

def save_counters(data):
    os.makedirs('data', exist_ok=True)
    with open(COUNTER_FILE, 'w') as f:
        json.dump(data, f, indent=4)

def check_limits(action, state):
    counts = state['counts']
    # Check hourly timestamp
    hour_start = datetime.fromisoformat(counts['hour']['timestamp'])
    if (datetime.now() - hour_start).total_seconds() > 3600:
        counts['hour'] = {'replies': 0, 'likes': 0, 'retweets': 0, 'timestamp': datetime.now().isoformat()}
        save_counters(state)
    
    if counts['day'][action] >= LIMITS['day'][action]:
        print(f"Daily limit reached for {action}")
        return False
    if counts['hour'][action] >= LIMITS['hour'][action]:
        print(f"Hourly limit reached for {action}")
        return False
    return True

def increment_counter(action, state):
    state['counts']['day'][action] += 1
    state['counts']['hour'][action] += 1
    save_counters(state)

def get_twitter_client():
    api_key = os.getenv("TWITTER_API_KEY")
    api_secret = os.getenv("TWITTER_API_SECRET")
    access_token = os.getenv("TWITTER_ACCESS_TOKEN")
    access_token_secret = os.getenv("TWITTER_ACCESS_TOKEN_SECRET")
    bearer_token = os.getenv("TWITTER_BEARER_TOKEN")
    
    client = tweepy.Client(
        bearer_token=bearer_token,
        consumer_key=api_key,
        consumer_secret=api_secret,
        access_token=access_token,
        access_token_secret=access_token_secret,
        wait_on_rate_limit=True
    )
    # v1.1 for media
    auth = tweepy.OAuth1UserHandler(api_key, api_secret, access_token, access_token_secret)
    api_v1 = tweepy.API(auth)
    
    return client, api_v1

def find_contextual_graphic(text):
    player_cards_dir = "output/player_cards"
    if not os.path.exists(player_cards_dir):
        return None
    
    players = {
        "giannis": "Giannis Antetokounmpo",
        "embiid": "Joel Embiid",
        "sga": "Shai Gilgeous-Alexander",
        "tatum": "Jayson Tatum",
        "zion": "Zion Williamson",
        "harden": "James Harden",
        "butler": "Jimmy Butler"
    }
    
    text_lower = text.lower()
    for key, name in players.items():
        if key in text_lower or name.lower() in text_lower:
            pattern = name.replace(" ", "_")
            cards = [f for f in os.listdir(player_cards_dir) if pattern in f or key in f.lower()]
            if cards:
                cards.sort(reverse=True)
                return os.path.join(player_cards_dir, cards[0])
    return None

def run_growth_cycle(dry_run=True):
    client, api_v1 = get_twitter_client()
    state = load_counters()
    
    search_keywords = random.sample(KEYWORDS, min(5, len(KEYWORDS)))
    query = f"({' OR '.join(search_keywords)}) -is:retweet lang:en"
    print(f"🔍 Searching: {query}")
    
    try:
        tweets = client.search_recent_tweets(
            query=query, 
            tweet_fields=['author_id', 'text', 'public_metrics'],
            user_fields=['public_metrics', 'username'],
            expansions=['author_id'],
            max_results=20
        )
        
        if not tweets.data:
            print("No new tweets found.")
            return

        users = {u.id: u for u in tweets.includes['users']}
        
        for tweet in tweets.data:
            user = users.get(tweet.author_id)
            if not user: continue
            
            followers = user.public_metrics['followers_count']
            
            if not (5000 <= followers <= 500000):
                continue
                
            print(f"\n--- Targeted Tweet from @{user.username} ({followers:,} followers) ---")
            print(f"Content: {tweet.text[:100]}...")
            
            # 1. Like
            if check_limits('likes', state):
                print("Action: Liking...")
                if not dry_run: client.like(tweet.id)
                increment_counter('likes', state)
            
            # 2. Retweet
            if check_limits('retweets', state) and random.random() < 0.2:
                print("Action: Retweeting...")
                if not dry_run: client.retweet(tweet.id)
                increment_counter('retweets', state)
                
            # 3. Reply
            if check_limits('replies', state):
                phrase = random.choice(PHRASES)
                graphic = find_contextual_graphic(tweet.text)
                
                print(f"Action: Replying with '{phrase}'" + (f" and graphic {graphic}" if graphic else ""))
                
                if not dry_run:
                    media_ids = []
                    if graphic:
                        try:
                            media = api_v1.media_upload(graphic)
                            media_ids = [media.media_id]
                        except Exception as me:
                            print(f"Media upload failed: {me}")
                    
                    client.create_tweet(
                        text=phrase,
                        in_reply_to_tweet_id=tweet.id,
                        media_ids=media_ids if media_ids else None
                    )
                increment_counter('replies', state)
                
            if not dry_run:
                time.sleep(random.randint(5, 15))

    except Exception as e:
        print(f"Error in growth cycle: {e}")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--live', action='store_true', help='Perform actual API actions')
    args = parser.parse_args()
    
    run_growth_cycle(dry_run=not args.live)
