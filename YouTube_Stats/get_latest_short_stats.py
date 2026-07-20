import os
import isodate
import datetime
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

# Scopes needed for YouTube Data API and YouTube Analytics API
SCOPES = [
    'https://www.googleapis.com/auth/youtube.readonly',
    'https://www.googleapis.com/auth/yt-analytics.readonly'
]

def get_authenticated_service():
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('client_secrets.json', SCOPES)
            creds = flow.run_local_server(port=0, open_browser=False)
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    
    youtube = build('youtube', 'v3', credentials=creds)
    youtube_analytics = build('youtubeAnalytics', 'v2', credentials=creds)
    return youtube, youtube_analytics

def get_latest_short(youtube):
    # Get the user's uploaded videos playlist
    channels_response = youtube.channels().list(
        mine=True,
        part='contentDetails'
    ).execute()
    
    if not channels_response['items']:
        print("No channel found.")
        return None
        
    uploads_playlist_id = channels_response['items'][0]['contentDetails']['relatedPlaylists']['uploads']
    
    # Get recent videos
    playlistitems_response = youtube.playlistItems().list(
        playlistId=uploads_playlist_id,
        part='snippet,contentDetails',
        maxResults=50
    ).execute()
    
    video_ids = [item['contentDetails']['videoId'] for item in playlistitems_response['items']]
    
    if not video_ids:
        print("No videos found in uploads.")
        return None
        
    # Get video details to find the duration
    videos_response = youtube.videos().list(
        id=','.join(video_ids),
        part='snippet,contentDetails,statistics'
    ).execute()
    
    # Find the latest video with duration < 61 seconds (Short)
    for video in videos_response['items']:
        duration_iso = video['contentDetails']['duration']
        duration = isodate.parse_duration(duration_iso)
        if duration.total_seconds() <= 61:
            return video
            
    print("No Shorts found among the recent 50 videos.")
    return None

def get_analytics(youtube_analytics, video_id, published_at):
    # Start date is the date the video was published
    start_date = published_at[:10]  # Format: YYYY-MM-DD
    end_date = datetime.date.today().strftime('%Y-%m-%d')
    
    try:
        response = youtube_analytics.reports().query(
            ids='channel==MINE',
            startDate=start_date,
            endDate=end_date,
            metrics='averageViewDuration,averageViewPercentage,annotationImpressions,annotationClickThroughRate', # Falling back to some metrics if specific impressions not available
            filters=f'video=={video_id}'
        ).execute()
        return response
    except Exception as e:
        print("Could not fetch standard Analytics or metrics unsupported. Trying alternative metrics...")
        try:
            # Note: For Shorts, impression metrics might not apply the same way.
            # Using basic metrics that are guaranteed to work for video queries
            response = youtube_analytics.reports().query(
                ids='channel==MINE',
                startDate=start_date,
                endDate=end_date,
                metrics='averageViewDuration,averageViewPercentage',
                filters=f'video=={video_id}'
            ).execute()
            return response
        except Exception as e2:
            print(f"Error fetching analytics: {e2}")
            return None

def main():
    if not os.path.exists('client_secrets.json'):
        print("ERROR: 'client_secrets.json' not found in the current directory.")
        print("Please download it from the Google Cloud Console and place it here.")
        return

    print("Authenticating with Google...")
    youtube, youtube_analytics = get_authenticated_service()
    
    print("Fetching the latest Short from Aura Mindset...")
    latest_short = get_latest_short(youtube)
    
    if not latest_short:
        return
        
    video_id = latest_short['id']
    snippet = latest_short['snippet']
    statistics = latest_short['statistics']
    published_at = snippet['publishedAt']
    
    title = snippet['title']
    views = statistics.get('viewCount', '0')
    likes = statistics.get('likeCount', '0')
    comments = statistics.get('commentCount', '0')
    
    print(f"\n--- Latest Short Data ---")
    print(f"Title: {title}")
    print(f"Video ID: {video_id}")
    print(f"Views: {views}")
    print(f"Likes: {likes}")
    print(f"Comments: {comments}")
    
    print("\nFetching Analytics Data (Average View Duration, Retention, etc.)...")
    analytics_data = get_analytics(youtube_analytics, video_id, published_at)
    
    if analytics_data and 'rows' in analytics_data and len(analytics_data['rows']) > 0:
        row = analytics_data['rows'][0]
        headers = [col['name'] for col in analytics_data['columnHeaders']]
        data_dict = dict(zip(headers, row))
        
        avg_view_duration = data_dict.get('averageViewDuration', 0)
        retention = data_dict.get('averageViewPercentage', 0)
        
        # Format duration to mm:ss
        m, s = divmod(avg_view_duration, 60)
        duration_str = f"{int(m):02d}:{int(s):02d}"
        
        print(f"Average View Duration: {duration_str}")
        print(f"Retention Rate: {retention:.2f}%")
        
        # Impressions might not be available in standard rows for shorts
        if 'annotationImpressions' in data_dict:
             print(f"Annotation Impressions: {data_dict.get('annotationImpressions')}")
             print(f"Annotation CTR: {data_dict.get('annotationClickThroughRate', 0) * 100:.2f}%")
        else:
             print("Note: Thumbnail Impressions/CTR metrics for Shorts require advanced YouTube Studio analytics and are not fully exposed via standard API queries without specific dimension breakdowns.")
    else:
        print("No analytics data found for this video (might be too recent or not enough views).")

if __name__ == '__main__':
    main()
