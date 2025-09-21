import dash
from dash import dcc, html, Input, Output, callback, State
import dash_bootstrap_components as dbc
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time

# Import our modules
from database import TwitterDatabase
from twitter_api_client import TwitterAPIClient
from outlier_detector import TwitterOutlierDetector
import config

# Initialize database and outlier detector
db = TwitterDatabase()
outlier_detector = TwitterOutlierDetector()

# Initialize the Dash app
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
app.title = "Twitter Monitor Dashboard"

def create_tweet_card(tweet, is_outlier=False):
    """Create individual tweet card with optional outlier highlighting"""
    timestamp_str = tweet['timestamp'].strftime('%Y-%m-%d %H:%M')
    
    # Media content
    media_content = []
    if pd.notna(tweet.get('media_urls')) and tweet.get('media_urls'):
        media_urls = tweet['media_urls'].split('|')
        media_types = tweet.get('media_types', '').split('|') if pd.notna(tweet.get('media_types')) else ['photo'] * len(media_urls)
        
        for url, media_type in zip(media_urls, media_types):
            if media_type == 'photo':
                media_content.append(
                    html.Img(src=url, className="tweet-media", 
                           style={'width': '100%', 'height': 'auto', 'borderRadius': '8px'})
                )
            elif media_type == 'video':
                media_content.append(
                    html.Div([
                        html.P("🎥 Video", style={'textAlign': 'center', 'padding': '20px', 'color': '#666'}),
                        html.A("View Video", href=url, target="_blank", 
                              style={'textAlign': 'center', 'display': 'block'})
                    ], className="tweet-media", 
                    style={'border': '1px dashed #ccc', 'borderRadius': '8px', 'padding': '10px'})
                )
    
    # Engagement metrics
    engagement = [
        html.Span(f"❤️ {tweet['likes']:,}"),
        html.Span(f"🔄 {tweet['retweets']:,}"),
        html.Span(f"💬 {tweet['replies']:,}"),
    ]
    
    if pd.notna(tweet.get('quotes')) and tweet.get('quotes', 0) > 0:
        engagement.append(html.Span(f"💬 {tweet['quotes']:,}"))
    
    if pd.notna(tweet.get('views')) and tweet.get('views', 0) > 0:
        engagement.append(html.Span(f"👁️ {tweet['views']:,}"))
    
    # Add engagement score if available
    relative_score = tweet.get('relative_engagement_score')
    if pd.notna(relative_score) and relative_score is not None:
        score_color = "success" if relative_score > 1.0 else "secondary"
        engagement.append(html.Span(f"📊 {relative_score:.1f}σ", className=f"badge badge-{score_color}"))
    
    # Determine card styling based on outlier status
    card_class = "tweet-card"
    card_style = {}
    
    if is_outlier:
        # Determine outlier type and styling
        if relative_score and relative_score > 2.0:
            # Engagement outlier
            card_class += " border-danger"
            card_style['border'] = '3px solid #dc3545'
            card_style['boxShadow'] = '0 0 10px rgba(220, 53, 69, 0.3)'
        else:
            # Content or temporal outlier
            card_class += " border-warning"
            card_style['border'] = '3px solid #ffc107'
            card_style['boxShadow'] = '0 0 10px rgba(255, 193, 7, 0.3)'
    
    # Create outlier badge if applicable
    outlier_badge = None
    if is_outlier:
        if relative_score and relative_score > 2.0:
            outlier_badge = html.Span("🔥 HIGH ENGAGEMENT", className="badge badge-danger position-absolute", 
                                    style={'top': '10px', 'right': '10px', 'zIndex': '10'})
        else:
            outlier_badge = html.Span("🚨 OUTLIER", className="badge badge-warning position-absolute", 
                                    style={'top': '10px', 'right': '10px', 'zIndex': '10'})
    
    return dbc.Col([
        dbc.Card([
            dbc.CardBody([
                html.Div([
                    html.H5(f"@{tweet['username']}", className="tweet-username"),
                    html.P(timestamp_str, className="tweet-timestamp"),
                    outlier_badge
                ], className="tweet-header position-relative"),
                
                html.P(tweet['content'], className="tweet-content"),
                
                html.Div(media_content) if media_content else html.Div(),
                
                html.Div(engagement, className="tweet-engagement"),
                
                # Add Twitter link - remove @ symbol if present
                username = tweet['username'].replace('@', '')
                tweet_url = f"https://twitter.com/{username}/status/{tweet['tweet_id']}"
                tweet_url_alt = f"https://x.com/{username}/status/{tweet['tweet_id']}"
                html.Div([
                    html.P([
                        "🔗 ",
                        html.A("View Tweet", href=tweet_url, target="_blank")
                    ], className="text-center"),
                    html.P([
                        "🔗 ",
                        html.A("View on X", href=tweet_url_alt, target="_blank")
                    ], className="text-center"),
                    html.P([
                        "Copy URL: ",
                        html.Code(tweet_url, style={'fontSize': '10px', 'backgroundColor': '#f8f9fa', 'padding': '2px 4px'})
                    ], className="text-center")
                ], className="mt-2")
            ])
        ], className=card_class, style=card_style)
    ], width=12, md=6, lg=4, xl=3)

