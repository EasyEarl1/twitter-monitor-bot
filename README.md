# Twitter Monitoring Dashboard

A comprehensive tool for monitoring Twitter accounts and detecting outliers in their activity patterns. This system can work with both the TwitterAPI.io service (cost-effective alternative to Twitter's official API) and web scraping methods.

## Features

- **Multi-account monitoring**: Track multiple Twitter accounts simultaneously
- **Outlier detection**: Identify unusual patterns in tweet volume, engagement, timing, and content
- **Interactive dashboard**: Web-based dashboard with charts and detailed analysis
- **Flexible data sources**: Use TwitterAPI.io or web scraping
- **Automated scheduling**: Continuous monitoring with configurable intervals
- **Data persistence**: SQLite database for storing historical data

## Installation

1. **Clone or download the project files**

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure the system**:
   - Copy `env_example.txt` to `.env`
   - Edit `.env` to add your TwitterAPI.io key (optional)
   - Modify `config.py` to add the Twitter accounts you want to monitor

## Configuration

### TwitterAPI.io Setup (Recommended)

1. Sign up at [TwitterAPI.io](https://twitterapi.io)
2. Get your API key from the dashboard
3. Add it to your `.env` file:
   ```
   TWITTERAPI_IO_KEY=your_api_key_here
   ```

### Account Configuration

Edit `config.py` to specify which accounts to monitor:

```python
TWITTER_ACCOUNTS = [
    "elonmusk",
    "sundarpichai", 
    "tim_cook",
    "satyanadella",
    "jeffbezos"
]
```

## Usage

### 1. Run a Single Monitoring Cycle

```bash
python monitor.py --mode once
```

### 2. Run Outlier Analysis Only

```bash
python monitor.py --mode analysis --days 7
```

### 3. Start Continuous Monitoring

```bash
python monitor.py --mode schedule
```

### 4. Launch the Dashboard

```bash
python run_dashboard.py
```

Then open your browser to `http://localhost:8050`

### 5. Monitor Specific Account

```bash
python monitor.py --mode once --account elonmusk
```

## Dashboard Features

The dashboard provides several views:

- **Outliers Tab**: Shows detected outliers with severity ratings and details
- **Account Metrics**: Tweet volume and engagement trends by account
- **Engagement Analysis**: Detailed engagement metrics and trends
- **Content Analysis**: Content length, hashtag usage, and other content patterns

## Outlier Detection

The system detects several types of outliers:

1. **Volume Outliers**: Unusual tweet frequency
2. **Engagement Outliers**: Tweets with unusually high/low engagement
3. **Temporal Outliers**: Posts at unusual times
4. **Content Outliers**: Changes in content patterns (hashtags, mentions, URLs)
5. **Sentiment Outliers**: Sudden changes in sentiment patterns

## Data Sources

### TwitterAPI.io (Recommended)
- **Cost**: $0.15 per 1,000 tweets
- **Reliability**: High
- **Rate limits**: Generous
- **Data quality**: Excellent

### Web Scraping (Fallback)
- **Cost**: Free
- **Reliability**: Variable (depends on Twitter's anti-bot measures)
- **Rate limits**: Must be conservative
- **Data quality**: Good but limited

## File Structure

```
├── config.py              # Configuration settings
├── database.py            # Database operations
├── twitter_scraper.py     # Web scraping implementation
├── twitter_api_client.py  # TwitterAPI.io client
├── outlier_detector.py    # Outlier detection algorithms
├── dashboard.py           # Web dashboard
├── monitor.py             # Main monitoring system
├── run_dashboard.py       # Dashboard launcher
├── requirements.txt       # Python dependencies
└── README.md             # This file
```

## Configuration Options

Key settings in `config.py`:

- `TWITTER_ACCOUNTS`: List of accounts to monitor
- `MONITORING_INTERVAL`: Seconds between monitoring cycles
- `OUTLIER_THRESHOLD`: Standard deviations for outlier detection
- `DATA_RETENTION_DAYS`: How long to keep historical data

## Troubleshooting

### Common Issues

1. **No data in dashboard**: Run monitoring first with `python monitor.py --mode once`
2. **API errors**: Check your TwitterAPI.io key and account balance
3. **Scraping failures**: Twitter may be blocking requests; try using API instead
4. **Database errors**: Ensure you have write permissions in the project directory

### Logs

Check `twitter_monitor.log` for detailed error messages and monitoring activity.

## Cost Estimation

With TwitterAPI.io:
- Monitoring 5 accounts every hour
- ~50 tweets per account per day
- Cost: ~$0.40 per day ($12 per month)

This is significantly cheaper than Twitter's official API which can cost hundreds of dollars per month.

## Legal and Ethical Considerations

- Respect Twitter's Terms of Service
- Use reasonable rate limits
- Consider privacy implications
- Use data responsibly

## Contributing

Feel free to submit issues, feature requests, or pull requests to improve the system.

## License

This project is for educational and research purposes. Please ensure compliance with Twitter's Terms of Service and applicable laws.
