#!/usr/bin/env python3
"""Quick test of the API client"""

from twitter_api_client import TwitterAPIClient
from database import TwitterDatabase
import config

def test_api():
    print("🧪 Testing API client...")
    
    # Initialize components
    db = TwitterDatabase()
    client = TwitterAPIClient(config.TWITTERAPI_IO_KEY)
    
    # Test with one account
    username = "ytavision"
    print(f"Testing with @{username}...")
    
    # Add account
    account_id = db.add_account(username, f"@{username}")
    print(f"✅ Added @{username} to database (ID: {account_id})")
    
    # Collect tweets
    tweets_collected = client.monitor_account(username)
    print(f"✅ Collected {tweets_collected} tweets")
    
    # Check what we got
    tweets_df = db.get_tweets_by_account(username, limit=5)
    if not tweets_df.empty:
        print(f"📊 Sample tweets:")
        for _, tweet in tweets_df.head(3).iterrows():
            print(f"  @{tweet['username']}: {tweet['content'][:60]}...")
    else:
        print("❌ No tweets found in database")
    
    print("✅ Test complete!")

if __name__ == "__main__":
    test_api()

