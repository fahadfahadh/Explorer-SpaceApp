from PIL import Image, ImageOps, ImageFilter
import cv2
import numpy as np
import os
from typing import Dict, List, Any, Optional
import logging
from werkzeug.utils import secure_filename
import uuid
from datetime import datetime
import json

logger = logging.getLogger(__name__)

class ImageProcessor:
    """Handles image processing and enhancement operations"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.upload_folder = config['UPLOAD_FOLDER']
        self.allowed_extensions = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'tiff', 'tif'}
        
    def save_uploaded_file(self, file) -> str:
        """Save uploaded file securely"""
        try:
            if not self._allowed_file(file.filename):
                raise ValueError("File type not allowed")
            
            # Generate unique filename
            filename = secure_filename(file.filename)
            name, ext = os.path.splitext(filename)
            unique_filename = f"{name}_{uuid.uuid4().hex[:8]}{ext}"
            
            # Save file
            file_path = os.path.join(self.upload_folder, unique_filename)
            os.makedirs(self.upload_folder, exist_ok=True)
            file.save(file_path)
            
            logger.info(f"Saved uploaded file: {unique_filename}")
            return unique_filename
            
        except Exception as e:
            logger.error(f"Error saving uploaded file: {str(e)}")
            raise
    
    def process_uploaded_image(self, filename: str) -> str:
        """Process uploaded image and prepare for viewing"""
        try:
            file_path = os.path.join(self.upload_folder, filename)
            
            # Load image
            image = cv2.imread(file_path)
            if image is None:
                raise ValueError("Could not load image")
            
            # Generate unique image ID
            image_id = f"upload_{uuid.uuid4().hex[:12]}"
            
            # Enhance image quality
            enhanced_image = self._enhance_image(image)
            
            # Save enhanced version
            enhanced_path = os.path.join(self.config['DATA_DIR'], 'originals', f"{image_id}.jpg")
            os.makedirs(os.path.dirname(enhanced_path), exist_ok=True)
            cv2.imwrite(enhanced_path, enhanced_image)
            
            # Generate metadata
            self._generate_image_metadata(image_id, filename, enhanced_image.shape)
            
            return image_id
            
        except Exception as e:
            logger.error(f"Error processing uploaded image: {str(e)}")
            raise
    
    def _allowed_file(self, filename: str) -> bool:
        """Check if file extension is allowed"""
        return '.' in filename and \
               filename.rsplit('.', 1)[1].lower() in self.allowed_extensions
    
    def _enhance_image(self, image: np.ndarray) -> np.ndarray:
        """Apply image enhancement techniques"""
        try:
            # Convert to RGB for PIL operations
            image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(image_rgb)
            
            # Auto-adjust levels
            pil_image = ImageOps.autocontrast(pil_image, cutoff=2)
            
            # Sharpen image
            pil_image = pil_image.filter(ImageFilter.UnsharpMask(radius=1, percent=150, threshold=3))
            
            # Convert back to OpenCV format
            enhanced_rgb = np.array(pil_image)
            enhanced_bgr = cv2.cvtColor(enhanced_rgb, cv2.COLOR_RGB2BGR)
            
            return enhanced_bgr
            
        except Exception as e:
            logger.error(f"Error enhancing image: {str(e)}")
            return image
    
    def _generate_image_metadata(self, image_id: str, original_filename: str, shape: tuple):
        """Generate metadata for processed image"""
        height, width = shape[:2]
        
        metadata = {
            "image_id": image_id,
            "original_filename": original_filename,
            "width": int(width),
            "height": int(height),
            "channels": int(shape[2]) if len(shape) > 2 else 1,
            "upload_date": datetime.now().isoformat(),
            "dataset": "upload",
            "processed": True
        }
        
        metadata_path = os.path.join(self.config['DATA_DIR'], 'metadata', f"{image_id}.json")
        os.makedirs(os.path.dirname(metadata_path), exist_ok=True)
        
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
    
    def apply_filters(self, image_id: str, filters: Dict[str, Any]) -> str:
        """Apply various filters to an image"""
        try:
            # Load original image
            image_path = os.path.join(self.config['DATA_DIR'], 'originals', f"{image_id}.jpg")
            image = cv2.imread(image_path)
            
            if image is None:
                raise ValueError("Could not load image")
            
            # Apply requested filters
            processed_image = image.copy()
            
            if filters.get('brightness'):
                processed_image = self._adjust_brightness(processed_image, filters['brightness'])
            
            if filters.get('contrast'):
                processed_image = self._adjust_contrast(processed_image, filters['contrast'])
            
            if filters.get('saturation'):
                processed_image = self._adjust_saturation(processed_image, filters['saturation'])
            
            if filters.get('blur'):
                processed_image = self._apply_blur(processed_image, filters['blur'])
            
            if filters.get('sharpen'):
                processed_image = self._apply_sharpen(processed_image)
            
            if filters.get('edge_detection'):
                processed_image = self._detect_edges(processed_image)
            
            # Save processed image
            processed_id = f"{image_id}_filtered_{uuid.uuid4().hex[:8]}"
            processed_path = os.path.join(self.config['DATA_DIR'], 'processed', f"{processed_id}.jpg")
            os.makedirs(os.path.dirname(processed_path), exist_ok=True)
            cv2.imwrite(processed_path, processed_image)
            
            return processed_id
            
        except Exception as e:
            logger.error(f"Error applying filters: {str(e)}")
            raise
    
    def _adjust_brightness(self, image: np.ndarray, value: float) -> np.ndarray:
        """Adjust image brightness"""
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        hsv = hsv.astype(np.float64)
        hsv[:, :, 2] = hsv[:, :, 2] * (1 + value / 100.0)
        hsv[:, :, 2] = np.clip(hsv[:, :, 2], 0, 255)
        hsv = hsv.astype(np.uint8)
        return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    
    def _adjust_contrast(self, image: np.ndarray, value: float) -> np.ndarray:
        """Adjust image contrast"""
        factor = (259 * (value + 255)) / (255 * (259 - value))
        result = factor * (image.astype(np.float64) - 128) + 128
        return np.clip(result, 0, 255).astype(np.uint8)
    
    def _adjust_saturation(self, image: np.ndarray, value: float) -> np.ndarray:
        """Adjust image saturation"""
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        hsv = hsv.astype(np.float64)
        hsv[:, :, 1] = hsv[:, :, 1] * (1 + value / 100.0)
        hsv[:, :, 1] = np.clip(hsv[:, :, 1], 0, 255)
        hsv = hsv.astype(np.uint8)
        return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    
    def _apply_blur(self, image: np.ndarray, strength: int) -> np.ndarray:
        """Apply Gaussian blur"""
        kernel_size = max(1, strength * 2 + 1)
        return cv2.GaussianBlur(image, (kernel_size, kernel_size), 0)
    
    def _apply_sharpen(self, image: np.ndarray) -> np.ndarray:
        """Apply sharpening filter"""
        kernel = np.array([[-1, -1, -1],
                          [-1,  9, -1],
                          [-1, -1, -1]])
        return cv2.filter2D(image, -1, kernel)
    
    def _detect_edges(self, image: np.ndarray) -> np.ndarray:
        """Apply edge detection"""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        return cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
    
    def extract_features(self, image_id: str) -> List[Dict[str, Any]]:
        """Extract features from image using computer vision"""
        try:
            image_path = os.path.join(self.config['DATA_DIR'], 'originals', f"{image_id}.jpg")
            image = cv2.imread(image_path)
            
            if image is None:
                return []
            
            features = []
            
            # Detect circles (craters, celestial bodies)
            circles = self._detect_circles(image)
            for circle in circles:
                features.append({
                    'type': 'circle',
                    'coordinates': [int(circle[0]), int(circle[1])],
                    'radius': int(circle[2]),
                    'confidence': 0.8
                })
            
            # Detect corners (geometric features)
            corners = self._detect_corners(image)
            for corner in corners:
                features.append({
                    'type': 'corner',
                    'coordinates': [int(corner[0]), int(corner[1])],
                    'confidence': 0.7
                })
            
            return features
            
        except Exception as e:
            logger.error(f"Error extracting features: {str(e)}")
            return []
    
    def _detect_circles(self, image: np.ndarray) -> List[tuple]:
        """Detect circular features in image"""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        circles = cv2.HoughCircles(gray, cv2.HOUGH_GRADIENT, 1, 20,
                                  param1=50, param2=30, minRadius=0, maxRadius=0)
        
        if circles is not None:
            circles = np.round(circles[0, :]).astype("int")
            return circles
        return []
    
    def _detect_corners(self, image: np.ndarray) -> List[tuple]:
        """Detect corner features in image"""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        corners = cv2.goodFeaturesToTrack(gray, 100, 0.01, 10)
        
        if corners is not None:
            corners = np.int0(corners)
            return corners.reshape(-1, 2)
        return []
    
    def create_comparison_view(self, image_ids: List[str]) -> str:
        """Create a side-by-side comparison view of multiple images"""
        try:
            images = []
            for image_id in image_ids:
                image_path = os.path.join(self.config['DATA_DIR'], 'originals', f"{image_id}.jpg")
                image = cv2.imread(image_path)
                if image is not None:
                    # Resize to standard height for comparison
                    height = 512
                    aspect_ratio = image.shape[1] / image.shape[0]
                    width = int(height * aspect_ratio)
                    resized = cv2.resize(image, (width, height))
                    images.append(resized)
            
            if not images:
                raise ValueError("No valid images to compare")
            
            # Concatenate images horizontally
            comparison_image = np.hstack(images)
            
            # Save comparison
            comparison_id = f"comparison_{uuid.uuid4().hex[:8]}"
            comparison_path = os.path.join(self.config['DATA_DIR'], 'comparisons', f"{comparison_id}.jpg")
            os.makedirs(os.path.dirname(comparison_path), exist_ok=True)
            cv2.imwrite(comparison_path, comparison_image)
            
            return comparison_id
            
        except Exception as e:
            logger.error(f"Error creating comparison view: {str(e)}")
            raise