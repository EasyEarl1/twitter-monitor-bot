# Quick Setup Guide

## 🚀 Your Twitter Monitoring System is Ready!

The system is installed and working. Here's how to get the best results:

## Option 1: TwitterAPI.io (Recommended)

### Why TwitterAPI.io?
- **Much cheaper** than Twitter's official API ($0.15 per 1,000 tweets)
- **More reliable** than web scraping
- **Real-time data** access
- **No authentication hassles**

### Setup Steps:

1. **Sign up at [TwitterAPI.io](https://twitterapi.io)**
   - Get your free $0.10 trial credits
   - No credit card required initially

2. **Get your API key**
   - Go to your dashboard
   - Copy your API key

3. **Configure the system**
   ```bash
   # Create .env file
   echo TWITTERAPI_IO_KEY=your_api_key_here > .env
   ```

4. **Test with API**
   ```bash
   python monitor.py --mode once --account elonmusk --api
   ```

## Option 2: Web Scraping (Free but Limited)

The system already includes web scraping as a fallback, but it has limitations:
- Twitter blocks many scraping attempts
- Rate limits are very conservative
- Data quality may be limited

## Quick Start Commands

### 1. Monitor All Accounts (with API)
```bash
python monitor.py --mode once --api
```

### 2. Run Outlier Analysis
```bash
python monitor.py --mode analysis --days 7
```

### 3. Start the Dashboard
```bash
python run_dashboard.py
```
Then open: http://localhost:8050

### 4. Continuous Monitoring
```bash
python monitor.py --mode schedule --api
```

## Cost Estimation

With TwitterAPI.io:
- **5 accounts, hourly monitoring**: ~$12/month
- **10 accounts, hourly monitoring**: ~$24/month
- **Much cheaper** than Twitter's official API ($100+/month)

## Next Steps

1. **Set up TwitterAPI.io** for reliable data
2. **Customize accounts** in `config.py`
3. **Run initial monitoring** to collect data
4. **Launch dashboard** to view results
5. **Set up scheduled monitoring** for continuous tracking

The system will automatically detect outliers like:
- Unusual tweet volume spikes
- Viral tweets with high engagement
- Posts at unusual times
- Changes in content patterns

Enjoy your new Twitter monitoring system! 🎉
