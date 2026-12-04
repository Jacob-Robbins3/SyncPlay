import os

basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-fallback-secret-key'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(basedir, 'instance', 'syncplay.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    STEAM_API_KEY = os.environ.get('STEAM_API_KEY')
    STEAM_OPENID_URL = 'https://steamcommunity.com/openid/login'

    # 24-hour API caching layer (Redis with automatic SQLite/in-memory fallback)
    REDIS_URL = os.environ.get('REDIS_URL')
    LIBRARY_CACHE_TTL_SECONDS = int(os.environ.get('LIBRARY_CACHE_TTL_SECONDS', 86400))

    # Discord Bot / Embedded Activity integration
    DISCORD_BOT_TOKEN = os.environ.get('DISCORD_BOT_TOKEN')
    DISCORD_CLIENT_ID = os.environ.get('DISCORD_CLIENT_ID')
    DISCORD_CLIENT_SECRET = os.environ.get('DISCORD_CLIENT_SECRET')
    DISCORD_PUBLIC_KEY = os.environ.get('DISCORD_PUBLIC_KEY')

    # Lobby consensus & voting defaults
    DEFAULT_RUNOFF_SECONDS = int(os.environ.get('DEFAULT_RUNOFF_SECONDS', 30))
    MAX_VETOES_PER_PLAYER = int(os.environ.get('MAX_VETOES_PER_PLAYER', 1))
