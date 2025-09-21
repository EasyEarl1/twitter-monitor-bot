import requests
import time
import json
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from database import TwitterDatabase
import config

class TwitterAPIClient:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.twitterapi.io"
        self.headers = {
            "x-api-key": api_key,
            "Content-Type": "application/json"
        }
        self.db = TwitterDatabase()
    
    def get_user_tweets_by_username(self, username: str, max_results: int = 20) -> List[Dict]:
        """Get recent tweets for a user by username"""
        url = f"{self.base_url}/twitter/user/last_tweets"
        
        params = {
            "userName": username,
            "max_results": max_results
        }
        
        try:
            print(f"Getting tweets for @{username}...")
            response = requests.get(url, headers=self.headers, params=params, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                tweets = data.get('data', {}).get('tweets', [])
                print(f"Found {len(tweets)} tweets for @{username}")
                return self._parse_tweets(tweets, username)
            elif response.status_code == 429:
                print(f"Rate limited for @{username}, waiting 60 seconds...")
                time.sleep(60)
                return self.get_user_tweets_by_username(username, max_results)
            elif response.status_code == 402:
                print(f"API credits exhausted for @{username}")
                return []
            else:
                print(f"Error getting tweets for @{username}: {response.status_code}")
                print(f"Response: {response.text}")
                return []
                
        except Exception as e:
            print(f"Exception getting tweets for @{username}: {e}")
            return []
    
    def _parse_tweets(self, tweets_data: List[Dict], username: str) -> List[Dict]:
        """Parse tweet data from API response"""
        parsed_tweets = []
        
        for i, tweet_data in enumerate(tweets_data):
            try:
                # Extract media information
                media_urls, media_types = self._extract_media(tweet_data)
                
                # Handle timestamp parsing more robustly
                created_at = tweet_data.get('created_at', '')
                if created_at and created_at.strip():
                    try:
                        # Try different timestamp formats
                        if 'T' in created_at:
                            timestamp = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                        else:
                            timestamp = datetime.strptime(created_at, '%Y-%m-%d %H:%M:%S')
                    except Exception as e:
                        print(f"Timestamp parsing error for tweet {i}: {e}, using current time")
                        timestamp = datetime.now()
                else:
                    # Use current time if no timestamp
                    timestamp = datetime.now()
                
                tweet = {
                    'tweet_id': tweet_data.get('id', f'tweet_{i}_{int(time.time())}'),
                    'content': tweet_data.get('text', ''),
                    'timestamp': timestamp,
                    'likes': tweet_data.get('likeCount', 0),
                    'retweets': tweet_data.get('retweetCount', 0),
                    'replies': tweet_data.get('replyCount', 0),
                    'quotes': tweet_data.get('quoteCount', 0),
                    'views': tweet_data.get('viewCount', 0),
                    'media_urls': media_urls,
                    'media_types': media_types
                }
                
                parsed_tweets.append(tweet)
                
            except Exception as e:
                print(f"Error parsing tweet {i}: {e}")
                continue
        
        return parsed_tweets
    
    def _extract_media(self, tweet_data: dict) -> Tuple[Optional[str], Optional[str]]:
        """Extract media URLs and types from tweet data"""
        media_urls = []
        media_types = []
        
        # Check for media in the tweet (extendedEntities.media)
        extended_entities = tweet_data.get('extendedEntities', {})
        media = extended_entities.get('media', [])
        if media:
            for item in media:
                media_url = item.get('media_url_https') or item.get('url')
                media_type = item.get('type', 'photo')
                
                if media_url:
                    media_urls.append(media_url)
                    media_types.append(media_type)
        
        # Check for quoted tweet media
        quoted_tweet = tweet_data.get('quotedTweet', {})
        if quoted_tweet:
            quoted_media = quoted_tweet.get('media', [])
            for item in quoted_media:
                media_url = item.get('url') or item.get('media_url_https') or item.get('media_url')
                media_type = item.get('type', 'photo')
                
                if media_url:
                    media_urls.append(media_url)
                    media_types.append(media_type)
        
        return '|'.join(media_urls) if media_urls else None, '|'.join(media_types) if media_types else None
    
    def monitor_account(self, username: str):
        """Monitor a specific account and store tweets"""
        print(f"Monitoring {username} via TwitterAPI.io...")
        
        # Get or create account in database
        account_id = self.db.get_account_id(username)
        if not account_id:
            account_id = self.db.add_account(username, f"@{username}")
            print(f"Added @{username} to database")
        
        # Get tweets from API
        tweets = self.get_user_tweets_by_username(username)
        
        # Store tweets in database
        stored_count = 0
        for tweet in tweets:
            try:
                self.db.add_tweet(
                    account_id=account_id,
                    tweet_id=tweet['tweet_id'],
                    content=tweet['content'],
                    timestamp=tweet['timestamp'],
                    likes=tweet['likes'],
                    retweets=tweet['retweets'],
                    replies=tweet['replies'],
                    quotes=tweet['quotes'],
                    views=tweet['views'],
                    media_urls=tweet['media_urls'],
                    media_types=tweet['media_types']
                )
                stored_count += 1
            except Exception as e:
                print(f"Error storing tweet: {e}")
                continue
        
        print(f"Monitored {username}: {len(tweets)} tweets found, {stored_count} stored")
        return stored_count