def create_tweets_tab():
    """Create the recent tweets tab with outlier highlighting"""
    # Get recent tweets
    tweets_df = db.get_recent_tweets(limit=50)
    
    if tweets_df.empty:
        return dbc.Alert("No tweets found. Please refresh the data.", color="info")
    
    # Detect outliers
    try:
        outliers = outlier_detector.detect_all_outliers(tweets_df)
        outlier_tweet_ids = {outlier['tweet_id'] for outlier in outliers}
    except Exception as e:
        print(f"Error detecting outliers: {e}")
        outliers = []
        outlier_tweet_ids = set()
    
    # Categorize outliers
    engagement_outliers = [o for o in outliers if o['type'] == 'engagement']
    content_outliers = [o for o in outliers if o['type'] == 'content']
    temporal_outliers = [o for o in outliers if o['type'] == 'temporal']
    
    # Create tweet cards with outlier highlighting
    tweet_cards = []
    for _, tweet in tweets_df.iterrows():
        # Check if this tweet is an outlier
        is_outlier = tweet['tweet_id'] in outlier_tweet_ids
        tweet_cards.append(create_tweet_card(tweet, is_outlier=is_outlier))
    
    # Build layout components
    layout_components = [
        # Summary section
        dbc.Row([
            dbc.Col([
                html.H3(f"Recent Tweets ({len(tweets_df)} total)"),
                html.P(f"Showing latest tweets from {tweets_df['username'].nunique()} accounts")
            ])
        ], className="mb-3"),
    ]
    
    # Add outlier summary if outliers exist
    if outliers:
        layout_components.append(
            dbc.Row([
                dbc.Col([
                    dbc.Alert([
                        html.H5("🚨 Outliers Detected", className="mb-2"),
                        html.Div([
                            html.Span(f"🔥 {len(engagement_outliers)} Engagement", className="badge badge-danger me-2"),
                            html.Span(f"📝 {len(content_outliers)} Content", className="badge badge-warning me-2"),
                            html.Span(f"⏰ {len(temporal_outliers)} Temporal", className="badge badge-info")
                        ], className="mb-2"),
                        html.Small("Outliers are highlighted with colored borders below", className="text-muted")
                    ], color="light")
                ])
            ], className="mb-4")
        )
    
    # Add tweet cards
    layout_components.append(dbc.Row(tweet_cards))
    
    return html.Div(layout_components)

