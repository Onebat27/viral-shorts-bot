import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from db_connection import get_db_connection

def init_db():
    conn = get_db_connection()
    c = conn.cursor()

    # Table channels
    c.execute('''
        CREATE TABLE IF NOT EXISTS channels (
            channel_name TEXT PRIMARY KEY,
            channel_id TEXT,
            maturity TEXT DEFAULT 'exploration',
            voice_name TEXT DEFAULT 'Charon',
            niche TEXT,
            language TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            best_post_hour INTEGER,
            best_post_source TEXT,
            best_post_updated TIMESTAMP,
            last_published_at TIMESTAMP
        )
    ''')

    # Table videos
    c.execute('''
        CREATE TABLE IF NOT EXISTS videos (
            video_id TEXT PRIMARY KEY,
            channel_name TEXT,
            theme_title TEXT,
            hook_type TEXT,
            published_at TIMESTAMP,
            mode_at_publish TEXT,
            FOREIGN KEY(channel_name) REFERENCES channels(channel_name)
        )
    ''')

    # Table analytics
    c.execute('''
        CREATE TABLE IF NOT EXISTS analytics (
            video_id TEXT PRIMARY KEY,
            views INTEGER DEFAULT 0,
            likes INTEGER DEFAULT 0,
            comments INTEGER DEFAULT 0,
            shares INTEGER DEFAULT 0,
            retention_pct REAL DEFAULT 0.0,
            subs_gained INTEGER DEFAULT 0,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(video_id) REFERENCES videos(video_id)
        )
    ''')

    # Table logs
    c.execute('''
        CREATE TABLE IF NOT EXISTS logs (
            id SERIAL PRIMARY KEY,
            channel_name TEXT,
            action TEXT,
            status TEXT,
            details TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    conn.commit()
    conn.close()
    print("Database initialized successfully in Supabase (PostgreSQL)")

if __name__ == "__main__":
    init_db()
