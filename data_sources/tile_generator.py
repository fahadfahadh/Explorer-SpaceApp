import os
import math
from PIL import Image
import cv2
import numpy as np
from typing import Dict, List, Tuple, Any
import logging
import requests
from io import BytesIO
import json
from datetime import datetime

logger = logging.getLogger(__name__)

class TileGenerator:
    """Generates deep zoom tiles for massive images"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.tile_size = config['TILE_SIZE']
        self.max_zoom = config['MAX_ZOOM_LEVEL']
        self.min_zoom = config['MIN_ZOOM_LEVEL']
        self.tiles_dir = config['TILES_DIR']
        
    def process_image(self, dataset: str, image_id: str) -> bool:
        """Process image and generate tiles for deep zoom"""
        try:
            # Download or locate the source image
            image_path = self._get_source_image(dataset, image_id)
            if not image_path:
                logger.error(f"Could not locate source image for {image_id}")
                return False
            
            # Load image
            image = cv2.imread(image_path)
            if image is None:
                logger.error(f"Could not load image from {image_path}")
                return False
            
            # Calculate zoom levels based on image size
            height, width = image.shape[:2]
            max_dimension = max(width, height)
            calculated_max_zoom = math.ceil(math.log2(max_dimension / self.tile_size))
            actual_max_zoom = min(calculated_max_zoom, self.max_zoom)
            
            # Generate tiles for each zoom level
            for zoom_level in range(self.min_zoom, actual_max_zoom + 1):
                self._generate_zoom_level(image, dataset, image_id, zoom_level, width, height)
            
            # Generate metadata
            self._generate_metadata(dataset, image_id, width, height, actual_max_zoom)
            
            logger.info(f"Successfully generated tiles for {image_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error processing image {image_id}: {str(e)}")
            return False
    
    def _get_source_image(self, dataset: str, image_id: str) -> str:
        """Download or locate the source image"""
        try:
            # Check if image already exists locally
            local_path = os.path.join(self.config['DATA_DIR'], 'originals', f"{image_id}.jpg")
            
            if os.path.exists(local_path):
                return local_path
            
            # If not local, download from NASA APIs
            image_url = self._get_image_url(dataset, image_id)
            if not image_url:
                return None
            
            # Download the image
            response = requests.get(image_url, stream=True)
            if response.status_code == 200:
                os.makedirs(os.path.dirname(local_path), exist_ok=True)
                with open(local_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                return local_path
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting source image: {str(e)}")
            return None
    
    def _get_image_url(self, dataset: str, image_id: str) -> str:
        """Get the download URL for an image"""
        # This would interface with the NASA APIs to get download URLs
        # For now, return a placeholder
        if dataset == 'earth_imagery':
            return f"https://api.nasa.gov/planetary/earth/imagery?lat=40.7128&lon=-74.0060&api_key={self.config['NASA_API_KEY']}"
        elif dataset == 'mars_photos':
            return f"https://mars.nasa.gov/msl-raw-images/proj/msl/redops/ods/surface/sol/01000/opgs/edr/ccam/CR0_486265183EDR_F0481570CCAM02000M_.JPG"
        return None
    
    def _generate_zoom_level(self, original_image: np.ndarray, dataset: str, 
                           image_id: str, zoom_level: int, original_width: int, 
                           original_height: int):
        """Generate tiles for a specific zoom level"""
        try:
            # Calculate scale factor for this zoom level
            scale_factor = 2 ** (zoom_level - self.max_zoom)
            if scale_factor > 1:
                scale_factor = 1
            
            # Resize image for this zoom level
            scaled_width = int(original_width * scale_factor)
            scaled_height = int(original_height * scale_factor)
            
            if scale_factor < 1:
                scaled_image = cv2.resize(original_image, (scaled_width, scaled_height), 
                                        interpolation=cv2.INTER_AREA)
            else:
                scaled_image = original_image
            
            # Calculate number of tiles needed
            tiles_x = math.ceil(scaled_width / self.tile_size)
            tiles_y = math.ceil(scaled_height / self.tile_size)
            
            # Generate each tile
            for tile_y in range(tiles_y):
                for tile_x in range(tiles_x):
                    self._generate_tile(scaled_image, dataset, image_id, zoom_level, 
                                      tile_x, tile_y, scaled_width, scaled_height)
            
        except Exception as e:
            logger.error(f"Error generating zoom level {zoom_level}: {str(e)}")
    
    def _generate_tile(self, image: np.ndarray, dataset: str, image_id: str, 
                      zoom_level: int, tile_x: int, tile_y: int, 
                      image_width: int, image_height: int):
        """Generate a single tile"""
        try:
            # Calculate tile boundaries
            x_start = tile_x * self.tile_size
            y_start = tile_y * self.tile_size
            x_end = min(x_start + self.tile_size, image_width)
            y_end = min(y_start + self.tile_size, image_height)
            
            # Extract tile from image
            tile = image[y_start:y_end, x_start:x_end]
            
            # If tile is smaller than tile_size, pad with transparency
            if tile.shape[0] < self.tile_size or tile.shape[1] < self.tile_size:
                padded_tile = np.zeros((self.tile_size, self.tile_size, 3), dtype=np.uint8)
                padded_tile[:tile.shape[0], :tile.shape[1]] = tile
                tile = padded_tile
            
            # Create directory structure
            tile_dir = os.path.join(self.tiles_dir, dataset, image_id, str(zoom_level))
            os.makedirs(tile_dir, exist_ok=True)
            
            # Save tile
            tile_path = os.path.join(tile_dir, f"{tile_x}_{tile_y}.png")
            cv2.imwrite(tile_path, tile)
            
        except Exception as e:
            logger.error(f"Error generating tile {tile_x}_{tile_y} at zoom {zoom_level}: {str(e)}")
    
    def _generate_metadata(self, dataset: str, image_id: str, width: int, 
                          height: int, max_zoom: int):
        """Generate metadata file for the tiled image"""
        metadata = {
            "image_id": image_id,
            "dataset": dataset,
            "original_width": width,
            "original_height": height,
            "tile_size": self.tile_size,
            "max_zoom": max_zoom,
            "min_zoom": self.min_zoom,
            "format": "png",
            "created_at": str(datetime.now())
        }
        
        metadata_dir = os.path.join(self.tiles_dir, dataset, image_id)
        os.makedirs(metadata_dir, exist_ok=True)
        
        metadata_path = os.path.join(metadata_dir, "metadata.json")
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
    
    def get_tile(self, dataset: str, image_id: str, z: int, x: int, y: int) -> str:
        """Get path to a specific tile"""
        tile_path = os.path.join(self.tiles_dir, dataset, image_id, str(z), f"{x}_{y}.png")
        
        if os.path.exists(tile_path):
            return tile_path
        
        # If tile doesn't exist, try to generate it on-the-fly
        if self._generate_tile_on_demand(dataset, image_id, z, x, y):
            return tile_path
        
        return None
    
    def _generate_tile_on_demand(self, dataset: str, image_id: str, z: int, x: int, y: int) -> bool:
        """Generate a specific tile on demand if it doesn't exist"""
        try:
            # Check if we have the original image
            original_path = os.path.join(self.config['DATA_DIR'], 'originals', f"{image_id}.jpg")
            if not os.path.exists(original_path):
                return False
            
            # Load original image
            image = cv2.imread(original_path)
            if image is None:
                return False
            
            # Generate the specific tile
            height, width = image.shape[:2]
            self._generate_zoom_level(image, dataset, image_id, z, width, height)
            
            return True
            
        except Exception as e:
            logger.error(f"Error generating tile on demand: {str(e)}")
            return False
    
    def get_image_info(self, dataset: str, image_id: str) -> Dict[str, Any]:
        """Get information about a tiled image"""
        metadata_path = os.path.join(self.tiles_dir, dataset, image_id, "metadata.json")
        
        if os.path.exists(metadata_path):
            with open(metadata_path, 'r') as f:
                return json.load(f)
        
        return {}
    
    def cleanup_tiles(self, dataset: str, image_id: str):
        """Clean up tiles for a specific image"""
        tile_dir = os.path.join(self.tiles_dir, dataset, image_id)
        if os.path.exists(tile_dir):
            import shutil
            shutil.rmtree(tile_dir)
            logger.info(f"Cleaned up tiles for {image_id}")