def create_weekly_outliers_tab():
    """Create the weekly outliers tab with performance categorization"""
    tweets_df = db.get_recent_tweets(limit=1000)  # Get much more data for better analysis
    
    if tweets_df.empty:
        return dbc.Alert("No data available for outlier detection. Please refresh the data.", color="info")
    
    try:
        # Get ALL weekly performance leaders (way more outliers!)
        outliers = outlier_detector.get_weekly_performance_leaders(tweets_df)
        
        if not outliers:
            return dbc.Alert("No above-average tweets detected in the past week.", color="info")
        
        # Group outliers by category
        categories = {
            'exceptional': [],
            'outstanding': [],
            'above_average': [],
            'good': [],
            'average': [],
            'below_average': []
        }
        
        for outlier in outliers:
            multiplier = outlier.get('performance_multiplier', 1.0)
            if multiplier >= 10.0:
                categories['exceptional'].append(outlier)
            elif multiplier >= 5.0:
                categories['outstanding'].append(outlier)
            elif multiplier >= 3.0:
                categories['above_average'].append(outlier)
            elif multiplier >= 2.0:
                categories['good'].append(outlier)
            elif multiplier >= 1.5:
                categories['average'].append(outlier)
            else:
                categories['below_average'].append(outlier)
        
        # Create layout components
        layout_components = [
            dbc.Row([
                dbc.Col([
                    html.H3("🏆 Weekly Performance Leaders"),
                    html.P(f"All above-average tweets from the past week ({len(outliers)} tweets found)")
                ])
            ], className="mb-4"),
            
            # Summary cards
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H4(f"{len(categories['exceptional'])}", className="text-danger"),
                            html.P("🚀 Exceptional", className="mb-0")
                        ])
                    ], className="text-center border-danger")
                ], width=2),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H4(f"{len(categories['outstanding'])}", className="text-success"),
                            html.P("🏆 Outstanding", className="mb-0")
                        ])
                    ], className="text-center border-success")
                ], width=2),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H4(f"{len(categories['above_average'])}", className="text-primary"),
                            html.P("⭐ Above Average", className="mb-0")
                        ])
                    ], className="text-center border-primary")
                ], width=2),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H4(f"{len(categories['good'])}", className="text-info"),
                            html.P("📊 Good", className="mb-0")
                        ])
                    ], className="text-center border-info")
                ], width=2),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H4(f"{len(categories['average'])}", className="text-secondary"),
                            html.P("📈 Average", className="mb-0")
                        ])
                    ], className="text-center border-secondary")
                ], width=2),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H4(f"{len(categories['below_average'])}", className="text-warning"),
                            html.P("📉 Below Average", className="mb-0")
                        ])
                    ], className="text-center border-warning")
                ], width=2)
            ], className="mb-4")
        ]
        
        # Create outlier cards for each category
        for category_name, category_outliers in categories.items():
            if not category_outliers:
                continue
                
            category_info = outlier_detector.categories[category_name]
            
            layout_components.append(
                dbc.Row([
                    dbc.Col([
                        html.H4(f"{category_info['icon']} {category_name.replace('_', ' ').title()} ({len(category_outliers)} tweets)")
                    ])
                ], className="mb-3")
            )
            
            # Create cards for this category
            category_cards = []
            for outlier in category_outliers:
                multiplier = outlier.get('performance_multiplier', 1.0)
                
                # Create performance badge
                performance_badge = dbc.Badge(
                    f"{multiplier:.1f}x Performance",
                    color=category_info['color'],
                    className="mb-2"
                )
                
                # Engagement metrics
                engagement_metrics = [
                    html.Span(f"❤️ {outlier['likes']:,}", className="me-3"),
                    html.Span(f"🔄 {outlier['retweets']:,}", className="me-3"),
                    html.Span(f"💬 {outlier['replies']:,}", className="me-3")
                ]
                
                if outlier.get('quotes', 0) > 0:
                    engagement_metrics.append(html.Span(f"💬 {outlier['quotes']:,}", className="me-3"))
                
                if outlier.get('views', 0) > 0:
                    engagement_metrics.append(html.Span(f"👁️ {outlier['views']:,}", className="me-3"))
                
                # Create Twitter link - remove @ symbol if present
                username = outlier['username'].replace('@', '')
                tweet_url = f"https://twitter.com/{username}/status/{outlier['tweet_id']}"
                # Also try alternative URL format
                tweet_url_alt = f"https://x.com/{username}/status/{outlier['tweet_id']}"
                
                
                # Create card
                category_cards.append(
                    dbc.Col([
                        dbc.Card([
                            dbc.CardBody([
                                html.Div([
                                    html.H5(f"@{outlier['username']}", className="text-primary mb-2"),
                                    performance_badge,
                                    html.P(f"📅 {outlier['timestamp'].strftime('%Y-%m-%d %H:%M')}", 
                                           className="text-muted mb-2"),
                                    html.P(f"{outlier['content'][:150]}{'...' if len(outlier['content']) > 150 else ''}", 
                                           className="mb-3"),
                                    html.Div(engagement_metrics, className="mb-2"),
                                    html.Small(f"Performance: {outlier.get('performance_multiplier', 1.0):.1f}x average", 
                                              className="text-muted"),
                                    html.Br(),
                                    html.Div([
                                        html.P([
                                            "🔗 ",
                                            html.A("View Tweet", href=tweet_url, target="_blank")
                                        ]),
                                        html.P([
                                            "🔗 ",
                                            html.A("View on X", href=tweet_url_alt, target="_blank")
                                        ]),
                                        html.P([
                                            "Copy URL: ",
                                            html.Code(tweet_url, style={'fontSize': '12px', 'backgroundColor': '#f8f9fa', 'padding': '2px 4px'})
                                        ])
                                    ], style={'marginTop': '10px'})
                                ])
                            ])
                        ], className=f"border-{category_info['color']} mb-3")
                    ], width=12, md=6, lg=4)
                )
            
            layout_components.append(dbc.Row(category_cards))
        
        return html.Div(layout_components)
        
    except Exception as e:
        return dbc.Alert(f"Error detecting weekly outliers: {e}", color="danger")

