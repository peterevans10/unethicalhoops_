import os
import tweepy
from dotenv import load_dotenv

load_dotenv()

def test_text_tweet():
    api_key = os.getenv("TWITTER_API_KEY")
    api_secret = os.getenv("TWITTER_API_SECRET")
    access_token = os.getenv("TWITTER_ACCESS_TOKEN")
    access_token_secret = os.getenv("TWITTER_ACCESS_TOKEN_SECRET")

    print("--- Testing Text Tweet (v2) ---")
    
    try:
        client_v2 = tweepy.Client(
            consumer_key=api_key,
            consumer_secret=api_secret,
            access_token=access_token,
            access_token_secret=access_token_secret
        )
        # Random suffix to avoid duplicate tweet error
        import random
        num = random.randint(1000, 9999)
        text = f"Ethical Hoops Bot Connection Test #{num}"
        print(f"Attempting to post: '{text}'...")
        response = client_v2.create_tweet(text=text)
        print(f"✅ Success! Tweet ID: {response.data['id']}")
    except Exception as e:
        print(f"❌ Text Tweet Failed: {e}")
        print("\nPossible causes:")
        print("1. Your App permissions are set to 'Read' instead of 'Read and Write' in the Twitter Developer Portal.")
        print("2. 'OAuth 1.0a' is not enabled for this App.")
        print("3. You are reaching a rate limit or your account has restricted posting access.")

if __name__ == "__main__":
    test_text_tweet()
