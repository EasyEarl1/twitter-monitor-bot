#!/usr/bin/env python3
"""Collect sample data for testing"""

from twitter_api_client import TwitterAPIClient
from database import TwitterDatabase
import config
import time

def collect_sample_data():
    print("📥 Collecting sample data...")
    
    # Initialize components
    db = TwitterDatabase()
    client = TwitterAPIClient(config.TWITTERAPI_IO_KEY)
    
    # Collect data for a couple of accounts
    test_accounts = ["ytavision", "tim_cook"]
    
    for username in test_accounts:
        try:
            print(f"\n📱 Collecting data for @{username}...")
            
            # Add account
            account_id = db.add_account(username, f"@{username}")
            print(f"✅ Added @{username} to database")
            
            # Collect tweets
            tweets_collected = client.monitor_account(username)
            print(f"✅ Collected {tweets_collected} tweets")
            
            time.sleep(5)  # Short delay
            
        except Exception as e:
            print(f"❌ Error with @{username}: {e}")
    
    # Check final results
    print("\n📊 Final Results:")
    accounts = db.get_all_accounts()
    for account in accounts:
        print(f"  @{account['username']}: {account['tweet_count']} tweets")
    
    total_tweets = sum(account['tweet_count'] for account in accounts)
    print(f"\n🎉 Total tweets collected: {total_tweets}")

if __name__ == "__main__":
    collect_sample_data()