def create_outliers_tab():
    """Create the outliers tab"""
    tweets_df = db.get_recent_tweets(limit=200)
    
    if tweets_df.empty:
        return dbc.Alert("No data available for outlier detection. Please refresh the data.", color="info")
    
    try:
        # Detect outliers
        outliers = outlier_detector.detect_all_outliers(tweets_df)
        
        if not outliers:
            return dbc.Alert("No outliers detected in recent tweets.", color="info")
        
        # Create outlier cards
        outlier_cards = []
        for outlier in outliers[:20]:  # Show top 20 outliers
            # Determine icon and color based on type
            if outlier['type'] == 'engagement':
                icon = "🔥"
                color = "danger"
            elif outlier['type'] == 'content':
                icon = "📝"
                color = "warning"
            else:  # temporal
                icon = "⏰"
                color = "info"
            
            # Create Twitter link - remove @ symbol if present
            username = outlier['username'].replace('@', '')
            tweet_url = f"https://twitter.com/{username}/status/{outlier['tweet_id']}"
            tweet_url_alt = f"https://x.com/{username}/status/{outlier['tweet_id']}"
            
            # Create card
            outlier_cards.append(
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.Div([
                                html.H5(f"{icon} {outlier['type'].title()} Outlier - @{outlier['username']}", 
                                       className="text-primary"),
                                html.P(f"Tweet: {outlier['content'][:100]}{'...' if len(outlier['content']) > 100 else ''}", 
                                       className="text-muted"),
                                html.P(f"Reason: {outlier['reason']}", className="mb-2"),
                                
                                # Show specific metrics based on type
                                html.Div([
                                    html.Small(f"Severity: {outlier.get('severity', 0):.1f}σ")
                                ], className="text-muted"),
                                html.Br(),
                                html.Div([
                                    html.P([
                                        "🔗 ",
                                        html.A("View Tweet", href=tweet_url, target="_blank")
                                    ]),
                                    html.P([
                                        "🔗 ",
                                        html.A("View on X", href=tweet_url_alt, target="_blank")
                                    ]),
                                    html.P([
                                        "Copy URL: ",
                                        html.Code(tweet_url, style={'fontSize': '12px', 'backgroundColor': '#f8f9fa', 'padding': '2px 4px'})
                                    ])
                                ])
                            ])
                        ])
                    ], className=f"border-{color} mb-3")
                ], width=12, md=6, lg=4)
            )
        
        return html.Div([
            dbc.Row([
                dbc.Col([
                    html.H3("🚨 Tweet Outliers"),
                    html.P(f"Found {len(outliers)} outliers in recent tweets")
                ])
            ], className="mb-3"),
            
            dbc.Row(outlier_cards)
        ])
        
    except Exception as e:
        return dbc.Alert(f"Error detecting outliers: {e}", color="danger")

