-- Script de création des tables pour PostgreSQL (Supabase)
-- À coller dans le SQL Editor de Supabase (https://supabase.com/dashboard/project/_/sql/new)

CREATE TABLE IF NOT EXISTS channels (
    channel_name TEXT PRIMARY KEY,
    channel_id TEXT,
    maturity TEXT DEFAULT 'exploration',
    niche TEXT,
    language TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    voice_name TEXT DEFAULT 'Charon',
    best_post_hour INTEGER,
    best_post_source TEXT,
    best_post_updated TIMESTAMP,
    last_published_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS videos (
    video_id TEXT PRIMARY KEY,
    channel_name TEXT,
    theme_title TEXT,
    hook_type TEXT,
    published_at TIMESTAMP,
    mode_at_publish TEXT,
    FOREIGN KEY(channel_name) REFERENCES channels(channel_name)
);

CREATE TABLE IF NOT EXISTS analytics (
    video_id TEXT PRIMARY KEY,
    views INTEGER DEFAULT 0,
    likes INTEGER DEFAULT 0,
    retention_pct REAL DEFAULT 0.0,
    subs_gained INTEGER DEFAULT 0,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    comments INTEGER DEFAULT 0,
    shares INTEGER DEFAULT 0,
    FOREIGN KEY(video_id) REFERENCES videos(video_id)
);

CREATE TABLE IF NOT EXISTS logs (
    id SERIAL PRIMARY KEY, -- AUTOINCREMENT de SQLite devient SERIAL
    channel_name TEXT,
    action TEXT,
    status TEXT,
    details TEXT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
