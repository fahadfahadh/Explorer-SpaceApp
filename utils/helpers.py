from typing import Dict, List, Any, Optional
import logging
import re
from datetime import datetime

logger = logging.getLogger(__name__)

def validate_coordinates(lat: float, lon: float) -> bool:
    """Validate latitude and longitude coordinates"""
    try:
        if lat is None or lon is None:
            return False
        return -90 <= lat <= 90 and -180 <= lon <= 180
    except (TypeError, ValueError):
        return False

def format_response(data: Any, success: bool = True, message: str = None) -> Dict[str, Any]:
    """Format standardized API response"""
    return {
        "success": success,
        "data": data,
        "message": message,
        "timestamp": datetime.utcnow().isoformat()
    }

def sanitize_filename(filename: str) -> str:
    """Sanitize filename for safe storage"""
    # Remove any path traversal attempts
    filename = filename.replace('../', '').replace('..\\', '')
    
    # Remove or replace unsafe characters
    filename = re.sub(r'[<>:"/\\|?*]', '', filename)
    
    # Limit filename length
    if len(filename) > 255:
        name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
        max_name_length = 255 - len(ext) - 1 if ext else 255
        filename = name[:max_name_length] + ('.' + ext if ext else '')
    
    return filename

def calculate_zoom_levels(width: int, height: int, tile_size: int = 256) -> int:
    """Calculate maximum zoom levels for an image"""
    max_dimension = max(width, height)
    return max(0, int(math.ceil(math.log2(max_dimension / tile_size))))

def format_file_size(size_bytes: int) -> str:
    """Format file size in human readable format"""
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB", "TB"]
    i = int(math.floor(math.log(size_bytes, 1024)))
    p = math.pow(1024, i)
    s = round(size_bytes / p, 2)
    return f"{s} {size_names[i]}"

def extract_coordinates_from_text(text: str) -> Optional[tuple]:
    """Extract latitude/longitude coordinates from text using regex"""
    # Pattern for decimal degrees
    decimal_pattern = r'(-?\d+\.?\d*),\s*(-?\d+\.?\d*)'
    
    # Pattern for DMS format
    dms_pattern = r'(\d+)°(\d+)\'(\d+\.?\d*)"?\s*([NSEW])'
    
    match = re.search(decimal_pattern, text)
    if match:
        try:
            lat, lon = float(match.group(1)), float(match.group(2))
            if validate_coordinates(lat, lon):
                return (lat, lon)
        except ValueError:
            pass
    
    # Additional parsing could be added here for other coordinate formats
    return None

def create_thumbnail(image_path: str, output_path: str, size: tuple = (200, 200)) -> bool:
    """Create thumbnail image"""
    try:
        from PIL import Image
        
        with Image.open(image_path) as img:
            img.thumbnail(size, Image.Resampling.LANCZOS)
            img.save(output_path, optimize=True, quality=85)
        return True
    except Exception as e:
        logger.error(f"Error creating thumbnail: {str(e)}")
        return False

def calculate_image_statistics(image_array) -> Dict[str, Any]:
    """Calculate basic statistics for an image array"""
    try:
        import numpy as np
        
        stats = {
            "shape": image_array.shape,
            "dtype": str(image_array.dtype),
            "min_value": float(np.min(image_array)),
            "max_value": float(np.max(image_array)),
            "mean_value": float(np.mean(image_array)),
            "std_value": float(np.std(image_array))
        }
        
        if len(image_array.shape) == 3:
            stats["channels"] = image_array.shape[2]
            stats["channel_means"] = [float(np.mean(image_array[:, :, i])) 
                                     for i in range(image_array.shape[2])]
        
        return stats
    except Exception as e:
        logger.error(f"Error calculating image statistics: {str(e)}")
        return {}

def generate_cache_key(*args) -> str:
    """Generate cache key from arguments"""
    import hashlib
    
    key_string = "_".join(str(arg) for arg in args)
    return hashlib.md5(key_string.encode()).hexdigest()

def parse_date_string(date_str: str) -> Optional[datetime]:
    """Parse various date string formats"""
    if not date_str:
        return None
    
    formats = [
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%d-%m-%Y",
        "%d/%m/%Y",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%SZ"
    ]
    
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    
    return None

def chunk_list(lst: List[Any], chunk_size: int) -> List[List[Any]]:
    """Split list into chunks of specified size"""
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]

def retry_operation(operation, max_retries: int = 3, delay: float = 1.0):
    """Retry operation with exponential backoff"""
    import time
    
    for attempt in range(max_retries):
        try:
            return operation()
        except Exception as e:
            if attempt == max_retries - 1:
                raise e
            
            wait_time = delay * (2 ** attempt)
            logger.warning(f"Operation failed (attempt {attempt + 1}), retrying in {wait_time}s: {str(e)}")
            time.sleep(wait_time)

class CacheManager:
    """Simple in-memory cache manager"""
    
    def __init__(self, max_size: int = 1000, ttl: int = 3600):
        self.cache = {}
        self.access_times = {}
        self.max_size = max_size
        self.ttl = ttl
    
    def get(self, key: str) -> Any:
        """Get value from cache"""
        if key not in self.cache:
            return None
        
        # Check if expired
        if self._is_expired(key):
            self.delete(key)
            return None
        
        self.access_times[key] = datetime.utcnow()
        return self.cache[key]
    
    def set(self, key: str, value: Any) -> None:
        """Set value in cache"""
        # Cleanup if cache is full
        if len(self.cache) >= self.max_size:
            self._cleanup()
        
        self.cache[key] = value
        self.access_times[key] = datetime.utcnow()
    
    def delete(self, key: str) -> None:
        """Delete value from cache"""
        self.cache.pop(key, None)
        self.access_times.pop(key, None)
    
    def clear(self) -> None:
        """Clear all cache"""
        self.cache.clear()
        self.access_times.clear()
    
    def _is_expired(self, key: str) -> bool:
        """Check if cache entry is expired"""
        if key not in self.access_times:
            return True
        
        age = (datetime.utcnow() - self.access_times[key]).total_seconds()
        return age > self.ttl
    
    def _cleanup(self) -> None:
        """Remove expired and least recently used entries"""
        # Remove expired entries first
        expired_keys = [key for key in self.cache.keys() if self._is_expired(key)]
        for key in expired_keys:
            self.delete(key)
        
        # If still full, remove least recently used
        if len(self.cache) >= self.max_size:
            lru_key = min(self.access_times.keys(), key=lambda k: self.access_times[k])
            self.delete(lru_key)

# Global cache instance
cache_manager = CacheManager()

def memoize(ttl: int = 3600):
    """Decorator for caching function results"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            # Create cache key from function name and arguments
            cache_key = generate_cache_key(func.__name__, args, sorted(kwargs.items()))
            
            # Try to get from cache
            result = cache_manager.get(cache_key)
            if result is not None:
                return result
            
            # Execute function and cache result
            result = func(*args, **kwargs)
            cache_manager.set(cache_key, result)
            
            return result
        return wrapper
    return decorator

def log_performance(func):
    """Decorator to log function performance"""
    def wrapper(*args, **kwargs):
        start_time = datetime.utcnow()
        try:
            result = func(*args, **kwargs)
            execution_time = (datetime.utcnow() - start_time).total_seconds()
            logger.info(f"{func.__name__} executed in {execution_time:.3f}s")
            return result
        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds()
            logger.error(f"{func.__name__} failed after {execution_time:.3f}s: {str(e)}")
            raise
    return wrapper