def create_analytics_tab():
    """Create the analytics tab"""
    tweets_df = db.get_recent_tweets(limit=200)
    
    if tweets_df.empty:
        return dbc.Alert("No data available for analytics. Please refresh the data.", color="info")
    
    # Engagement over time
    tweets_df['engagement'] = tweets_df['likes'] + tweets_df['retweets'] * 2 + tweets_df['replies'] * 1.5
    
    fig_engagement = px.line(
        tweets_df.groupby(['timestamp', 'username'])['engagement'].sum().reset_index(),
        x='timestamp', y='engagement', color='username',
        title='Engagement Over Time by Account'
    )
    
    # Top tweets by engagement
    top_tweets = tweets_df.nlargest(10, 'engagement')
    
    return html.Div([
        dbc.Row([
            dbc.Col([
                html.H3("Analytics Dashboard"),
                html.P("Engagement metrics and top performing tweets")
            ])
        ], className="mb-4"),
        
        dbc.Row([
            dbc.Col([
                dcc.Graph(figure=fig_engagement)
            ], width=12)
        ], className="mb-4"),
        
        dbc.Row([
            dbc.Col([
                html.H4("Top 10 Tweets by Engagement"),
                html.Div([
                    dbc.Card([
                        dbc.CardBody([
                            html.H6(f"@{row['username']}"),
                            html.P(row['content'][:100] + "..." if len(row['content']) > 100 else row['content']),
                            html.Small(f"❤️ {row['likes']:,} 🔄 {row['retweets']:,} 💬 {row['replies']:,}"),
                            html.Br(),
                            html.Div([
                                html.P([
                                    "🔗 ",
                                    html.A("View Tweet", href=f"https://twitter.com/{row['username'].replace('@', '')}/status/{row['tweet_id']}", target="_blank")
                                ]),
                                html.P([
                                    "🔗 ",
                                    html.A("View on X", href=f"https://x.com/{row['username'].replace('@', '')}/status/{row['tweet_id']}", target="_blank")
                                ]),
                                html.P([
                                    "Copy URL: ",
                                    html.Code(f"https://twitter.com/{row['username'].replace('@', '')}/status/{row['tweet_id']}", 
                                             style={'fontSize': '10px', 'backgroundColor': '#f8f9fa', 'padding': '2px 4px'})
                                ])
                            ], className="mt-2")
                        ])
                    ], className="mb-2") for _, row in top_tweets.iterrows()
                ])
            ], width=12)
        ])
    ])

def create_accounts_tab():
    """Create the accounts management tab"""
    accounts = db.get_all_accounts()
    
    return html.Div([
        dbc.Row([
            dbc.Col([
                html.H3("Account Management"),
                html.P("Add new accounts to monitor and manage existing ones")
            ])
        ], className="mb-4"),
        
        dbc.Row([
            dbc.Col([
                html.H4("Add New Account"),
                dbc.InputGroup([
                    dbc.Input(id="new-account-input", placeholder="Enter username (without @)"),
                    dbc.Button("Add Account", id="add-account-btn", color="success")
                ], className="mb-3"),
                
                html.H5("Bulk Actions"),
                dbc.ButtonGroup([
                    dbc.Button("🔄 Refresh All Data", id="refresh-all-btn", color="primary"),
                    dbc.Button("🗑️ Clear All Data", id="clear-all-btn", color="danger")
                ], vertical=True)
            ], width=6)
        ])
    ])

