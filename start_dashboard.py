#!/usr/bin/env python3
"""Start the dashboard with initial data collection"""

import time
from twitter_api_client import TwitterAPIClient
from database import TwitterDatabase
import config

def start_dashboard():
    print("🚀 Starting Twitter Dashboard...")
    
    # Initialize components
    db = TwitterDatabase()
    client = TwitterAPIClient(config.TWITTERAPI_IO_KEY)
    
    # Check if we have any data
    accounts = db.get_all_accounts()
    total_tweets = sum(account['tweet_count'] for account in accounts)
    
    print(f"📊 Current status: {len(accounts)} accounts, {total_tweets} tweets")
    
    # If no data, collect some
    if total_tweets == 0:
        print("📥 No data found, collecting initial data...")
        
        for i, username in enumerate(config.TWITTER_ACCOUNTS[:2]):  # Just test with 2 accounts
            try:
                print(f"📱 Collecting data for @{username} ({i+1}/2)...")
                tweets_collected = client.monitor_account(username)
                print(f"✅ Collected {tweets_collected} tweets for @{username}")
                
                if i < 1:  # Don't delay after last account
                    time.sleep(10)
                    
            except Exception as e:
                print(f"❌ Error collecting data for @{username}: {e}")
                continue
    
    # Start the dashboard
    print(f"🌐 Starting dashboard on http://localhost:{config.DASHBOARD_PORT}")
    print("🔄 Press Ctrl+C to stop")
    
    # Import and run the dashboard
    from enhanced_dashboard import app
    app.run(debug=False, host=config.DASHBOARD_HOST, port=config.DASHBOARD_PORT)

if __name__ == "__main__":
    start_dashboard()

