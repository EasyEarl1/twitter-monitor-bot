import sqlite3
import pandas as pd
from datetime import datetime
from typing import Optional, List, Dict, Any

class TwitterDatabase:
    def __init__(self, db_path: str = "twitter_monitor.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize database tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Accounts table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                display_name TEXT,
                followers_count INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tweets table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tweets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                account_id INTEGER,
                tweet_id TEXT UNIQUE,
                content TEXT,
                timestamp TIMESTAMP,
                likes INTEGER DEFAULT 0,
                retweets INTEGER DEFAULT 0,
                replies INTEGER DEFAULT 0,
                quotes INTEGER DEFAULT 0,
                views INTEGER DEFAULT 0,
                media_urls TEXT,
                media_types TEXT,
                sentiment_score REAL,
                engagement_score REAL,
                relative_engagement_score REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (account_id) REFERENCES accounts (id)
            )
        ''')
        
        # Add new columns if they don't exist (for existing databases)
        try:
            cursor.execute('ALTER TABLE tweets ADD COLUMN engagement_score REAL')
        except sqlite3.OperationalError:
            pass  # Column already exists
        
        try:
            cursor.execute('ALTER TABLE tweets ADD COLUMN relative_engagement_score REAL')
        except sqlite3.OperationalError:
            pass  # Column already exists
        
        conn.commit()
        conn.close()
    
    def add_account(self, username: str, display_name: str = None) -> int:
        """Add a new account to monitor"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Use lowercase username for consistency
        username = username.lower()
        display_name = display_name or f"@{username}"
        
        cursor.execute('''
            INSERT OR IGNORE INTO accounts (username, display_name)
            VALUES (?, ?)
        ''', (username, display_name))
        
        # Get the account ID
        cursor.execute('SELECT id FROM accounts WHERE username = ?', (username,))
        result = cursor.fetchone()
        account_id = result[0] if result else None
        
        conn.commit()
        conn.close()
        
        return account_id
    
    def get_account_id(self, username: str) -> Optional[int]:
        """Get account ID by username"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        username = username.lower()  # Use lowercase for consistency
        
        cursor.execute('SELECT id FROM accounts WHERE username = ?', (username,))
        result = cursor.fetchone()
        
        conn.close()
        return result[0] if result else None
    
    def add_tweet(self, account_id: int, tweet_id: str, content: str, 
                  timestamp: datetime, likes: int = 0, retweets: int = 0, 
                  replies: int = 0, quotes: int = 0, views: int = 0,
                  media_urls: str = None, media_types: str = None, 
                  sentiment_score: float = None, engagement_score: float = None,
                  relative_engagement_score: float = None):
        """Add a tweet to the database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR IGNORE INTO tweets 
            (account_id, tweet_id, content, timestamp, likes, retweets, replies, 
             quotes, views, media_urls, media_types, sentiment_score, 
             engagement_score, relative_engagement_score)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (account_id, tweet_id, content, timestamp, likes, retweets, replies, 
              quotes, views, media_urls, media_types, sentiment_score,
              engagement_score, relative_engagement_score))
        
        conn.commit()
        conn.close()
    
    def update_engagement_scores(self, tweets_data: List[Dict[str, Any]]):
        """Update engagement scores for existing tweets"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for tweet_data in tweets_data:
            cursor.execute('''
                UPDATE tweets 
                SET engagement_score = ?, relative_engagement_score = ?
                WHERE tweet_id = ?
            ''', (tweet_data.get('engagement_score'), 
                  tweet_data.get('relative_engagement_score'),
                  tweet_data['tweet_id']))
        
        conn.commit()
        conn.close()
    
    def get_recent_tweets(self, limit: int = 100) -> pd.DataFrame:
        """Get recent tweets from all accounts"""
        conn = sqlite3.connect(self.db_path)
        
        query = '''
            SELECT 
                a.username,
                a.display_name,
                t.tweet_id,
                t.content,
                t.timestamp,
                t.likes,
                t.retweets,
                t.replies,
                t.quotes,
                t.views,
                t.media_urls,
                t.media_types,
                t.sentiment_score,
                t.engagement_score,
                t.relative_engagement_score
            FROM tweets t
            JOIN accounts a ON t.account_id = a.id
            ORDER BY t.timestamp DESC
            LIMIT ?
        '''
        
        df = pd.read_sql_query(query, conn, params=[limit])
        conn.close()
        
        if not df.empty:
            df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        return df
    
    def get_tweets_by_account(self, username: str, limit: int = 50) -> pd.DataFrame:
        """Get tweets for a specific account"""
        conn = sqlite3.connect(self.db_path)
        
        username = username.lower()  # Use lowercase for consistency
        
        query = '''
            SELECT 
                a.username,
                a.display_name,
                t.tweet_id,
                t.content,
                t.timestamp,
                t.likes,
                t.retweets,
                t.replies,
                t.quotes,
                t.views,
                t.media_urls,
                t.media_types,
                t.sentiment_score
            FROM tweets t
            JOIN accounts a ON t.account_id = a.id
            WHERE a.username = ?
            ORDER BY t.timestamp DESC
            LIMIT ?
        '''
        
        df = pd.read_sql_query(query, conn, params=[username, limit])
        conn.close()
        
        if not df.empty:
            df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        return df
    
    def get_all_accounts(self) -> List[Dict[str, Any]]:
        """Get all accounts with tweet counts"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT 
                a.id,
                a.username,
                a.display_name,
                COUNT(t.id) as tweet_count
            FROM accounts a
            LEFT JOIN tweets t ON a.id = t.account_id
            GROUP BY a.id, a.username, a.display_name
            ORDER BY tweet_count DESC
        ''')
        
        results = []
        for row in cursor.fetchall():
            results.append({
                'id': row[0],
                'username': row[1],
                'display_name': row[2],
                'tweet_count': row[3]
            })
        
        conn.close()
        return results
    
    def delete_all_data(self):
        """Delete all tweets and accounts from the database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('DELETE FROM tweets')
        cursor.execute('DELETE FROM accounts')
        
        conn.commit()
        conn.close()
        print("✅ All data deleted from database")