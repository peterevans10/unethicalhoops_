import os
import tweepy
from dotenv import load_dotenv

# Load credentials from .env
load_dotenv()

def get_twitter_conn_v1(api_key, api_secret, access_token, access_token_secret) -> tweepy.API:
    """Get v1.1 connection for media uploads."""
    auth = tweepy.OAuth1UserHandler(api_key, api_secret, access_token, access_token_secret)
    return tweepy.API(auth)

def get_twitter_conn_v2(api_key, api_secret, access_token, access_token_secret) -> tweepy.Client:
    """Get v2 connection for posting tweets."""
    return tweepy.Client(
        consumer_key=api_key,
        consumer_secret=api_secret,
        access_token=access_token,
        access_token_secret=access_token_secret
    )

def post_report(text, image_paths):
    """Post a tweet with optional multiple images."""
    api_key = os.getenv("TWITTER_API_KEY")
    api_secret = os.getenv("TWITTER_API_SECRET")
    access_token = os.getenv("TWITTER_ACCESS_TOKEN")
    access_token_secret = os.getenv("TWITTER_ACCESS_TOKEN_SECRET")

    if not all([api_key, api_secret, access_token, access_token_secret]):
        print("Twitter credentials missing in .env file.")
        return None

    try:
        # V1.1 for media upload
        api_v1 = get_twitter_conn_v1(api_key, api_secret, access_token, access_token_secret)
        # V2 for tweeting
        client_v2 = get_twitter_conn_v2(api_key, api_secret, access_token, access_token_secret)

        media_ids = []
        for path in image_paths:
            if os.path.exists(path):
                print(f"Uploading {path}...")
                media = api_v1.media_upload(filename=path)
                media_ids.append(media.media_id)
            else:
                print(f"Image not found: {path}")

        print(f"Posting tweet: {text}")
        # Explicitly set user_auth=True to ensure OAuth 1.0a is used with the provided tokens
        response = client_v2.create_tweet(text=text, media_ids=media_ids if media_ids else None, user_auth=True)
        print(f"Tweet posted successfully! ID: {response.data['id']}")
        return response
    except tweepy.TweepyException as e:
        print(f"❌ Twitter API Error: {e}")
        if "403" in str(e):
            print("CRITICAL: This 403 Forbidden likely means your App has 'Read-only' permissions.")
            print("Please ensure 'Read and Write' is enabled AND you have REGENERATED your Access Tokens.")
        return None
    except Exception as e:
        print(f"❌ Unexpected Error: {e}")
        return None

if __name__ == "__main__":
    # Test block
    print("Twitter Poster utility loaded.")
