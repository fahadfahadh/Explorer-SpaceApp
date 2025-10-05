import earthaccess
import requests
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import logging
from urllib.parse import urljoin

logger = logging.getLogger(__name__)

class NASADataManager:
    """Manages NASA data access and retrieval"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.api_key = config['NASA_API_KEY']
        self.api_base = config['NASA_API_BASE']
        self.earthdata_base = config['EARTHDATA_BASE']
        self.pds_base = config['PDS_API_BASE']
        
        # Initialize earthaccess for NASA Earthdata
        self._init_earthaccess()
        
    def _init_earthaccess(self):
        """Initialize earthaccess authentication"""
        try:
            # earthaccess.login(persist=True)
            if self.config.get('EARTHDATA_USERNAME') and self.config.get('EARTHDATA_PASSWORD'):
                earthaccess.login(
                    self.config['EARTHDATA_USERNAME'],
                    self.config['EARTHDATA_PASSWORD']
                )
                logger.info("Successfully authenticated with NASA Earthdata")
            else:
                logger.warning("NASA Earthdata credentials not provided, using demo access")
        except Exception as e:
            logger.error(f"Failed to authenticate with NASA Earthdata: {str(e)}")
    
    def search_images(self, dataset: str, lat: float, lon: float, date: str = None, 
                     dim: float = 0.1) -> List[Dict[str, Any]]:
        """Search for images based on location and other criteria"""
        try:
            if dataset == 'earth_imagery':
                return self._search_earth_imagery(lat, lon, date, dim)
            elif dataset == 'mars_photos':
                return self._search_mars_photos(date)
            elif dataset == 'epic':
                return self._search_epic_images(date)
            elif dataset == 'hubble':
                return self._search_hubble_images()
            else:
                return self._search_earthdata(dataset, lat, lon, date)
        except Exception as e:
            logger.error(f"Search error for dataset {dataset}: {str(e)}")
            return []
    
    def _search_earth_imagery(self, lat: float, lon: float, date: str = None, 
                             dim: float = 0.1) -> List[Dict[str, Any]]:
        """Search NASA Earth Imagery API"""
        url = f"{self.api_base}/planetary/earth/imagery"
        params = {
            'lat': lat,
            'lon': lon,
            'dim': dim,
            'api_key': self.api_key
        }
        
        if date:
            params['date'] = date
        
        response = requests.get(url, params=params)
        if response.status_code == 200:
            data = response.json()
            return [{
                'id': f"earth_{lat}_{lon}_{date or 'latest'}",
                'url': data.get('url'),
                'date': data.get('date'),
                'location': {'lat': lat, 'lon': lon},
                'dataset': 'earth_imagery',
                'title': f"Earth Imagery at {lat}, {lon}",
                'description': f"Landsat imagery at coordinates {lat}, {lon}"
            }]
        return []
    
    def _search_mars_photos(self, date: str = None) -> List[Dict[str, Any]]:
        """Search Mars Rover Photos API"""
        rovers = ['curiosity', 'opportunity', 'spirit', 'perseverance', 'ingenuity']
        results = []
        
        for rover in rovers:
            url = f"{self.api_base}/mars-photos/api/v1/rovers/{rover}/photos"
            params = {
                'sol': 1000,  # Default sol (Martian day)
                'api_key': self.api_key
            }
            
            if date:
                params['earth_date'] = date
            
            try:
                response = requests.get(url, params=params)
                if response.status_code == 200:
                    data = response.json()
                    for photo in data.get('photos', [])[:10]:  # Limit to 10 per rover
                        results.append({
                            'id': f"mars_{rover}_{photo['id']}",
                            'url': photo['img_src'],
                            'date': photo['earth_date'],
                            'rover': rover,
                            'camera': photo['camera']['name'],
                            'dataset': 'mars_photos',
                            'title': f"Mars photo by {rover.title()}",
                            'description': f"Photo taken by {rover} rover using {photo['camera']['full_name']}"
                        })
            except Exception as e:
                logger.error(f"Error searching Mars photos for {rover}: {str(e)}")
        
        return results
    
    def _search_epic_images(self, date: str = None) -> List[Dict[str, Any]]:
        """Search EPIC Earth Images API"""
        if not date:
            date = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
        
        url = f"{self.api_base}/EPIC/api/natural/date/{date}"
        params = {'api_key': self.api_key}
        
        try:
            response = requests.get(url, params=params)
            if response.status_code == 200:
                data = response.json()
                results = []
                for image in data:
                    image_date = image['date']
                    formatted_date = image_date.replace(' ', '_').replace(':', '_')
                    image_url = f"https://api.nasa.gov/EPIC/archive/natural/{date.replace('-', '/')}/png/{image['image']}.png"
                    
                    results.append({
                        'id': f"epic_{image['image']}",
                        'url': image_url,
                        'date': image_date,
                        'centroid_coordinates': image.get('centroid_coordinates'),
                        'dataset': 'epic',
                        'title': f"EPIC Earth Image {image['image']}",
                        'description': f"Earth Polychromatic Imaging Camera image from {image_date}"
                    })
                return results
        except Exception as e:
            logger.error(f"Error searching EPIC images: {str(e)}")
        
        return []
    
    def _search_hubble_images(self) -> List[Dict[str, Any]]:
        """Search Hubble Space Telescope images via MAST API"""
        # This is a simplified example - in production, you'd use the full MAST API
        sample_hubble_images = [
            {
                'id': 'hubble_andromeda_m31',
                'url': 'https://hubblesite.org/files/live/sites/hubble/files/home/hubble-30th-anniversary/images/announcement/_images/hubble_birthday_spiral_galaxy_ngc2765.jpg',
                'title': 'Andromeda Galaxy (M31)',
                'description': '2.5 gigapixel image of Andromeda Galaxy captured by Hubble',
                'dataset': 'hubble',
                'date': '2025-01-01'
            },
            {
                'id': 'hubble_eagle_nebula',
                'url': 'https://hubblesite.org/files/live/sites/hubble/files/home/science/universe/stars/stellar-nurseries/_images/eagle-nebula-pillars-of-creation.jpg',
                'title': 'Eagle Nebula - Pillars of Creation',
                'description': 'Iconic image of star-forming region in Eagle Nebula',
                'dataset': 'hubble',
                'date': '2025-01-01'
            }
        ]
        return sample_hubble_images
    
    def _search_earthdata(self, dataset: str, lat: float, lon: float, 
                         date: str = None) -> List[Dict[str, Any]]:
        """Search NASA Earthdata using earthaccess"""
        try:
            # Example search for various Earth science datasets
            results = earthaccess.search_data(
                short_name=dataset.upper(),
                bounding_box=(lon-0.1, lat-0.1, lon+0.1, lat+0.1),
                temporal=(date or "2024-01-01", date or "2024-12-31"),
                count=10
            )
            
            formatted_results = []
            for i, result in enumerate(results):
                formatted_results.append({
                    'id': f"{dataset}_{i}",
                    'title': result.get('umm', {}).get('EntryTitle', f'{dataset} data'),
                    'description': result.get('umm', {}).get('Abstract', 'Earth science data'),
                    'dataset': dataset,
                    'date': date or '2024-01-01',
                    'location': {'lat': lat, 'lon': lon}
                })
            
            return formatted_results
        except Exception as e:
            logger.error(f"Error searching Earthdata: {str(e)}")
            return []
    
    def get_image_details(self, dataset: str, image_id: str) -> Dict[str, Any]:
        """Get detailed information about a specific image"""
        try:
            # Implementation would depend on the specific dataset
            # This is a placeholder that returns basic info
            return {
                'id': image_id,
                'dataset': dataset,
                'metadata': {},
                'processing_info': {},
                'available_formats': ['png', 'jpg', 'tiff'],
                'zoom_levels': list(range(0, 19))
            }
        except Exception as e:
            logger.error(f"Error getting image details: {str(e)}")
            return {}
    
    def download_image(self, dataset: str, image_id: str) -> Optional[str]:
        """Download image to local storage"""
        try:
            # Implementation would download the actual image
            # This is a placeholder
            file_path = os.path.join(self.config['DATA_DIR'], f"{image_id}.jpg")
            # In real implementation, you would download the image here
            return file_path
        except Exception as e:
            logger.error(f"Error downloading image: {str(e)}")
            return None
    
    def get_image_features(self, dataset: str, image_id: str) -> List[Dict[str, Any]]:
        """Get labeled features for an image"""
        # This would integrate with feature detection/labeling systems
        # For now, return sample features
        sample_features = [
            {
                'id': 'feature_1',
                'type': 'crater',
                'coordinates': [100, 100],
                'confidence': 0.95,
                'description': 'Impact crater, approximately 2km diameter'
            },
            {
                'id': 'feature_2',
                'type': 'cloud_formation',
                'coordinates': [300, 200],
                'confidence': 0.87,
                'description': 'Cyclonic cloud formation'
            }
        ]
        return sample_features
    
    def compare_images(self, image_ids: List[str]) -> Dict[str, Any]:
        """Compare multiple images"""
        # This would implement image comparison algorithms
        return {
            'images': image_ids,
            'comparison_metrics': {},
            'differences': [],
            'similarities': []
        }