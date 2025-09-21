#!/usr/bin/env python3
"""Check what data we have in the database"""

from database import TwitterDatabase
import config

def check_data():
    print("🔍 Checking database contents...")
    
    db = TwitterDatabase()
    
    # Check accounts
    accounts = db.get_all_accounts()
    print(f"\n📊 Accounts in database:")
    for account in accounts:
        print(f"  @{account['username']}: {account['tweet_count']} tweets")
    
    # Check recent tweets
    tweets_df = db.get_recent_tweets(limit=10)
    print(f"\n📝 Recent tweets:")
    if tweets_df.empty:
        print("  ❌ No tweets found!")
    else:
        for _, tweet in tweets_df.iterrows():
            print(f"  @{tweet['username']}: {tweet['content'][:60]}...")
    
    # Test API connection
    print(f"\n🔗 Testing API connection...")
    from twitter_api_client import TwitterAPIClient
    client = TwitterAPIClient(config.TWITTERAPI_IO_KEY)
    
    # Try to get tweets for one account
    username = "ytavision"
    tweets = client.get_user_tweets_by_username(username, 5)
    print(f"  API test for @{username}: {len(tweets)} tweets found")
    
    if tweets:
        print(f"  Sample tweet: {tweets[0]['content'][:60]}...")

if __name__ == "__main__":
    check_data()

