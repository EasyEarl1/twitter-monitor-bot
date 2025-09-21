import sqlite3

conn = sqlite3.connect('twitter_monitor.db')
cursor = conn.cursor()

print("=== Tweets WITH media ===")
cursor.execute('''
    SELECT t.tweet_id, t.content, t.media_urls, a.username 
    FROM tweets t 
    JOIN accounts a ON t.account_id = a.id 
    WHERE t.media_urls IS NOT NULL AND t.media_urls != "" 
    LIMIT 5
''')
media_tweets = cursor.fetchall()
for row in media_tweets:
    print(f"ID: {row[0]}")
    print(f"Username: {row[3]}")
    print(f"Content: {row[1][:50]}...")
    print(f"Media: {row[2]}")
    print(f"URL: https://twitter.com/{row[3]}/status/{row[0]}")
    print("---")

print("\n=== Tweets WITHOUT media ===")
cursor.execute('''
    SELECT t.tweet_id, t.content, t.media_urls, a.username 
    FROM tweets t 
    JOIN accounts a ON t.account_id = a.id 
    WHERE (t.media_urls IS NULL OR t.media_urls = "") 
    LIMIT 5
''')
text_tweets = cursor.fetchall()
for row in text_tweets:
    print(f"ID: {row[0]}")
    print(f"Username: {row[3]}")
    print(f"Content: {row[1][:50]}...")
    print(f"Media: {row[2]}")
    print(f"URL: https://twitter.com/{row[3]}/status/{row[0]}")
    print("---")

conn.close()
