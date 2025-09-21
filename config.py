import os
from dotenv import load_dotenv

load_dotenv()

# Twitter accounts to monitor
TWITTER_ACCOUNTS = [
    "ytavision",
    "tim_cook", 
    "sundarpichai",
    "elonmusk",
    "satyanadella",
    "jeffbezos"
]

# Monitoring settings
MONITORING_INTERVAL = 3600  # seconds (1 hour)
DATA_RETENTION_DAYS = 30

# Database settings
DATABASE_PATH = "twitter_monitor.db"

# Web scraping settings
REQUEST_DELAY = 2  # seconds between requests
MAX_RETRIES = 3
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"

# Outlier detection settings
OUTLIER_THRESHOLD = 2.0  # standard deviations from mean
MIN_TWEETS_FOR_ANALYSIS = 10

# Dashboard settings
DASHBOARD_PORT = 8052
DASHBOARD_HOST = "127.0.0.1"

# TwitterAPI.io settings
TWITTERAPI_IO_KEY = os.getenv('TWITTERAPI_IO_KEY', '')
USE_API_PREFERRED = True  # Set to False to use scraping only

