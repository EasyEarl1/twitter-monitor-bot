#!/usr/bin/env python3
"""Test dashboard data display"""

from database import TwitterDatabase
import pandas as pd

def test_dashboard_data():
    print("🧪 Testing dashboard data display...")
    
    db = TwitterDatabase()
    
    # Test get_recent_tweets
    print("📝 Testing get_recent_tweets...")
    tweets_df = db.get_recent_tweets(limit=10)
    
    if tweets_df.empty:
        print("❌ No tweets found in database")
        print("💡 Run 'python collect_sample_data.py' to collect some data")
        return
    
    print(f"✅ Found {len(tweets_df)} tweets")
    print("📊 Sample data:")
    print(tweets_df[['username', 'content', 'timestamp']].head(3).to_string())
    
    # Test get_tweets_by_account
    print("\n📝 Testing get_tweets_by_account...")
    accounts = db.get_all_accounts()
    
    for account in accounts:
        if account['tweet_count'] > 0:
            username = account['username']
            user_tweets = db.get_tweets_by_account(username, limit=3)
            print(f"  @{username}: {len(user_tweets)} tweets")
            if not user_tweets.empty:
                print(f"    Sample: {user_tweets.iloc[0]['content'][:50]}...")
    
    print("\n✅ Dashboard should be able to display this data!")

if __name__ == "__main__":
    test_dashboard_data()

