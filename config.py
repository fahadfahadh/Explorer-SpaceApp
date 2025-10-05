import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """Base configuration"""
    SECRET_KEY = 'nasa-image-explorer-secret-key-2025'
    NASA_API_KEY ="YOF7yht6qEaMy5pEj6bLsimc2qk8H5Da7R7afzv7"
    EARTHDATA_USERNAME = "aetherbyte"
    EARTHDATA_PASSWORD = "AetherByte@123"
    
    # Image processing settings
    TILE_SIZE = 256
    MAX_ZOOM_LEVEL = 18
    MIN_ZOOM_LEVEL = 0
    
    # Data storage
    DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
    TILES_DIR = os.path.join(DATA_DIR, 'tiles')
    CACHE_DIR = os.path.join(DATA_DIR, 'cache')
    
    # Redis settings for caching
    REDIS_URL = os.environ.get('REDIS_URL') or 'redis://localhost:6379/0'
    CACHE_TIMEOUT = 3600  # 1 hour
    
    # File upload settings
    MAX_CONTENT_LENGTH = 500 * 1024 * 1024  # 500MB max file size
    UPLOAD_FOLDER = os.path.join(DATA_DIR, 'uploads')
    
    # NASA API endpoints
    NASA_API_BASE = 'https://api.nasa.gov'
    EARTHDATA_BASE = 'https://search.earthdata.nasa.gov'
    PDS_API_BASE = 'https://pds.nasa.gov/api'
    
    # Supported datasets
    SUPPORTED_DATASETS = {
        'earth_imagery': {
            'name': 'NASA Earth Imagery',
            'api_endpoint': '/planetary/earth/imagery',
            'description': 'Landsat satellite imagery of Earth'
        },
        'epic': {
            'name': 'EPIC Earth Images',
            'api_endpoint': '/EPIC/api/natural',
            'description': 'Earth Polychromatic Imaging Camera images'
        },
    }

class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    
class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    
class TestingConfig(Config):
    """Testing configuration"""
    TESTING = True
    
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}