# Define the layout AFTER all functions are defined
app.layout = dbc.Container([
    dbc.Row([
        dbc.Col([
            html.H1("🐦 Twitter Monitor Dashboard", className="text-center mb-4"),
            html.P("Monitor multiple Twitter accounts and detect outliers", className="text-center text-muted")
        ])
    ]),
    
    # Navigation tabs
    dbc.Row([
        dbc.Col([
            dbc.Tabs([
                dbc.Tab(label="📊 Recent Tweets", tab_id="tweets-tab"),
                dbc.Tab(label="🏆 Weekly Leaders", tab_id="weekly-outliers-tab"),
                dbc.Tab(label="🚨 All Outliers", tab_id="outliers-tab"),
                dbc.Tab(label="📈 Analytics", tab_id="analytics-tab"),
                dbc.Tab(label="⚙️ Manage Accounts", tab_id="accounts-tab")
            ], id="main-tabs", active_tab="tweets-tab")
        ])
    ], className="mb-4"),
    
    # Tab content
    html.Div(id="tab-content", children=create_tweets_tab()),
    
    # Refresh button
    dbc.Row([
        dbc.Col([
            dbc.Button("🔄 Refresh All Data", id="refresh-btn", color="primary", className="mt-3")
        ], width=12, className="text-center")
    ])
], fluid=True)

# Callback for tab content
@app.callback(
    Output("tab-content", "children"),
    [Input("main-tabs", "active_tab")]
)
def update_tab_content(active_tab):
    if active_tab == "tweets-tab":
        return create_tweets_tab()
    elif active_tab == "weekly-outliers-tab":
        return create_weekly_outliers_tab()
    elif active_tab == "outliers-tab":
        return create_outliers_tab()
    elif active_tab == "analytics-tab":
        return create_analytics_tab()
    elif active_tab == "accounts-tab":
        return create_accounts_tab()
    else:
        return html.Div("Select a tab")

# Callback for adding new account
@app.callback(
    Output("new-account-input", "value"),
    [Input("add-account-btn", "n_clicks")],
    [State("new-account-input", "value")]
)
def add_account(n_clicks, username):
    if n_clicks and username:
        username = username.strip().replace('@', '')
        
        # Add account to database
        account_id = db.add_account(username)
        
        # Collect data for the new account
        try:
            client = TwitterAPIClient(config.TWITTERAPI_IO_KEY)
            client.monitor_account(username)
            print(f"✅ Added and collected data for @{username}")
        except Exception as e:
            print(f"❌ Error collecting data for @{username}: {e}")
        
        return ""  # Clear the input
    return dash.no_update

# Callback for refresh button
@app.callback(
    Output("tab-content", "children", allow_duplicate=True),
    [Input("refresh-btn", "n_clicks")],
    prevent_initial_call=True
)
def refresh_data(n_clicks):
    if n_clicks:
        return create_tweets_tab()
    return dash.no_update

# Callback for bulk actions
@app.callback(
    Output("main-tabs", "active_tab"),
    [Input("refresh-all-btn", "n_clicks"), Input("clear-all-btn", "n_clicks")]
)
def bulk_actions(refresh_clicks, clear_clicks):
    if refresh_clicks:
        try:
            print("🔄 Refreshing all data...")
            api_client = TwitterAPIClient(config.TWITTERAPI_IO_KEY)
            api_client.set_database(db)
            
            accounts = db.get_all_accounts()
            for account in accounts:
                print(f"Refreshing @{account['username']}...")
                api_client.monitor_account(account['username'])
                time.sleep(15)
            
            print("🎉 Refresh completed!")
            
        except Exception as e:
            print(f"❌ Error in refresh: {e}")
    
    elif clear_clicks:
        try:
            print("🗑️ Clearing all data...")
            db.delete_all_data()
            print("✅ All data cleared!")
        except Exception as e:
            print(f"❌ Error clearing data: {e}")
    
    return "tweets-tab"  # Return to tweets tab

if __name__ == "__main__":
    print("🚀 Starting Enhanced Twitter Dashboard...")
    print(f"📊 Dashboard: http://localhost:{config.DASHBOARD_PORT}")
    print("🔄 Press Ctrl+C to stop")
    
    app.run(debug=False, host=config.DASHBOARD_HOST, port=config.DASHBOARD_PORT)