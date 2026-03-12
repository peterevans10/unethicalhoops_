import os
import tweepy
from dotenv import load_dotenv

load_dotenv()

def test_connection():
    api_key = os.getenv("TWITTER_API_KEY")
    api_secret = os.getenv("TWITTER_API_SECRET")
    access_token = os.getenv("TWITTER_ACCESS_TOKEN")
    access_token_secret = os.getenv("TWITTER_ACCESS_TOKEN_SECRET")

    print("--- Testing Twitter API Connection ---")
    
    try:
        print("1. Testing v1.1 authentication (Account Verify)...")
        auth = tweepy.OAuth1UserHandler(api_key, api_secret, access_token, access_token_secret)
        api_v1 = tweepy.API(auth)
        user = api_v1.verify_credentials()
        print(f"✅ Success! Connected as: @{user.screen_name}")
    except Exception as e:
        print(f"❌ V1.1 Failed: {e}")
        print("TIP: Check if 'OAuth 1.0a' is enabled in your Twitter App settings and if permissions are set to 'Read and Write'.")

    try:
        print("\n2. Testing v2 authentication (Client Me)...")
        client_v2 = tweepy.Client(
            consumer_key=api_key,
            consumer_secret=api_secret,
            access_token=access_token,
            access_token_secret=access_token_secret
        )
        me = client_v2.get_me()
        print(f"✅ Success! V2 ID: {me.data.id}")
    except Exception as e:
        print(f"❌ V2 Failed: {e}")
        print("TIP: Ensure your App has 'v2' access enabled and keys are correct.")

if __name__ == "__main__":
    test_connection()
