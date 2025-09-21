import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from datetime import datetime, timedelta
import re
from typing import List, Dict, Any

class TwitterOutlierDetector:
    def __init__(self, outlier_threshold: float = 1.5):  # Lowered from 2.0 to catch more outliers
        self.outlier_threshold = outlier_threshold
        self.scaler = StandardScaler()
        
        # Performance categories - expanded to include more outliers
        self.categories = {
            'exceptional': {'min_multiplier': 10.0, 'color': 'danger', 'icon': '🚀'},
            'outstanding': {'min_multiplier': 5.0, 'color': 'success', 'icon': '🏆'},
            'above_average': {'min_multiplier': 3.0, 'color': 'primary', 'icon': '⭐'},
            'good': {'min_multiplier': 2.0, 'color': 'info', 'icon': '📊'},
            'average': {'min_multiplier': 1.5, 'color': 'secondary', 'icon': '📈'},
            'below_average': {'min_multiplier': 1.0, 'color': 'warning', 'icon': '📉'}
        }
    
    def calculate_engagement_score(self, tweet: Dict[str, Any]) -> float:
        """Calculate weighted engagement score"""
        likes = tweet.get('likes', 0)
        retweets = tweet.get('retweets', 0)
        replies = tweet.get('replies', 0)
        quotes = tweet.get('quotes', 0)
        views = tweet.get('views', 0)
        
        # Weighted scoring (retweets are more valuable than likes)
        score = (likes * 1.0 + 
                retweets * 3.0 + 
                replies * 2.0 + 
                quotes * 2.5 + 
                views * 0.01)
        
        return score
    
    def calculate_relative_engagement_score(self, tweets_df: pd.DataFrame) -> pd.DataFrame:
        """Calculate relative engagement scores (Z-scores) per account"""
        tweets_df = tweets_df.copy()
        tweets_df['engagement_score'] = tweets_df.apply(self.calculate_engagement_score, axis=1)
        
        # Calculate Z-scores per account
        relative_scores = []
        for username in tweets_df['username'].unique():
            user_tweets = tweets_df[tweets_df['username'] == username]
            if len(user_tweets) > 1:  # Need at least 2 tweets for Z-score
                mean_engagement = user_tweets['engagement_score'].mean()
                std_engagement = user_tweets['engagement_score'].std()
                
                if std_engagement > 0:
                    z_scores = (user_tweets['engagement_score'] - mean_engagement) / std_engagement
                else:
                    z_scores = pd.Series([0] * len(user_tweets), index=user_tweets.index)
                
                relative_scores.extend(z_scores.tolist())
            else:
                relative_scores.extend([0] * len(user_tweets))
        
        tweets_df['relative_engagement_score'] = relative_scores
        return tweets_df
    
    def calculate_performance_multiplier(self, engagement_score: float, user_mean: float) -> float:
        """Calculate how many times above average the engagement is"""
        if user_mean == 0:
            return 1.0
        return engagement_score / user_mean
    
    def categorize_performance(self, multiplier: float) -> Dict[str, Any]:
        """Categorize performance based on multiplier"""
        if multiplier >= self.categories['exceptional']['min_multiplier']:
            return self.categories['exceptional']
        elif multiplier >= self.categories['outstanding']['min_multiplier']:
            return self.categories['outstanding']
        elif multiplier >= self.categories['above_average']['min_multiplier']:
            return self.categories['above_average']
        elif multiplier >= self.categories['good']['min_multiplier']:
            return self.categories['good']
        elif multiplier >= self.categories['average']['min_multiplier']:
            return self.categories['average']
        else:
            return self.categories['below_average']
    
    def detect_engagement_outliers(self, tweets_df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Detect tweets with unusually high engagement"""
        outliers = []
        
        for username in tweets_df['username'].unique():
            user_tweets = tweets_df[tweets_df['username'] == username].copy()
            
            if len(user_tweets) < 3:  # Need at least 3 tweets for meaningful analysis
                continue
            
            # Calculate engagement scores
            user_tweets['engagement_score'] = user_tweets.apply(self.calculate_engagement_score, axis=1)
            
            # Calculate Z-score for this user's tweets
            mean_engagement = user_tweets['engagement_score'].mean()
            std_engagement = user_tweets['engagement_score'].std()
            
            if std_engagement > 0:
                z_scores = (user_tweets['engagement_score'] - mean_engagement) / std_engagement
                user_tweets['z_score'] = z_scores
                
                # Find outliers (Z-score > threshold) - lowered threshold catches more outliers
                outlier_tweets = user_tweets[z_scores > self.outlier_threshold]
                
                for _, tweet in outlier_tweets.iterrows():
                    # Calculate performance multiplier
                    multiplier = self.calculate_performance_multiplier(tweet['engagement_score'], mean_engagement)
                    category = self.categorize_performance(multiplier)
                    
                    outliers.append({
                        'type': 'engagement',
                        'username': username,
                        'tweet_id': tweet['tweet_id'],
                        'content': tweet['content'],
                        'timestamp': tweet['timestamp'],
                        'engagement_score': tweet['engagement_score'],
                        'z_score': tweet['z_score'],
                        'likes': tweet['likes'],
                        'retweets': tweet['retweets'],
                        'replies': tweet['replies'],
                        'quotes': tweet.get('quotes', 0),
                        'views': tweet.get('views', 0),
                        'performance_multiplier': multiplier,
                        'category': category,
                        'reason': f"{multiplier:.1f}x usual performance ({tweet['z_score']:.1f}σ above average)",
                        'severity': min(tweet['z_score'] / 2.0, 5.0)  # Cap at 5.0
                    })
        
        return outliers
    
    def detect_content_outliers(self, tweets_df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Detect tweets with unusual content patterns"""
        outliers = []
        
        for username in tweets_df['username'].unique():
            user_tweets = tweets_df[tweets_df['username'] == username].copy()
            
            if len(user_tweets) < 5:  # Need at least 5 tweets for content analysis
                continue
            
            # Analyze content patterns
            user_tweets['content_length'] = user_tweets['content'].str.len()
            user_tweets['hashtag_count'] = user_tweets['content'].str.count('#')
            user_tweets['mention_count'] = user_tweets['content'].str.count('@')
            user_tweets['url_count'] = user_tweets['content'].str.count('http')
            
            # Calculate averages
            avg_length = user_tweets['content_length'].mean()
            avg_hashtags = user_tweets['hashtag_count'].mean()
            avg_mentions = user_tweets['mention_count'].mean()
            avg_urls = user_tweets['url_count'].mean()
            
            # Find content outliers
            for _, tweet in user_tweets.iterrows():
                outlier_reasons = []
                severity = 0
                
                # Unusual length
                if tweet['content_length'] > avg_length * 2:
                    outlier_reasons.append("unusual_length")
                    severity += 1
                
                # Sudden hashtag usage
                if tweet['hashtag_count'] > avg_hashtags * 3 and avg_hashtags < 1:
                    outlier_reasons.append("sudden_hashtag_usage")
                    severity += 1
                
                # Sudden mention usage
                if tweet['mention_count'] > avg_mentions * 3 and avg_mentions < 1:
                    outlier_reasons.append("sudden_mention_usage")
                    severity += 1
                
                # Multiple URLs
                if tweet['url_count'] > avg_urls * 2 and tweet['url_count'] > 1:
                    outlier_reasons.append("multiple_urls")
                    severity += 1
                
                if outlier_reasons:
                    outliers.append({
                        'type': 'content',
                        'username': username,
                        'tweet_id': tweet['tweet_id'],
                        'content': tweet['content'],
                        'timestamp': tweet['timestamp'],
                        'reason': ', '.join(outlier_reasons),
                        'length': tweet['content_length'],
                        'hashtags': tweet['hashtag_count'],
                        'mentions': tweet['mention_count'],
                        'severity': min(severity, 5.0)
                    })
        
        return outliers
    
    def detect_temporal_outliers(self, tweets_df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Detect tweets posted at unusual times"""
        outliers = []
        
        for username in tweets_df['username'].unique():
            user_tweets = tweets_df[tweets_df['username'] == username].copy()
            
            if len(user_tweets) < 10:  # Need more tweets for temporal analysis
                continue
            
            # Extract hour of day
            user_tweets['hour'] = pd.to_datetime(user_tweets['timestamp']).dt.hour
            
            # Calculate typical posting hours
            hour_counts = user_tweets['hour'].value_counts()
            total_tweets = len(user_tweets)
            
            # Find unusual posting times (very few tweets at this hour)
            for _, tweet in user_tweets.iterrows():
                hour = tweet['hour']
                tweets_at_hour = hour_counts.get(hour, 0)
                percentage = tweets_at_hour / total_tweets
                
                # If less than 5% of tweets are at this hour, it's unusual
                if percentage < 0.05:
                    outliers.append({
                        'type': 'temporal',
                        'username': username,
                        'tweet_id': tweet['tweet_id'],
                        'content': tweet['content'],
                        'timestamp': tweet['timestamp'],
                        'reason': f"Unusual posting time ({hour:02d}:00)",
                        'hour': hour,
                        'percentage': percentage * 100,
                        'severity': min((0.05 - percentage) * 20, 3.0)
                    })
        
        return outliers
    
    def detect_all_outliers(self, tweets_df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Detect all types of outliers"""
        all_outliers = []
        
        # Ensure timestamp is datetime
        tweets_df['timestamp'] = pd.to_datetime(tweets_df['timestamp'], errors='coerce')
        tweets_df = tweets_df.dropna(subset=['timestamp'])
        
        if tweets_df.empty:
            return all_outliers
        
        # Detect different types of outliers
        all_outliers.extend(self.detect_engagement_outliers(tweets_df))
        all_outliers.extend(self.detect_content_outliers(tweets_df))
        all_outliers.extend(self.detect_temporal_outliers(tweets_df))
        
        # Sort by severity (highest first)
        all_outliers.sort(key=lambda x: x.get('severity', 0), reverse=True)
        
        return all_outliers
    
    def get_weekly_outliers_sorted(self, tweets_df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Get outliers from the past week, sorted by performance multiplier (highest first)"""
        # Filter to past week
        week_ago = datetime.now() - timedelta(days=7)
        tweets_df['timestamp'] = pd.to_datetime(tweets_df['timestamp'], errors='coerce')
        weekly_tweets = tweets_df[tweets_df['timestamp'] >= week_ago]
        
        if weekly_tweets.empty:
            return []
        
        # Detect all outliers
        all_outliers = self.detect_all_outliers(weekly_tweets)
        
        # Filter to only engagement outliers (they have performance multipliers)
        engagement_outliers = [o for o in all_outliers if o['type'] == 'engagement']
        
        # Sort by performance multiplier (highest first)
        engagement_outliers.sort(key=lambda x: x.get('performance_multiplier', 0), reverse=True)
        
        # Return ALL outliers (no limit)
        return engagement_outliers
    
    def get_weekly_performance_leaders(self, tweets_df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Get ALL tweets from the past week that are above average, sorted by performance multiplier"""
        # Filter to past week
        week_ago = datetime.now() - timedelta(days=7)
        tweets_df['timestamp'] = pd.to_datetime(tweets_df['timestamp'], errors='coerce')
        weekly_tweets = tweets_df[tweets_df['timestamp'] >= week_ago]
        
        if weekly_tweets.empty:
            return []
        
        performance_leaders = []
        
        for username in weekly_tweets['username'].unique():
            user_tweets = weekly_tweets[weekly_tweets['username'] == username].copy()
            
            if len(user_tweets) < 2:  # Need at least 2 tweets for comparison
                continue
            
            # Calculate engagement scores
            user_tweets['engagement_score'] = user_tweets.apply(self.calculate_engagement_score, axis=1)
            
            # Calculate mean engagement for this user
            mean_engagement = user_tweets['engagement_score'].mean()
            
            # Get ALL tweets that are above average (multiplier > 1.0)
            for _, tweet in user_tweets.iterrows():
                multiplier = self.calculate_performance_multiplier(tweet['engagement_score'], mean_engagement)
                
                if multiplier > 1.0:  # Above average performance
                    category = self.categorize_performance(multiplier)
                    
                    performance_leaders.append({
                        'type': 'engagement',
                        'username': username,
                        'tweet_id': tweet['tweet_id'],
                        'content': tweet['content'],
                        'timestamp': tweet['timestamp'],
                        'engagement_score': tweet['engagement_score'],
                        'likes': tweet['likes'],
                        'retweets': tweet['retweets'],
                        'replies': tweet['replies'],
                        'quotes': tweet.get('quotes', 0),
                        'views': tweet.get('views', 0),
                        'performance_multiplier': multiplier,
                        'category': category,
                        'reason': f"{multiplier:.1f}x usual performance",
                        'severity': min(multiplier - 1.0, 5.0)  # Cap at 5.0
                    })
        
        # Sort by performance multiplier (highest first)
        performance_leaders.sort(key=lambda x: x.get('performance_multiplier', 0), reverse=True)
        
        return performance_leaders

